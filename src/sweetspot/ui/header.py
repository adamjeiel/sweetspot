# SPDX-License-Identifier: GPL-3.0-only
"""The bar on top: app mark, navigation, online state and the athlete photo."""

import html
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton

from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.icons import pixmap
from sweetspot.ui.photo import avatar
from sweetspot.ui.widgets import label

PAGES = (
    "dashboard",
    "library",
    "details",
    "notebook",
    "assistant",
    "import",
    "bikes",
    "workouts",
    "profile",
    "settings",
)
# Import opens from the "+", a ride from the library, and the others from the sidebar.
NOT_TABS = ("details", "notebook", "assistant", "import", "settings")
LOGO = Path(__file__).parent / "assets" / "logo.png"
MARK_SIZE = 34
PHOTO_SIZE = 34
DOT_SIZE = 8


def app_mark(ratio: float) -> QPixmap:
    """The logo in white on a teal square."""
    pixels = round(MARK_SIZE * ratio)
    drawing = QPixmap(str(LOGO)).scaledToWidth(
        round(pixels * 0.74), Qt.TransformationMode.SmoothTransformation
    )
    painter = QPainter(drawing)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(drawing.rect(), QColor("white"))  # on the dark brand square
    painter.end()
    mark = QPixmap(pixels, pixels)
    mark.fill(Qt.GlobalColor.transparent)
    painter = QPainter(mark)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(theme.now.brand))
    painter.drawRoundedRect(mark.rect(), pixels * 0.24, pixels * 0.24)
    painter.drawPixmap((pixels - drawing.width()) // 2, (pixels - drawing.height()) // 2, drawing)
    painter.end()
    mark.setDevicePixelRatio(ratio)
    return mark


def _dot(color: str) -> QIcon:
    picture = QPixmap(DOT_SIZE * 2, DOT_SIZE * 2)
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(picture.rect())
    painter.end()
    return QIcon(picture)


class Header(QFrame):
    """Emits the index of the page the user chose."""

    chosen = Signal(int)
    photo_clicked = Signal()
    sidebar_toggled = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("navigation")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 9, 16, 9)
        self.toggle = QPushButton()
        self.toggle.setObjectName("avatar")
        self.toggle.setIcon(QIcon(pixmap("sidebar", theme.now.title)))
        self.toggle.setToolTip(tr("header.toggle_sidebar"))
        self.toggle.setAccessibleName(tr("header.toggle_sidebar"))
        self.toggle.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.clicked.connect(self.sidebar_toggled)
        layout.addWidget(self.toggle)
        layout.addSpacing(6)
        self.mark = QLabel()
        self.mark.setPixmap(app_mark(self.devicePixelRatioF()))
        self.mark.setAccessibleName(tr("app.name"))
        layout.addWidget(self.mark)
        layout.addStretch()
        self._add_tabs(layout)
        layout.addStretch()
        self.online = label(name="chip")
        self.online.setWordWrap(False)
        layout.addWidget(self.online)
        layout.addSpacing(10)
        self.photo = QPushButton()
        self.photo.setObjectName("avatar")
        self.photo.setIconSize(QSize(PHOTO_SIZE, PHOTO_SIZE))
        self.photo.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.photo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.photo.clicked.connect(self.photo_clicked)
        layout.addWidget(self.photo)

    def _add_tabs(self, layout: QHBoxLayout) -> None:
        box = QFrame()
        box.setObjectName("segmented")
        inside = QHBoxLayout(box)
        inside.setContentsMargins(3, 3, 3, 3)
        inside.setSpacing(2)
        self.buttons = QButtonGroup(self)
        for index, name in enumerate(PAGES):
            button = QPushButton(tr(f"nav.{name}").replace("&", "&&"))
            button.setCheckable(True)
            # Keyboard users still reach it; a click or the first focus does not shade it.
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            self.buttons.addButton(button, index)
            inside.addWidget(button)
        for name in NOT_TABS:
            self.buttons.button(PAGES.index(name)).hide()
        self.buttons.idClicked.connect(self.select)
        self.buttons.idClicked.connect(self.chosen)
        self.select(0)
        layout.addWidget(box)

    def show_mode(self, advanced_on: bool) -> None:
        """The bar turns dark in the advanced mode, so its icon turns white."""
        color = "white" if advanced_on else theme.now.title
        self.toggle.setIcon(QIcon(pixmap("sidebar", color)))

    def show_online(self, map_on: bool, ai_on: bool) -> None:
        """Say plainly whether the app may use the network, and for what."""
        if map_on and ai_on:
            key = "header.both_online"
        elif map_on:
            key = "header.online"
        else:
            key = "header.ai_online" if ai_on else "header.offline"
        self.online.setText("● " + tr(key))

    def show_athlete(self, photo: str, name: str) -> None:
        self.photo.setIcon(QIcon(avatar(photo, PHOTO_SIZE, self.devicePixelRatioF(), name)))
        tip = name or tr("settings.profile")
        # Qt would read a name with markup as rich text in a tooltip.
        self.photo.setToolTip(html.escape(tip))
        self.photo.setAccessibleName(tip)

    def select(self, index: int) -> None:
        self.buttons.button(index).setChecked(True)
        for button in self.buttons.buttons():
            button.setIcon(_dot(theme.now.accent) if button.isChecked() else QIcon())
            name = tr(f"nav.{PAGES[self.buttons.id(button)]}").replace("&", "&&")
            button.setText(f" {name}" if button.isChecked() else name)
            button.setIconSize(QSize(DOT_SIZE, DOT_SIZE))
