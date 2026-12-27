# SPDX-License-Identifier: GPL-3.0-only
"""Point at a chart or at the route and every drawing marks the same moment."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import cos, radians

from matplotlib.backend_bases import Event, MouseEvent
from matplotlib.lines import Line2D

from sweetspot.core.sample import Sample
from sweetspot.ui.charts import Canvas
from sweetspot.ui.formatting import number
from sweetspot.ui.plot_data import nearest_index, route_samples
from sweetspot.ui.theme import MUTED, ORANGE


@dataclass
class _Chart:
    canvas: Canvas
    cursor: Line2D
    field: str
    unit: str
    decimals: int


class RouteHover:
    """Keeps the drawings of one activity in step. The page must hold on to it."""

    def __init__(self, segments: Sequence[Sequence[Sample]], language: str) -> None:
        self.language = language
        self.kilometres, self.samples = route_samples(segments)
        self.charts: list[_Chart] = []
        self.track: Canvas | None = None
        self.marker: Line2D | None = None

    def add_chart(self, canvas: Canvas, field: str, unit: str, decimals: int) -> None:
        axes = canvas.figure.axes[0]
        cursor = axes.axvline(0, color=MUTED, linewidth=0.8, visible=False)
        self.charts.append(_Chart(canvas, cursor, field, unit, decimals))
        canvas.mpl_connect("motion_notify_event", self._over_chart)
        canvas.mpl_connect("figure_leave_event", self._leave)

    def add_track(self, canvas: Canvas) -> None:
        axes = canvas.figure.axes[0]
        (self.marker,) = axes.plot([], [], "o", color=ORANGE, markersize=9)
        self.track = canvas
        canvas.mpl_connect("motion_notify_event", self._over_track)
        canvas.mpl_connect("figure_leave_event", self._leave)

    def show(self, index: int | None) -> None:
        """Mark one sample everywhere, or clear the marks with None."""
        sample = None if index is None else self.samples[index]
        where = "" if index is None else f"km {number(self.kilometres[index], self.language, 1)}"
        for chart in self.charts:
            text = ""
            if index is not None:
                chart.cursor.set_xdata([self.kilometres[index]] * 2)
                value = getattr(sample, chart.field)
                text = f"{where} · {number(value, self.language, chart.decimals)} {chart.unit}"
            chart.cursor.set_visible(index is not None)
            chart.canvas.figure.axes[0].set_title(text, loc="right", fontsize=10)
            chart.canvas.draw_idle()
        if self.track is None or self.marker is None:
            return
        known = sample and sample.longitude_deg is not None and sample.latitude_deg is not None
        if sample and known:
            self.marker.set_data([sample.longitude_deg], [sample.latitude_deg])
        else:
            self.marker.set_data([], [])
        self.track.figure.axes[0].set_title(where, loc="right", fontsize=10)
        self.track.draw_idle()

    def _leave(self, event: Event) -> None:
        self.show(None)

    def _over_chart(self, event: Event) -> None:
        if isinstance(event, MouseEvent) and event.inaxes and event.xdata is not None:
            self.show(nearest_index(self.kilometres, event.xdata))

    def _over_track(self, event: Event) -> None:
        if not isinstance(event, MouseEvent) or event.xdata is None or event.ydata is None:
            return
        x, y = event.xdata, event.ydata
        # A degree of longitude is shorter than one of latitude.
        shrink = cos(radians(y))
        placed = [
            (((s.longitude_deg - x) * shrink) ** 2 + (s.latitude_deg - y) ** 2, index)
            for index, s in enumerate(self.samples)
            if s.longitude_deg is not None and s.latitude_deg is not None
        ]
        if placed:
            self.show(min(placed)[1])
