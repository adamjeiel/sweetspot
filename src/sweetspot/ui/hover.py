# SPDX-License-Identifier: GPL-3.0-only
"""Point at a chart or at the route and every drawing marks the same moment."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from matplotlib.artist import Artist
from matplotlib.backend_bases import Event, MouseEvent
from matplotlib.lines import Line2D
from matplotlib.text import Text

from sweetspot.core.mercator import project
from sweetspot.core.sample import Sample
from sweetspot.ui import theme
from sweetspot.ui.charts import Canvas
from sweetspot.ui.formatting import number
from sweetspot.ui.plot_data import nearest_index, route_samples


class _Overlay:
    """Marks painted over a finished drawing, so moving them costs almost nothing."""

    def __init__(self, canvas: Canvas, artists: Sequence[Artist]) -> None:
        self.canvas = canvas
        self.artists = artists
        self.background: object = None  # the drawing without the marks
        for artist in artists:
            artist.set_animated(True)  # left out of the normal drawing
        canvas.mpl_connect("draw_event", self._remember)

    def paint(self) -> None:
        if self.background is None:
            self.canvas.draw_idle()
            return
        self.canvas.restore_region(self.background)  # type: ignore[arg-type]
        self._draw()
        self.canvas.blit(self.canvas.figure.bbox)

    def _remember(self, event: Event) -> None:
        """After a full drawing, keep a copy and put the marks back on top."""
        self.background = self.canvas.copy_from_bbox(self.canvas.figure.bbox)
        self._draw()

    def _draw(self) -> None:
        axes = self.canvas.figure.axes[0]
        for artist in self.artists:
            axes.draw_artist(artist)


@dataclass
class _Chart:
    overlay: _Overlay
    cursor: Line2D
    where: Text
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
        self.where: Text | None = None
        self.overlay: _Overlay | None = None
        self.shown: int | None = None
        # Projected once: doing it on every mouse move made the route lag.
        placed = [
            (*project(s.longitude_deg, s.latitude_deg), index)
            for index, s in enumerate(self.samples)
            if s.longitude_deg is not None and s.latitude_deg is not None
        ]
        self.points = np.array(placed, dtype=float).reshape(-1, 3)

    def add_chart(self, canvas: Canvas, field: str, unit: str, decimals: int) -> None:
        axes = canvas.figure.axes[0]
        cursor = axes.axvline(0, color=theme.now.muted, linewidth=0.8, visible=False)
        where = axes.set_title("", loc="right", fontsize=10)
        overlay = _Overlay(canvas, (cursor, where))
        self.charts.append(_Chart(overlay, cursor, where, field, unit, decimals))
        canvas.mpl_connect("motion_notify_event", self._over_chart)
        canvas.mpl_connect("figure_leave_event", self._leave)

    def add_track(self, canvas: Canvas) -> None:
        axes = canvas.figure.axes[0]
        (self.marker,) = axes.plot([], [], "o", color=theme.now.accent, markersize=9, zorder=3)
        self.where = axes.set_title("", loc="right", fontsize=10)
        self.overlay = _Overlay(canvas, (self.marker, self.where))
        self.track = canvas
        canvas.mpl_connect("motion_notify_event", self._over_track)
        canvas.mpl_connect("figure_leave_event", self._leave)

    def show(self, index: int | None) -> None:
        """Mark one sample everywhere, or clear the marks with None."""
        if index == self.shown:
            return
        self.shown = index
        sample = None if index is None else self.samples[index]
        where = "" if index is None else f"km {number(self.kilometres[index], self.language, 1)}"
        for chart in self.charts:
            text = ""
            if index is not None:
                chart.cursor.set_xdata([self.kilometres[index]] * 2)
                value = getattr(sample, chart.field)
                text = f"{where} · {number(value, self.language, chart.decimals)} {chart.unit}"
            chart.cursor.set_visible(index is not None)
            chart.where.set_text(text)
            chart.overlay.paint()
        if self.overlay is None or self.marker is None or self.where is None:
            return
        if sample and sample.longitude_deg is not None and sample.latitude_deg is not None:
            x, y = project(sample.longitude_deg, sample.latitude_deg)
            self.marker.set_data([x], [y])
        else:
            self.marker.set_data([], [])
        self.where.set_text(where)
        self.overlay.paint()

    def _leave(self, event: Event) -> None:
        self.show(None)

    def _over_chart(self, event: Event) -> None:
        if isinstance(event, MouseEvent) and event.inaxes and event.xdata is not None:
            self.show(nearest_index(self.kilometres, event.xdata))

    def _over_track(self, event: Event) -> None:
        if not isinstance(event, MouseEvent) or event.xdata is None or event.ydata is None:
            return
        if not len(self.points):
            return
        distances = (self.points[:, 0] - event.xdata) ** 2 + (self.points[:, 1] - event.ydata) ** 2
        self.show(int(self.points[int(distances.argmin()), 2]))
