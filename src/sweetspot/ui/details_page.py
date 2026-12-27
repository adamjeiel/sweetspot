# SPDX-License-Identifier: GPL-3.0-only
"""Everything about one activity: numbers, route and charts."""

import logging
import sqlite3
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
)

from sweetspot.core.activity import Activity
from sweetspot.core.basemap import MapData
from sweetspot.core.errors import ActivityNotFoundError, SweetspotError
from sweetspot.core.mercator import project, tiles_for, view_box
from sweetspot.core.sample import Sample
from sweetspot.core.totals import local_date
from sweetspot.core.zones import zone_seconds
from sweetspot.i18n.translator import tr
from sweetspot.services.activity_details import load_activity, load_series
from sweetspot.services.edit_activity import mark_favorite
from sweetspot.ui.charts import MAP_ASPECT, Canvas, line_chart, track_chart
from sweetspot.ui.formatting import duration, full_date, kilometers, number
from sweetspot.ui.hover import RouteHover
from sweetspot.ui.map_layer import fetch_in_background, paint_map
from sweetspot.ui.periods import GridBackground, zone_range
from sweetspot.ui.theme import ZONE_COLORS
from sweetspot.ui.widgets import Card, ShareBar, label

logger = logging.getLogger(__name__)

CARDS_PER_ROW = 4
MAP_PIXELS = 1000  # about the width of the drawing
TIMES = ("moving_time", "elapsed_time", "climbing_time")  # "4h 06m" has no separate unit
CHARTS = (
    ("altitude_m", "altitude", "m", 0),
    ("speed_kmh", "speed", "km/h", 1),
    ("heart_rate_bpm", "heart_rate", "bpm", 0),
)


class DetailsPage(QScrollArea):
    """Shows only what the file really has."""

    map_arrived = Signal(int, object)  # drawing number and its MapData

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        data_folder: Path,
        language: str,
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.on_changed = on_changed
        self.data_folder = data_folder
        self.map_url: str | None = None  # None while the online map is off
        self.pending_map: tuple[Canvas, list[tuple[int, int, int]]] | None = None
        self.map_canvas: Canvas | None = None
        self.drawing = 0  # a late download must not paint a newer page
        self.map_arrived.connect(self._paint_map)
        self.connection = connection
        self.library = library
        self.language = language
        self.activity_id: int | None = None
        self.cards: dict[str, Card] = {}
        self.charts: list[str] = []
        self.max_hr: int | None = None
        self.hover: RouteHover | None = None
        self.zones: list[ShareBar] = []
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.refresh()

    def show_activity(self, activity_id: int) -> None:
        self.activity_id = activity_id
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the page, which also covers edits and deletion."""
        page = GridBackground()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        self.cards, self.charts, self.zones = {}, [], []
        self.hover = None
        self.pending_map = None
        self.map_canvas = None
        self.drawing += 1
        layout.addWidget(label(tr("details.kicker"), "kicker"))
        activity = self._load()
        if activity is None:
            layout.addWidget(label(tr("details.none"), "muted"))
        else:
            self._add_header(layout, activity)
            self._add_cards(layout, activity)
            self._add_zones(layout, activity)
            self._add_drawings(layout, activity)
        layout.addStretch()
        self.setWidget(page)
        self._request_map()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt name)
        super().showEvent(event)
        self._request_map()

    def _request_map(self) -> None:
        """Ask for tiles only while the route is on screen: no downloading ahead."""
        if self.pending_map is None or self.map_url is None or not self.isVisible():
            return
        self.map_canvas, tiles = self.pending_map
        self.pending_map = None
        fetch_in_background(self.map_arrived, self.drawing, self.data_folder, self.map_url, tiles)

    def _paint_map(self, drawing: int, found: MapData) -> None:
        if drawing == self.drawing and self.map_canvas is not None:
            paint_map(self.map_canvas, found)

    def _prepare_map(self, segments: list[list[Sample]], canvas: Canvas) -> None:
        if self.map_url is None:
            return
        points = [
            project(s.longitude_deg, s.latitude_deg)
            for segment in segments
            for s in segment
            if s.longitude_deg is not None and s.latitude_deg is not None
        ]
        xs, ys = zip(*points, strict=True)
        self.pending_map = (canvas, tiles_for(view_box(xs, ys, MAP_ASPECT), MAP_PIXELS))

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
        self.favorite = QPushButton(
            tr("favorites.marked" if activity.favorite else "favorites.mark")
        )
        self.favorite.clicked.connect(lambda: self._toggle_favorite(activity))
        row = QHBoxLayout()
        row.addWidget(self.title, 1)
        row.addWidget(self.favorite, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(row)
        day = full_date(local_date(activity), self.language)
        layout.addWidget(label(f"{day} · {tr(f'modality.{activity.modality}')}", "muted"))
        if activity.notes:
            layout.addWidget(label(activity.notes))
        rule = QFrame()
        rule.setObjectName("rule")
        layout.addWidget(rule)

    def _toggle_favorite(self, activity: Activity) -> None:
        try:
            mark_favorite(self.connection, activity.id or 0, not activity.favorite)
        except ActivityNotFoundError:
            logger.info("The ride was deleted meanwhile")
        # Later: refreshing now would destroy the button while it handles the click.
        QTimer.singleShot(0, self.on_changed)

    def _values(self, activity: Activity) -> list[tuple[str, str]]:
        """Label key and text of each metric that exists."""
        language = self.language
        values = []
        if activity.distance_m is not None:
            values.append(("distance", f"{kilometers(activity.distance_m, language)} km"))
        if activity.moving_time_s is not None:
            values.append(("moving_time", duration(activity.moving_time_s)))
        values.append(("elapsed_time", duration(activity.elapsed_time_s)))
        if activity.climbing_time_s is not None:
            values.append(("climbing_time", duration(activity.climbing_time_s)))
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
            value, _, unit = (
                text.rpartition(" ") if " " in text and key not in TIMES else (text, "", "")
            )
            card.show_value(value, unit)
            card.note.hide()
            self.cards[key] = card
            grid.addWidget(card, index // CARDS_PER_ROW, index % CARDS_PER_ROW)
        layout.addLayout(grid)

    def _add_zones(self, layout: QVBoxLayout, activity: Activity) -> None:
        if not activity.hr_seconds or self.max_hr is None:
            return
        box = QFrame()
        box.setObjectName("card")
        inside = QVBoxLayout(box)
        inside.addWidget(label(tr("details.zones"), "cardTitle"))
        spent = zone_seconds(activity.hr_seconds, self.max_hr)
        for index, seconds in enumerate(spent):
            name = f"Z{index + 1} · {zone_range(index + 1, self.max_hr)}"
            bar = ShareBar(name, ZONE_COLORS[index])
            share = seconds / sum(spent)
            bar.show_share(f"{duration(seconds)} ({round(share * 100)}%)", share)
            inside.addWidget(bar)
            self.zones.append(bar)
        layout.addWidget(box)

    def _add_drawings(self, layout: QVBoxLayout, activity: Activity) -> None:
        try:
            segments = load_series(self.connection, self.library, activity.id or 0)
        except SweetspotError as error:
            layout.addWidget(label(tr(error.message_key, **error.params)))
            return
        self.hover = RouteHover(segments, self.language)
        track = track_chart(segments, tr("details.track"), self.map_url is not None)
        if track is not None:
            self.hover.add_track(track)
            self._add_canvas(layout, "track", track)
            self._prepare_map(segments, track)
            layout.addWidget(self._map_note())
        for field, key, unit, decimals in CHARTS:
            canvas = line_chart(segments, field, tr(f"details.{key}"), unit)
            if canvas is not None:
                self.hover.add_chart(canvas, field, unit, decimals)
                self._add_canvas(layout, key, canvas)
        if self.charts:
            layout.addWidget(label(tr("details.hover_help"), "muted"))

    def _map_note(self) -> QLabel:
        if self.map_url is None:
            return label(tr("map.off"), "muted")
        # Fixed text of our own, so reading it as HTML is safe.
        links = (
            ("https://openfreemap.org", "OpenFreeMap"),
            ("https://openmaptiles.org", "© OpenMapTiles"),
            ("https://www.openstreetmap.org/copyright", "© OpenStreetMap contributors"),
        )
        note = QLabel(" · ".join(f'<a href="{url}">{text}</a>' for url, text in links))
        note.setOpenExternalLinks(True)
        note.setAlignment(Qt.AlignmentFlag.AlignRight)
        return note

    def _add_canvas(self, layout: QVBoxLayout, key: str, canvas: Canvas) -> None:
        box = QFrame()
        box.setObjectName("card")
        inside = QVBoxLayout(box)
        inside.addWidget(canvas)
        self.charts.append(key)
        layout.addWidget(box)
