# SPDX-License-Identifier: GPL-3.0-only
"""Everything about one activity: numbers, route, charts, notebook and pictures."""

import logging
import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.activity import Activity
from sweetspot.core.basemap import MapData
from sweetspot.core.equipment import Bike
from sweetspot.core.errors import ActivityNotFoundError, SweetspotError
from sweetspot.core.mercator import project, tiles_for, view_box
from sweetspot.core.sample import Sample
from sweetspot.core.totals import local_date
from sweetspot.core.zones import ZONE_LIMITS, zone_seconds
from sweetspot.i18n.translator import tr
from sweetspot.services.activity_details import load_activity, load_series
from sweetspot.services.edit_activity import mark_favorite
from sweetspot.services.equipment import list_bikes, set_activity_bike
from sweetspot.services.images import activity_images
from sweetspot.services.performance import ride_numbers
from sweetspot.services.power import RidePower, bike_of, ride_power
from sweetspot.services.settings import Settings
from sweetspot.ui import advanced
from sweetspot.ui.charts import MAP_ASPECT, Canvas, line_chart, track_chart
from sweetspot.ui.diary import DiaryPanel, Drafts, PicturesPanel
from sweetspot.ui.formatting import duration, full_date, kilometers, number
from sweetspot.ui.hover import RouteHover
from sweetspot.ui.kit import Panel, Tile, button, line_label, separator
from sweetspot.ui.map_layer import fetch_in_background, paint_map
from sweetspot.ui.periods import GridBackground, zone_range
from sweetspot.ui.widgets import ShareBar, label

logger = logging.getLogger(__name__)

CARDS_PER_ROW = 4
MAP_PIXELS = 1000  # about the width of the drawing
TIMES = ("moving_time", "elapsed_time", "climbing_time")  # "4h 06m" has no separate unit
CHARTS = (
    ("altitude_m", "altitude", "m", 0),
    ("speed_kmh", "speed", "km/h", 1),
    ("heart_rate_bpm", "heart_rate", "bpm", 0),
    ("power_w", "power", "W", 0),
)


# Colors of the advanced mode; in the usual look they change nothing.
CARD_HUES = {
    "climbing_time": "accent",
    "elevation_gain": "accent",
    "avg_heart_rate": "accent",
}  # the others use the primary color
CHART_HUES = {"speed_kmh": "accent", "heart_rate_bpm": "accent"}


class DetailsPage(QScrollArea):
    """Shows only what the file really has."""

    map_arrived = Signal(int, object)  # drawing number and its MapData
    back_requested = Signal()

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        data_folder: Path,
        language: str,
        on_changed: Callable[[], None],
        ask_about: Callable[[int], None],
    ) -> None:
        super().__init__()
        self.on_changed = on_changed
        self.ask_about = ask_about
        self.drafts: Drafts = {}  # notebook text not saved yet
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
        self.cards: dict[str, Tile] = {}
        self.charts: list[str] = []
        self.max_hr: int | None = None
        self.athlete: Settings | None = None
        self.hr_limits: tuple[int, ...] = ZONE_LIMITS
        self.hover: RouteHover | None = None
        self.zones: list[ShareBar] = []
        self.drawn: tuple[object, ...] | None = None  # what the page was built from
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.refresh()

    def show_activity(self, activity_id: int) -> None:
        self.activity_id = activity_id
        self.drawn = None  # opened on purpose: build again, which also retries the map
        self.refresh()

    def refresh(self) -> None:
        """Rebuild after an edit or deletion; do nothing if what is shown is the same."""
        activity = self._load()
        bikes = tuple((b.id, self._bike_text(b)) for b in list_bikes(self.connection))
        bike = None if activity is None else bike_of(self.connection, activity)
        images = () if activity is None else activity_images(self.connection, activity.id or 0)
        state = (
            activity, tuple(images), bikes, bike, self.athlete, self.library, self.max_hr,
            self.map_url, advanced.is_active(),
        )  # fmt: skip
        if state == self.drawn:
            return
        same_ride = self.drawn is not None and self.drawn[0] == activity
        position = self.verticalScrollBar().value() if same_ride else 0
        self.drawn = state
        self._release_figures()
        page = GridBackground()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(12)
        self.cards, self.charts, self.zones = {}, [], []
        self.power_zones: list[ShareBar] = []
        self.hover = None
        self.pending_map = None
        self.map_canvas = None
        self.drawing += 1
        self.back = button("details.back", self.back_requested.emit)
        layout.addWidget(self.back, 0, Qt.AlignmentFlag.AlignLeft)
        if activity is None:
            layout.addWidget(label(tr("details.none"), "muted"))
        else:
            self._add_header(layout, activity)
            self._add_bike(layout, activity, bikes)
            self._add_contents(layout, activity, bike)
            self._add_diary(layout, activity)
        layout.addStretch()
        self.setWidget(page)
        if position:
            # After the layout has its size again, so adding a picture does not jump up.
            QTimer.singleShot(0, lambda: self.verticalScrollBar().setValue(position))
        self._request_map()

    def _add_diary(self, layout: QVBoxLayout, activity: Activity) -> None:
        self.diary = DiaryPanel(self.connection, activity, self.drafts, self.on_changed)
        self.pictures = PicturesPanel(
            self.connection, self.library, activity.id or 0, self.on_changed
        )
        layout.addWidget(self.diary)
        layout.addWidget(self.pictures)
        row = QHBoxLayout()
        row.addStretch()
        ride_id = activity.id or 0
        row.addWidget(button("assistant.about_ride", partial(self.ask_about, ride_id)))
        layout.addLayout(row)

    def _bike_text(self, bike: Bike) -> str:
        if not bike.weight_kg:
            return bike.name
        return f"{bike.name} ({number(bike.weight_kg, self.language, 1)} kg)"

    def _add_contents(self, layout: QVBoxLayout, activity: Activity, bike: Bike | None) -> None:
        """Numbers, zones and drawings. The stored numbers show even without the file."""
        self.power: RidePower | None = None
        try:
            segments = load_series(self.connection, self.library, activity.id or 0)
        except SweetspotError as error:
            self._add_cards(layout, activity)
            self._add_training_zones(layout, activity)
            layout.addWidget(label(tr(error.message_key, **error.params)))
            self.drawn = None  # the file may come back
            return
        if self.athlete is not None:
            self.power = ride_power(segments, activity, bike, self.athlete)
            segments = self.power.segments
        self._add_cards(layout, activity)
        self._add_analysis(layout, segments)
        self._add_power_note(layout)
        self.hover = RouteHover(segments, self.language)
        self._add_route(layout, activity, segments)
        self._add_training_zones(layout, activity)
        self._add_drawings(layout, segments)

    def _release_figures(self) -> None:
        """Free the old drawings now, without waiting for the garbage collector."""
        old = self.widget()
        if old is not None:
            for canvas in old.findChildren(Canvas):
                canvas.figure.clear()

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
        self.title = line_label(activity.title, "title")
        self.favorite = QPushButton("★" if activity.favorite else "☆")
        tip = tr("favorites.marked" if activity.favorite else "favorites.mark")
        self.favorite.setToolTip(tip)
        self.favorite.setAccessibleName(tip)
        self.favorite.setObjectName("star")
        self.favorite.clicked.connect(lambda: self._toggle_favorite(activity))
        day = full_date(local_date(activity), self.language)
        self.subtitle = line_label(f"{day} · {tr(f'modality.{activity.modality}')}", "note")
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self.title)
        row.addWidget(self.favorite)
        row.addWidget(self.subtitle)
        row.addStretch()
        layout.addLayout(row)

    def _add_bike(
        self,
        layout: QVBoxLayout,
        activity: Activity,
        bikes: tuple[tuple[int | None, str], ...],
    ) -> None:
        self.bike_picker: QComboBox | None = None
        if not bikes:
            return
        picker = QComboBox()
        picker.setAccessibleName(tr("details.bike"))
        picker.setMinimumWidth(180)
        picker.addItem(tr("details.no_bike"), None)
        for bike_id, name in bikes:
            picker.addItem(name, bike_id)
        picker.setCurrentIndex(max(picker.findData(activity.bike_id), 0))
        picker.activated.connect(lambda _: self._change_bike(activity, picker.currentData()))
        self.bike_picker = picker
        row = QHBoxLayout()
        row.addWidget(line_label(tr("details.bike").upper(), "capsName"))
        row.addWidget(picker)
        row.addStretch()
        layout.addLayout(row)

    def _change_bike(self, activity: Activity, bike_id: int | None) -> None:
        set_activity_bike(self.connection, activity.id or 0, bike_id)
        # Later, as with the favorite: the picker would be destroyed while in use.
        QTimer.singleShot(0, self.on_changed)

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
        grid.setSpacing(8)
        values = self._values(activity)
        power = self.power
        estimated = power is not None and power.estimated
        if power is not None and estimated:
            values.append(("est_power", f"~{number(power.average_w, self.language)} W"))
        per_row = max(CARDS_PER_ROW, (len(values) + 1) // 2)  # always two rows at most
        for index, (key, text) in enumerate(values):
            card = Tile(tr(f"details.{key}"), gold=key == "est_power", small=True)
            if key != "est_power":
                card.setProperty("hue", CARD_HUES.get(key, "primary"))
            value, _, unit = (
                text.rpartition(" ") if " " in text and key not in TIMES else (text, "", "")
            )
            card.show_value(value, unit)
            self.cards[key] = card
            grid.addWidget(card, index // per_row, index % per_row)
        layout.addLayout(grid)
        if power is not None and estimated:
            # The assumptions stay one hover away; the header shows the mass used.
            bike = power.bike_name or tr("power.usual_bike")
            mass = number(power.mass_kg, self.language, 1)
            self.cards["est_power"].setToolTip(tr("power.note", mass=mass, bike=bike))
            total = tr("details.total_mass", mass=mass)
            self.subtitle.setText(f"{self.subtitle.text()} · {total}")

    def _add_analysis(self, layout: QVBoxLayout, segments: list[list[Sample]]) -> None:
        """The training numbers of this ride, only in the advanced mode."""
        if not advanced.is_active() or self.power is None or self.athlete is None:
            return
        found = ride_numbers(segments, self.athlete.ftp_w)
        if found is None:
            return
        normalized, intensity, load = found
        mark = "~" if self.power.estimated else ""
        values = (
            ("np", f"{mark}{number(normalized, self.language)}", "W", "primary"),
            (
                "intensity",
                "—" if intensity is None else mark + number(intensity, self.language, 2),
                "",
                "primary" if intensity is None or intensity < 0.75 else "accent",
            ),
            ("load", "—" if load is None else mark + number(load, self.language), "", "accent"),
        )
        row = QHBoxLayout()
        row.setSpacing(8)
        for key, value, unit, hue in values:
            card = Tile(tr(f"details.{key}"), small=True)
            card.setProperty("hue", hue)
            card.show_value(value, unit)
            if value == "—":
                card.setToolTip(tr("performance.no_ftp"))
            self.cards[key] = card
            row.addWidget(card, 1)
        layout.addLayout(row)

    def _add_power_note(self, layout: QVBoxLayout) -> None:
        if self.power is not None and self.power.missing:
            layout.addWidget(label(tr(f"power.no_{self.power.missing}"), "muted"))

    def _add_training_zones(self, layout: QVBoxLayout, activity: Activity) -> None:
        """Power and heart rate side by side; either may be missing."""
        power, athlete = self.power, self.athlete
        columns: list[QWidget] = []
        notes: list[str] = []
        if power is not None and athlete is not None and athlete.ftp_w and power.seconds:
            limits = athlete.power_zone_limits
            spent = zone_seconds(power.seconds, athlete.ftp_w, limits)
            names = [
                zone_range(n, athlete.ftp_w, limits, "power_zone") for n in range(1, len(spent) + 1)
            ]
            title = "details.est_power_zones" if power.estimated else "details.power_zones"
            columns.append(self._zone_column(tr(title), names, spent, self.power_zones))
            notes.append(f"FTP {athlete.ftp_w} W")
        if activity.hr_seconds and self.max_hr is not None:
            spent = zone_seconds(activity.hr_seconds, self.max_hr, self.hr_limits)
            names = [zone_range(n, self.max_hr, self.hr_limits) for n in range(1, len(spent) + 1)]
            columns.append(self._zone_column(tr("details.zones"), names, spent, self.zones))
            notes.append(f"{tr('settings.max_hr')} {self.max_hr} bpm")
        if not columns:
            return
        panel = Panel(tr("details.training_zones"), " · ".join(notes))
        row = QHBoxLayout()
        row.setSpacing(14)
        for index, column in enumerate(columns):
            if index:
                row.addWidget(separator("vline"))
            row.addWidget(column, 1, Qt.AlignmentFlag.AlignTop)
        panel.body.addLayout(row)
        layout.addWidget(panel)

    def _zone_column(
        self, title: str, ranges: list[str], spent: list[float], bars: list[ShareBar]
    ) -> QWidget:
        holder = QWidget()
        inside = QVBoxLayout(holder)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.setSpacing(3)
        inside.addWidget(label(title.upper(), "section2"))
        for index, seconds in enumerate(spent):
            # Seven power zones share the five colors; the hardest ones stay orange.
            color = advanced.zone_color(index)
            bar = ShareBar(f"Z{index + 1} · {ranges[index]}", color)
            bar.bar.setFixedHeight(6)
            share = seconds / sum(spent)
            bar.show_share(f"{duration(seconds)}  {round(share * 100)}%", share)
            inside.addWidget(bar)
            bars.append(bar)
        return holder

    def _add_route(
        self, layout: QVBoxLayout, activity: Activity, segments: list[list[Sample]]
    ) -> None:
        track = track_chart(segments, tr("details.track"), self.map_url is not None)
        if track is None or self.hover is None:
            return
        self.hover.add_track(track)
        state = "details.map_online" if self.map_url else "details.map_offline"
        panel = Panel(tr("details.track"))
        panel.note.setObjectName("chip")
        panel.note.setText(tr(state))
        panel.body.setContentsMargins(6, 6, 6, 8)
        panel.body.addWidget(track)
        footer = QHBoxLayout()
        if self.map_url is None:
            footer.addWidget(label(tr("map.off"), "muted"), 1)
        else:
            footer.addWidget(self._map_note(), 1)
        summary = f"{kilometers(activity.distance_m, self.language)} km · "
        footer.addWidget(line_label(summary + activity.source_format.upper(), "chip"))
        panel.body.addLayout(footer)
        layout.addWidget(panel)
        self.charts.append("track")
        self._prepare_map(segments, track)

    def _add_drawings(self, layout: QVBoxLayout, segments: list[list[Sample]]) -> None:
        if self.hover is None:
            return
        for field, key, unit, decimals in CHARTS:
            if key == "power" and self.power is not None and self.power.estimated:
                key = "est_power"
            hue = CHART_HUES.get(field, "primary")
            title = tr(f"details.{key}")
            canvas = line_chart(
                segments, field, title, unit, advanced.color(hue), advanced.is_active()
            )
            if canvas is not None:
                self.hover.add_chart(canvas, field, unit, decimals)
                self._add_canvas(layout, key, canvas)
        if self.charts:
            layout.addWidget(label(tr("details.hover_help"), "muted"))

    def _map_note(self) -> QLabel:
        """Who the map data comes from."""
        # Fixed text of our own, so reading it as HTML is safe.
        links = (
            ("https://openfreemap.org", "OpenFreeMap"),
            ("https://openmaptiles.org", "© OpenMapTiles"),
            ("https://www.openstreetmap.org/copyright", "© OpenStreetMap contributors"),
        )
        note = QLabel(" · ".join(f'<a href="{url}">{text}</a>' for url, text in links))
        note.setOpenExternalLinks(True)
        return note

    def _add_canvas(self, layout: QVBoxLayout, key: str, canvas: Canvas) -> None:
        box = QFrame()
        box.setObjectName("card")
        inside = QVBoxLayout(box)
        inside.addWidget(canvas)
        self.charts.append(key)
        layout.addWidget(box)
