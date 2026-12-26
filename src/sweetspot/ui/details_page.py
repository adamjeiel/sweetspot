# SPDX-License-Identifier: GPL-3.0-only
"""Everything about one activity: numbers, route and charts."""

import sqlite3
from pathlib import Path

from PySide6.QtWidgets import QFrame, QGridLayout, QScrollArea, QVBoxLayout, QWidget

from sweetspot.core.activity import Activity
from sweetspot.core.errors import ActivityNotFoundError, SweetspotError
from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.services.activity_details import load_activity, load_series
from sweetspot.ui.charts import line_chart, track_chart
from sweetspot.ui.formatting import duration, full_date, kilometers, number
from sweetspot.ui.widgets import Card, label

CARDS_PER_ROW = 4
CHARTS = (("altitude_m", "altitude", "m"), ("speed_kmh", "speed", "km/h"),
          ("heart_rate_bpm", "heart_rate", "bpm"))  # fmt: skip


class DetailsPage(QScrollArea):
    """Shows only what the file really has."""

    def __init__(self, connection: sqlite3.Connection, library: Path, language: str) -> None:
        super().__init__()
        self.connection = connection
        self.library = library
        self.language = language
        self.activity_id: int | None = None
        self.cards: dict[str, Card] = {}
        self.charts: list[str] = []
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.refresh()

    def show_activity(self, activity_id: int) -> None:
        self.activity_id = activity_id
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the page, which also covers edits and deletion."""
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        self.cards, self.charts = {}, []
        activity = self._load()
        if activity is None:
            layout.addWidget(label(tr("details.none"), "muted"))
        else:
            self._add_header(layout, activity)
            self._add_cards(layout, activity)
            self._add_drawings(layout, activity)
        layout.addStretch()
        self.setWidget(page)

    def _load(self) -> Activity | None:
        if self.activity_id is None:
            return None
        try:
            return load_activity(self.connection, self.activity_id)
        except ActivityNotFoundError:
            self.activity_id = None
            return None

    def _add_header(self, layout: QVBoxLayout, activity: Activity) -> None:
        self.title = label(activity.title, "title")
        layout.addWidget(self.title)
        day = full_date(local_date(activity), self.language)
        layout.addWidget(label(f"{day} · {tr(f'modality.{activity.modality}')}", "muted"))
        if activity.notes:
            layout.addWidget(label(activity.notes))

    def _values(self, activity: Activity) -> list[tuple[str, str]]:
        """Label key and text of each metric that exists."""
        language = self.language
        values = []
        if activity.distance_m is not None:
            values.append(("distance", f"{kilometers(activity.distance_m, language)} km"))
        if activity.moving_time_s is not None:
            values.append(("moving_time", duration(activity.moving_time_s)))
        values.append(("elapsed_time", duration(activity.elapsed_time_s)))
        for key, value, unit, decimals in (
            ("elevation", activity.elevation_gain_m, "m", 0),
            ("avg_speed", activity.avg_speed_kmh, "km/h", 1),
            ("max_speed", activity.max_speed_kmh, "km/h", 1),
            ("avg_heart_rate", activity.avg_heart_rate_bpm, "bpm", 0),
            ("avg_power", activity.avg_power_w, "W", 0),
            ("avg_cadence", activity.avg_cadence_rpm, "rpm", 0),
        ):
            if value is not None:
                values.append((key, f"{number(value, language, decimals)} {unit}"))
        return values

    def _add_cards(self, layout: QVBoxLayout, activity: Activity) -> None:
        grid = QGridLayout()
        grid.setSpacing(12)
        for index, (key, text) in enumerate(self._values(activity)):
            card = Card(tr(f"details.{key}"))
            card.show_value(text)
            card.note.hide()
            self.cards[key] = card
            grid.addWidget(card, index // CARDS_PER_ROW, index % CARDS_PER_ROW)
        layout.addLayout(grid)

    def _add_drawings(self, layout: QVBoxLayout, activity: Activity) -> None:
        try:
            segments = load_series(self.connection, self.library, activity.id or 0)
        except SweetspotError as error:
            layout.addWidget(label(tr(error.message_key, **error.params)))
            return
        drawings = [("track", track_chart(segments, tr("details.track")))]
        for field, key, unit in CHARTS:
            drawings.append((key, line_chart(segments, field, tr(f"details.{key}"), unit)))
        for key, canvas in drawings:
            if canvas is not None:
                self.charts.append(key)
                layout.addWidget(canvas)
