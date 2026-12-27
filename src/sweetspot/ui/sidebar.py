# SPDX-License-Identifier: GPL-3.0-only
"""The column on the left: heat map, consistency and favorite rides."""

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QPushButton, QScrollArea, QVBoxLayout, QWidget

from sweetspot.core.activity import Activity
from sweetspot.i18n.translator import tr
from sweetspot.ui.consistency_card import ConsistencyCard
from sweetspot.ui.formatting import kilometers
from sweetspot.ui.heat_card import HeatCard
from sweetspot.ui.widgets import label

WIDTH = 262


class Sidebar(QScrollArea):
    """Scrolls when the window is short. The window decides what a click does."""

    open_requested = Signal(int)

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
