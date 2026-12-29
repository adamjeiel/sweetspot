# SPDX-License-Identifier: GPL-3.0-only
"""The column on the left: menu, heat map, consistency and favorite rides."""

from collections.abc import Sequence
from functools import partial

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QPushButton, QScrollArea, QVBoxLayout, QWidget

from sweetspot.core.activity import Activity
from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.consistency_card import ConsistencyCard
from sweetspot.ui.formatting import kilometers
from sweetspot.ui.heat_card import HeatCard
from sweetspot.ui.icons import pixmap
from sweetspot.ui.widgets import label

WIDTH = 262
# Page name and icon of each menu entry.
MENU = (("notebook", "notebook"), ("assistant", "assistant"), ("settings", "settings"))


class Sidebar(QScrollArea):
    """Scrolls when the window is short. The window decides what a click does."""

    open_requested = Signal(int)
    page_requested = Signal(str)

    def __init__(self, language: str) -> None:
        super().__init__()
        self.language = language
        self.setObjectName("sidebar")
        self.setFixedWidth(WIDTH)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("sidebarBody")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(14)
        self.menu: dict[str, QPushButton] = {}
        layout.addLayout(self._menu())
        self.heat = HeatCard()
        layout.addWidget(self.heat)
        self.consistency = ConsistencyCard(language)
        layout.addWidget(self.consistency)
        title = label(f"{tr('favorites.title').upper()}  ★", "metricTitle")
        layout.addWidget(title)
        self.favorites: list[QPushButton] = []
        self.favorite_list = QVBoxLayout()
        self.favorite_list.setSpacing(2)
        layout.addLayout(self.favorite_list)
        self.no_favorites = label(tr("favorites.empty"), "muted")
        layout.addWidget(self.no_favorites)
        layout.addStretch()
        self.setWidget(body)

    def _menu(self) -> QVBoxLayout:
        entries = QVBoxLayout()
        entries.setSpacing(2)
        for name, shape in MENU:
            button = QPushButton("  " + tr(f"nav.{name}").replace("&", "&&"))
            button.setObjectName("menu")
            button.setCheckable(True)
            button.setIcon(QIcon(pixmap(shape, theme.now.title)))
            button.setIconSize(QSize(18, 18))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.clicked.connect(partial(self._choose, name))
            entries.addWidget(button)
            self.menu[name] = button
        return entries

    def _choose(self, name: str) -> None:
        self.select(name)  # a second click must not leave the entry unmarked
        self.page_requested.emit(name)

    def select(self, name: str) -> None:
        """Mark the menu entry of the page on screen, or none."""
        for key, button in self.menu.items():
            button.setChecked(key == name)

    def show_favorites(self, activities: Sequence[Activity]) -> None:
        """One button for each marked ride, in the order given."""
        for button in self.favorites:
            self.favorite_list.removeWidget(button)
            button.hide()
            button.deleteLater()
        self.favorites = []
        for activity in activities:
            if not activity.favorite or activity.id is None:
                continue
            distance = f"{kilometers(activity.distance_m, self.language)} km"
            detail = f"{tr(f'modality.{activity.modality}')} • {distance}"
            title = activity.title.replace("&", "&&")  # not a keyboard shortcut
            button = QPushButton(f"★  {title}\n     {detail}")
            button.setObjectName("favorite")
            button.setToolTip(detail)
            button.clicked.connect(lambda _=False, ride=activity.id: self.open_requested.emit(ride))
            self.favorite_list.addWidget(button)
            self.favorites.append(button)
        self.no_favorites.setVisible(not self.favorites)
