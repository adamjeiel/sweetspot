# SPDX-License-Identifier: GPL-3.0-only
"""The notebook and the pictures of one ride, shown on its details page."""

import logging
import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QMessageBox, QPlainTextEdit

from sweetspot.core.activity import Activity, ActivityImage
from sweetspot.core.errors import ActivityNotFoundError, SweetspotError
from sweetspot.i18n.translator import tr
from sweetspot.services.diary import EFFORTS, FEELINGS, save_diary
from sweetspot.services.images import activity_images, add_image, remove_image
from sweetspot.ui import dialogs
from sweetspot.ui.kit import Panel, Pill, button, field
from sweetspot.ui.library_page import move_to_trash
from sweetspot.ui.photo import encode_picture
from sweetspot.ui.pictures import PictureDialog, Thumbnail, strip
from sweetspot.ui.widgets import label

logger = logging.getLogger(__name__)

PICTURES_PER_ROW = 4
Values = tuple[str, int | None, int | None]  # notes, feeling, effort
# Text typed and not saved yet, per ride: the values it started from and the new ones.
Drafts = dict[int, tuple[Values, Values]]


def saved_values(activity: Activity) -> Values:
    return activity.notes, activity.feeling, activity.effort


def save_drafts(connection: sqlite3.Connection, drafts: Drafts) -> None:
    """Keep what was typed when the screens are about to be thrown away."""
    for activity_id, (_, values) in list(drafts.items()):
        try:
            save_diary(connection, activity_id, *values)
        except ActivityNotFoundError:
            logger.info("The ride was deleted meanwhile")
    drafts.clear()


def _scale_box(numbers: range, key: str | None, value: int | None) -> QComboBox:
    box = QComboBox()
    box.addItem(tr("diary.not_informed"), None)
    for number in numbers:
        text = f"{number} / {numbers[-1]}" if key is None else tr(f"{key}.{number}")
        box.addItem(text, number)
    box.setCurrentIndex(max(box.findData(value), 0))
    return box


class DiaryPanel(Panel):
    """How the ride felt, saved with a button."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        activity: Activity,
        drafts: Drafts,
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__(tr("diary.title"))
        self.connection = connection
        self.activity = activity
        self.drafts = drafts
        self.on_changed = on_changed
        base = saved_values(activity)
        draft = drafts.get(activity.id or 0)
        if draft is not None and draft[0] != base:  # changed elsewhere since it was typed
            del drafts[activity.id or 0]
            draft = None
        notes, feeling, effort = draft[1] if draft else base
        self.feeling = _scale_box(FEELINGS, "diary.feeling_level", feeling)
        self.effort = _scale_box(EFFORTS, None, effort)
        self.text = QPlainTextEdit(notes)
        self.text.setPlaceholderText(tr("diary.placeholder"))
        self.text.setFixedHeight(96)
        self.text.setTabChangesFocus(True)
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(field(tr("diary.feeling"), self.feeling))
        row.addWidget(field(tr("diary.effort"), self.effort))
        row.addStretch()
        self.body.addLayout(row)
        self.body.addWidget(self.text)
        self.pending = Pill()
        self.save_button = button("common.save", self.save, "primary")
        footer = QHBoxLayout()
        footer.addWidget(self.pending)
        footer.addStretch()
        footer.addWidget(self.save_button)
        self.body.addLayout(footer)
        self.feeling.currentIndexChanged.connect(lambda _: self._changed())
        self.effort.currentIndexChanged.connect(lambda _: self._changed())
        self.text.textChanged.connect(self._changed)
        self._show_pending()

    def values(self) -> Values:
        return self.text.toPlainText(), self.feeling.currentData(), self.effort.currentData()

    def _changed(self) -> None:
        base = saved_values(self.activity)
        key = self.activity.id or 0
        if self.values() == base:
            self.drafts.pop(key, None)
        else:
            self.drafts[key] = (base, self.values())
        self._show_pending()

    def _show_pending(self) -> None:
        waiting = (self.activity.id or 0) in self.drafts
        self.pending.setText(tr("diary.unsaved") if waiting else "")
        self.save_button.setEnabled(waiting)

    def save(self) -> None:
        try:
            save_diary(self.connection, self.activity.id or 0, *self.values())
        except ActivityNotFoundError:
            logger.info("The ride was deleted meanwhile")
        self.drafts.pop(self.activity.id or 0, None)
        # Later: refreshing now would destroy the button while it handles the click.
        QTimer.singleShot(0, self.on_changed)


class PicturesPanel(Panel):
    """Thumbnails of the ride; a click shows one large and offers to remove it."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        activity_id: int,
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__(tr("images.title"))
        self.connection = connection
        self.library = library
        self.activity_id = activity_id
        self.on_changed = on_changed
        images = activity_images(connection, activity_id)
        self.thumbnails = [
            Thumbnail(library / image.file_path, partial(self.open, image)) for image in images
        ]
        if self.thumbnails:
            self.body.addWidget(strip(self.thumbnails, PICTURES_PER_ROW))
        else:
            self.body.addWidget(label(tr("images.empty"), "muted"))
        footer = QHBoxLayout()
        footer.addWidget(label(tr("images.local"), "muted"), 1)
        footer.addWidget(button("images.add", self.choose))
        self.body.addLayout(footer)

    def choose(self) -> None:
        self.add(dialogs.ask_pictures(self))

    def add(self, paths: list[Path]) -> None:
        """Each file is independent: the good ones stay even if one fails."""
        if not paths:
            return
        errors = []
        for path in paths:
            data = encode_picture(path)
            if data is None:
                errors.append(tr("images.error_read", name=path.name))
                continue
            try:
                add_image(self.connection, self.library, self.activity_id, data)
            except ActivityNotFoundError:
                break
            except SweetspotError as error:
                errors.append(tr(error.message_key, **error.params))
                break
        if errors:
            self.warn("\n".join(errors))
        QTimer.singleShot(0, self.on_changed)

    def warn(self, text: str) -> None:
        QMessageBox.warning(self, tr("app.name"), text)

    def open(self, image: ActivityImage) -> None:
        dialog = PictureDialog(self, self.library / image.file_path, can_remove=True)
        dialog.exec()
        if dialog.removed and dialogs.confirm(self, tr("images.confirm"), tr("images.remove")):
            self.remove(image.id or 0)

    def remove(self, image_id: int) -> None:
        try:
            remove_image(self.connection, self.library, image_id, move_to_trash)
        except SweetspotError as error:
            self.warn(tr(error.message_key, **error.params))
        QTimer.singleShot(0, self.on_changed)
