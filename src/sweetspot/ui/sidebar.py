# SPDX-License-Identifier: GPL-3.0-only
"""The column on the left: logo, app name, athlete, last ride and backup."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

from sweetspot.core.activity import Activity
from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.ui.formatting import full_date, kilometers
from sweetspot.ui.widgets import label

LOGO = Path(__file__).parent / "assets" / "logo.png"
WIDTH = 220
LOGO_WIDTH = 120
BLOCKS = ("athlete", "last_ride", "backup")


class Block(QFrame):
    """A small card: title, one value, one note and sometimes a button."""

    def __init__(self, name: str, action: str = "") -> None:
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(3)
        layout.addWidget(label(tr(f"sidebar.{name}"), "cardTitle"))
        self.value = label(name="figure")
        self.note = label(name="muted")
        layout.addWidget(self.value)
        layout.addWidget(self.note)
        self.button = QPushButton(tr(action)) if action else None
        if self.button is not None:
            layout.addSpacing(4)
            layout.addWidget(self.button)

    def show_text(self, value: str, note: str) -> None:
        self.value.setText(value)
        self.note.setText(note)


class Sidebar(QFrame):
    """Brand on top and three blocks. The window decides what the buttons do."""

    open_requested = Signal(int)
    backup_requested = Signal()

    def __init__(self, language: str) -> None:
        super().__init__()
        self.language = language
        self.last_ride_id: int | None = None
        self.setObjectName("sidebar")
        self.setFixedWidth(WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(12)
        self._add_brand(layout)
        self.athlete = Block("athlete")
        self.last_ride = Block("last_ride", "sidebar.open")
        self.backup = Block("backup", "sidebar.backup_now")
        for block in (self.athlete, self.last_ride, self.backup):
            layout.addWidget(block)
        assert self.last_ride.button is not None and self.backup.button is not None
        self.last_ride.button.clicked.connect(self._open_last_ride)
        self.backup.button.clicked.connect(self.backup_requested)
        layout.addStretch()
        layout.addWidget(self._centered("local-first · GPL-3.0", "tagline"))

    def show_athlete(self, name: str, max_hr: int | None) -> None:
        note = tr("stats.no_heart_rate") if max_hr is None else tr("sidebar.max_hr", value=max_hr)
        self.athlete.show_text(name or tr("sidebar.no_name"), note)

    def show_last_ride(self, activity: Activity | None) -> None:
        self.last_ride_id = None if activity is None else activity.id
        assert self.last_ride.button is not None
        self.last_ride.button.setVisible(activity is not None)
        if activity is None:
            self.last_ride.show_text("—", tr("sidebar.no_rides"))
            return
        distance = f"{kilometers(activity.distance_m, self.language)} km"
        when = full_date(local_date(activity), self.language)
        self.last_ride.show_text(distance, f"{when} · {tr(f'modality.{activity.modality}')}")

    def show_backup(self, when: str | None) -> None:
        self.backup.show_text(when or "—", tr("sidebar.automatic"))

    def _open_last_ride(self) -> None:
        if self.last_ride_id is not None:
            self.open_requested.emit(self.last_ride_id)

    def _add_brand(self, layout: QVBoxLayout) -> None:
        self.logo = QLabel()
        # Drawn from a larger picture so it stays sharp on high density screens.
        ratio = self.devicePixelRatioF()
        picture = QPixmap(str(LOGO)).scaledToWidth(
            round(LOGO_WIDTH * ratio), Qt.TransformationMode.SmoothTransformation
        )
        picture.setDevicePixelRatio(ratio)
        self.logo.setPixmap(picture)
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.logo)
        layout.addWidget(self._centered(tr("app.name"), "brand"))
        layout.addSpacing(8)

    def _centered(self, text: str, name: str) -> QLabel:
        widget = label(text, name)
        widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return widget
