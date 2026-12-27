# SPDX-License-Identifier: GPL-3.0-only
"""The bar on top: navigation and the athlete photo."""

import html

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton

from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.icons import icon
from sweetspot.ui.photo import avatar
from sweetspot.ui.widgets import label

PAGES = ("dashboard", "year", "library", "details", "import", "settings")
PHOTO_SIZE = 36


def _single_line(text: str, name: str) -> QLabel:
    widget = label(text, name)
    widget.setWordWrap(False)
    return widget


class Header(QFrame):
    """Emits the index of the page the user chose."""

    chosen = Signal(int)
    photo_clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("navigation")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 0)
        layout.setSpacing(4)
        layout.addStretch()
        self.badge = _single_line("", "badge")
        self.buttons = QButtonGroup(self)
        for index, name in enumerate(PAGES):
            button = QPushButton(tr(f"nav.{name}"))
            button.setIcon(icon(name, theme.TEXT, theme.TEAL))
            button.setIconSize(QSize(18, 18))
            button.setCheckable(True)
            # Keyboard users still reach it; a click or the first focus does not shade it.
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.setChecked(index == 0)
            self.buttons.addButton(button, index)
            layout.addWidget(button)
            if name == "library":
                layout.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignVCenter)
        self.buttons.idClicked.connect(self.chosen)
        self._add_photo(layout)

    def _add_photo(self, layout: QHBoxLayout) -> None:
        self.photo = QPushButton()
        self.photo.setObjectName("avatar")
        self.photo.setIconSize(QSize(PHOTO_SIZE, PHOTO_SIZE))
        self.photo.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.photo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.photo.clicked.connect(self.photo_clicked)
        layout.addSpacing(10)
        layout.addWidget(self.photo, 0, Qt.AlignmentFlag.AlignVCenter)

    def show_athlete(self, photo: str, name: str) -> None:
        self.photo.setIcon(QIcon(avatar(photo, PHOTO_SIZE, self.devicePixelRatioF())))
        tip = name or tr("settings.profile")
        # Qt would read a name with markup as rich text in a tooltip.
        self.photo.setToolTip(html.escape(tip))
        self.photo.setAccessibleName(tip)

    def select(self, index: int) -> None:
        self.buttons.button(index).setChecked(True)
