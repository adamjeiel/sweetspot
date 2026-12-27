# SPDX-License-Identifier: GPL-3.0-only
"""Profile, activity folder, backups and leftover files."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.errors import SweetspotError
from sweetspot.core.zones import ZONE_COUNT
from sweetspot.i18n.translator import tr
from sweetspot.services.backup import create_backup, restore_backup
from sweetspot.services.library_folder import change_library_folder
from sweetspot.services.map_tiles import clear_map_cache
from sweetspot.services.recovery import find_orphans, set_aside_orphans
from sweetspot.services.settings import (
    LANGUAGES,
    MAX_HEART_RATE_RANGE,
    Settings,
    load_settings,
    save_settings,
)
from sweetspot.services.startup import Session
from sweetspot.ui import dialogs
from sweetspot.ui.periods import zone_range
from sweetspot.ui.photo import avatar, encode_photo
from sweetspot.ui.setup_dialog import LANGUAGE_NAMES
from sweetspot.ui.widgets import label


@contextmanager
def busy() -> Iterator[None]:
    QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
    try:
        yield
    finally:
        QApplication.restoreOverrideCursor()


class SettingsPage(QScrollArea):
    """Every action reports its result in the line at the top."""

    def __init__(
        self,
        session: Session,
        data_folder: Path,
        on_changed: Callable[[Settings], None],
    ) -> None:
        super().__init__()
        self.connection = session.connection
        self.settings = session.settings
        self.data_folder = data_folder
        self.on_changed = on_changed
        self.estimate: int | None = None
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(label(tr("nav.settings"), "title"))
        self.message = label()
        layout.addWidget(self.message)
        sections = (self._profile(), self._heart_rate(), self._map(), self._folder())
        for section in (*sections, self._backups(), self._orphans()):
            layout.addWidget(section)
        layout.addStretch()
        self.setWidget(page)

    def _section(self, title: str, *widgets: QWidget) -> QFrame:
        box = QFrame()
        box.setObjectName("card")
        layout = QVBoxLayout(box)
        layout.addWidget(label(tr(title), "cardTitle"))
        for widget in widgets:
            layout.addWidget(widget)
        return box

    def _button(self, key: str, action: Callable[[], None]) -> QPushButton:
        button = QPushButton(tr(key))
        button.clicked.connect(action)
        return button

    def _row(self, *widgets: QWidget) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in widgets:
            layout.addWidget(widget)
        layout.addStretch()
        return row

    def _profile(self) -> QFrame:
        self.name = QLineEdit(self.settings.athlete_name)
        self.name.setPlaceholderText(tr("setup.name"))
        self.name.setAccessibleName(tr("setup.name"))
        self.language = QComboBox()
        self.language.setAccessibleName(tr("setup.language"))
        for code in LANGUAGES:
            self.language.addItem(LANGUAGE_NAMES[code], code)
        self.language.setCurrentIndex(LANGUAGES.index(self.settings.language))
        save = self._button("common.save", self.save_profile)
        return self._section(
            "settings.profile", self._photo_row(), self.name, self._row(self.language, save)
        )

    def _photo_row(self) -> QWidget:
        self.photo = QLabel()
        choose = self._button("settings.choose_photo", self.choose_photo)
        self.remove_photo_button = self._button("settings.remove_photo", self.remove_photo)
        self._show_photo()
        return self._row(self.photo, choose, self.remove_photo_button)

    def _show_photo(self) -> None:
        photo = self.settings.athlete_photo
        self.photo.setPixmap(avatar(photo, 72, self.devicePixelRatioF()))
        self.remove_photo_button.setVisible(bool(photo))

    def choose_photo(self) -> None:
        path = dialogs.ask_photo(self)
        if path is None:
            return
        photo = encode_photo(path)
        if photo is None:
            self.message.setText(tr("settings.error_photo"))
            return
        self._save_photo(photo)

    def remove_photo(self) -> None:
        self._save_photo("")

    def _save_photo(self, photo: str) -> None:
        settings = replace(self.settings, athlete_photo=photo)
        try:
            save_settings(self.data_folder, settings)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            return
        # Not _use: it would discard a name the user is still typing.
        self.settings = settings
        self._show_photo()
        self.on_changed(settings)
        self.message.setText(tr("settings.saved"))

    def _heart_rate(self) -> QFrame:
        self.max_hr = QSpinBox()
        self.max_hr.setAccessibleName(tr("settings.max_hr"))
        self.max_hr.setSuffix(" bpm")
        # The value below the valid range stands for "estimate it for me".
        self.max_hr.setRange(MAX_HEART_RATE_RANGE.start - 1, MAX_HEART_RATE_RANGE.stop - 1)
        self.max_hr.setSpecialValueText(tr("settings.automatic"))
        self._show_saved_heart_rate()
        save = self._button("common.save", self.save_heart_rate)
        self.zone_list = label(name="figure")
        return self._section(
            "settings.max_hr",
            label(tr("settings.max_hr_help"), "muted"),
            self._row(self.max_hr, save),
            self.zone_list,
        )

    def _show_saved_heart_rate(self) -> None:
        saved = self.settings.max_heart_rate_bpm
        self.max_hr.setValue(saved or self.max_hr.minimum())

    def show_heart_rate(self, estimate: int | None) -> None:
        """List the zones of the maximum in use: the typed one or the estimate."""
        self.estimate = estimate
        maximum = self.settings.max_heart_rate_bpm or estimate
        if maximum is None:
            self.zone_list.setText(tr("stats.no_heart_rate"))
            return
        source = "settings.hr_manual" if self.settings.max_heart_rate_bpm else "settings.hr_auto"
        lines = [tr(source, value=maximum)]
        lines += [f"Z{n}: {zone_range(n, maximum)}" for n in range(1, ZONE_COUNT + 1)]
        self.zone_list.setText("\n".join(lines))

    def save_heart_rate(self) -> None:
        value = self.max_hr.value()
        chosen = 0 if value == self.max_hr.minimum() else value
        settings = replace(self.settings, max_heart_rate_bpm=chosen)
        try:
            save_settings(self.data_folder, settings)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            return
        self._use(settings)
        self.message.setText(tr("settings.saved"))

    def _folder(self) -> QFrame:
        self.folder = label(self.settings.library_folder, "muted")
        change = self._button("settings.change_folder", self.change_folder)
        return self._section("setup.folder", self.folder, self._row(change))

    def _map(self) -> QFrame:
        self.map_box = QCheckBox(tr("map.enable"))
        self.map_box.setChecked(self.settings.show_map)
        self.map_box.toggled.connect(self.set_online_map)
        clear = self._button("map.clear", self.clear_map)
        return self._section(
            "map.title",
            label(tr("map.help"), "muted"),
            self.map_box,
            self._row(clear),
        )

    def set_online_map(self, enabled: bool) -> None:
        """Turning it on needs a yes, because it tells a server where you ride."""
        if enabled == self.settings.show_map:
            return
        if enabled and not dialogs.confirm(self, tr("map.confirm"), tr("map.turn_on")):
            self.map_box.setChecked(False)
            return
        settings = replace(self.settings, show_map=enabled)
        try:
            save_settings(self.data_folder, settings)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            self.map_box.setChecked(self.settings.show_map)
            return
        self.settings = settings
        self.on_changed(settings)
        self.message.setText(tr("settings.saved"))

    def clear_map(self) -> None:
        try:
            clear_map_cache(self.data_folder)
        except OSError:
            self.message.setText(tr("map.clear_failed"))
            return
        self.message.setText(tr("map.cleared"))

    def _backups(self) -> QFrame:
        create = self._button("settings.backup", self.make_backup)
        restore = self._button("settings.restore", self.restore)
        return self._section(
            "settings.backups", label(tr("settings.backup_help"), "muted"),
            self._row(create, restore),
        )  # fmt: skip

    def _orphans(self) -> QFrame:
        search = self._button("settings.find_orphans", self.clean_orphans)
        return self._section(
            "settings.orphans", label(tr("settings.orphans_help"), "muted"), self._row(search)
        )

    def _fail(self, error: SweetspotError) -> None:
        self.message.setText(tr(error.message_key, **error.params))

    def _use(self, settings: Settings) -> None:
        """Show what is now saved and tell the rest of the window."""
        self.settings = settings
        self.name.setText(settings.athlete_name)
        self.language.setCurrentIndex(LANGUAGES.index(settings.language))
        self.folder.setText(settings.library_folder)
        self._show_saved_heart_rate()
        self._show_photo()
        self.map_box.setChecked(settings.show_map)
        self.on_changed(settings)

    def save_profile(self) -> None:
        previous = self.settings.language
        settings = replace(
            self.settings,
            athlete_name=self.name.text().strip(),
            language=self.language.currentData(),
        )
        try:
            save_settings(self.data_folder, settings)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            return
        self._use(settings)
        key = "settings.saved" if settings.language == previous else "settings.saved_restart"
        self.message.setText(tr(key))

    def change_folder(self) -> None:
        chosen = dialogs.ask_folder(self, self.settings.library_folder)
        if chosen is None:
            return
        try:
            with busy():
                settings = change_library_folder(self.connection, self.data_folder, chosen)
        except SweetspotError as error:
            self._fail(error)
            return
        self._use(settings)
        self.message.setText(tr("settings.folder_changed"))

    def make_backup(self) -> None:
        destination = dialogs.ask_backup_to_save(self, datetime.now())
        if destination is None:
            return
        try:
            with busy():
                backup = create_backup(self.connection, self.data_folder, destination)
        except SweetspotError as error:
            self._fail(error)
            return
        if backup.missing_files:
            text = tr("settings.backup_incomplete", count=len(backup.missing_files))
        else:
            text = tr("settings.backup_done", path=destination)
        self.message.setText(text)

    def restore(self) -> None:
        source = dialogs.ask_backup_to_open(self, self.data_folder / "backups")
        if source is None:
            return
        if not dialogs.confirm(self, tr("settings.confirm_restore"), tr("settings.restore")):
            return
        try:
            with busy():
                restore_backup(self.connection, self.data_folder, source, datetime.now())
            settings = load_settings(self.data_folder)
        except SweetspotError as error:
            self._fail(error)
            return
        finally:
            # Even a restore that failed halfway may have changed what is on screen.
            self.on_changed(self.settings)
        self._use(settings)
        self.message.setText(tr("settings.restored"))

    def clean_orphans(self) -> None:
        library = Path(self.settings.library_folder)
        orphans = find_orphans(self.connection, library)
        if not orphans:
            self.message.setText(tr("settings.no_orphans"))
            return
        question = tr("settings.confirm_orphans", count=len(orphans))
        if not dialogs.confirm(self, question, tr("settings.move")):
            return
        try:
            moved = set_aside_orphans(library, orphans)
        except OSError:
            self.message.setText(tr("settings.error_move"))
            return
        self.message.setText(tr("settings.moved", count=len(moved)))
