# SPDX-License-Identifier: GPL-3.0-only
"""A box that takes activity files dragged from the file manager."""

from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.icons import pixmap
from sweetspot.ui.widgets import label


def gpx_paths(data: QMimeData) -> list[Path]:
    """The local GPX files among what is being dragged."""
    paths = [Path(url.toLocalFile()) for url in data.urls() if url.isLocalFile()]
    return [path for path in paths if path.suffix.lower() == ".gpx"]


class DropZone(QFrame):
    """Offers both ways in: dragging files or choosing them."""

    dropped = Signal(list)

    def __init__(self, choose: QPushButton) -> None:
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        image = QLabel()
        image.setPixmap(pixmap("import", theme.now.primary).scaledToWidth(34))
        hint = label(tr("import.drop"), "section")
        help_text = label(tr("import.help"), "muted")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        for widget in (image, hint, help_text, choose):
            layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignHCenter)
        hint.setWordWrap(False)
        help_text.setWordWrap(False)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 (Qt name)
        if gpx_paths(event.mimeData()):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 (Qt name)
        paths = gpx_paths(event.mimeData())
        if paths:
            event.acceptProposedAction()
            self.dropped.emit(paths)
