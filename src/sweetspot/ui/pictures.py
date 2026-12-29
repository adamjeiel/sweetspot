# SPDX-License-Identifier: GPL-3.0-only
"""Thumbnails of the pictures of a ride, and one picture seen large."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QImageReader, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from sweetspot.i18n.translator import tr
from sweetspot.ui.kit import button
from sweetspot.ui.widgets import label

THUMBNAIL = QSize(150, 110)
LARGE = QSize(900, 620)


def scaled(path: Path, limit: QSize) -> QPixmap:
    """Read at the size needed, so a long list stays light. Empty if unreadable."""
    reader = QImageReader(str(path))
    size = reader.size()
    if size.isValid() and (size.width() > limit.width() or size.height() > limit.height()):
        reader.setScaledSize(size.scaled(limit, Qt.AspectRatioMode.KeepAspectRatio))
    return QPixmap.fromImage(reader.read())


class Thumbnail(QPushButton):
    """A small picture that can be clicked."""

    def __init__(self, path: Path, action: Callable[[], None]) -> None:
        super().__init__()
        self.path = path
        self.setObjectName("thumbnail")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(tr("images.picture"))
        picture = scaled(path, THUMBNAIL)
        if picture.isNull():
            self.setText(tr("images.missing"))
        else:
            self.setIcon(QIcon(picture))
            self.setIconSize(THUMBNAIL)
        self.setFixedSize(THUMBNAIL + QSize(10, 10))
        self.clicked.connect(lambda _=False: action())


def strip(thumbnails: list[Thumbnail], per_row: int) -> QWidget:
    """Thumbnails from the left, in as many rows as needed."""
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    for start in range(0, len(thumbnails), per_row):
        row = QHBoxLayout()
        row.setSpacing(8)
        for thumbnail in thumbnails[start : start + per_row]:
            row.addWidget(thumbnail)
        row.addStretch()
        layout.addLayout(row)
    return holder


class PictureDialog(QDialog):
    """One picture, large. `removed` tells whether the user asked to delete it."""

    def __init__(self, parent: QWidget | None, path: Path, can_remove: bool) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("images.picture"))
        self.removed = False
        shown = label()
        shown.setAlignment(Qt.AlignmentFlag.AlignCenter)
        picture = scaled(path, LARGE)
        if picture.isNull():
            shown.setText(tr("images.missing"))
        else:
            shown.setPixmap(picture)
        buttons = QHBoxLayout()
        if can_remove:
            buttons.addWidget(button("images.remove", self.remove))
        buttons.addStretch()
        buttons.addWidget(button("common.close", self.reject, "primary"))
        layout = QVBoxLayout(self)
        layout.addWidget(shown)
        layout.addLayout(buttons)

    def remove(self) -> None:
        self.removed = True
        self.accept()
