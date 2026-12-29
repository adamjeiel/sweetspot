# SPDX-License-Identifier: GPL-3.0-only
"""Matplotlib drawings inside Qt."""

from collections.abc import Sequence
from math import isnan, nan

from matplotlib.axes import Axes
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtGui import QWheelEvent

from sweetspot.core.mercator import project, view_box
from sweetspot.core.sample import Sample
from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.plot_data import chart_points, track_points

# Width over height of the route drawing, used to choose which tiles to ask for.
MAP_ASPECT = 2.2


class Canvas(FigureCanvasQTAgg):
    """A figure that lets the mouse wheel scroll the page behind it."""

    def __init__(self, height: int) -> None:
        super().__init__(Figure(layout="constrained"))
        self.setMinimumHeight(height)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 (Qt name)
        event.ignore()


def line_chart(
    segments: Sequence[Sequence[Sample]],
    field: str,
    title: str,
    unit: str,
    color: str = "",
    filled: bool = False,
) -> Canvas | None:
    """A value along the distance, or None if the file never recorded it."""
    kilometres, values = chart_points(segments, field)
    if all(isnan(value) for value in values):
        return None
    canvas = Canvas(220)
    canvas.setAccessibleName(title)
    axes = canvas.figure.add_subplot()
    color = color or theme.now.primary
    axes.plot(kilometres, values, color=color, linewidth=1)
    if filled:
        low = min(v for v in values if not isnan(v))
        axes.fill_between(kilometres, values, low, color=color, alpha=0.18, linewidth=0)
    axes.set_title(title, loc="left", fontsize=10)
    axes.set_xlabel("km", fontsize=8)
    axes.set_ylabel(unit, fontsize=8)
    axes.tick_params(labelsize=8)
    axes.grid(alpha=0.3)
    axes.margins(x=0)
    return canvas


def _mark_ends(axes: Axes, points: Sequence[tuple[float, float]]) -> None:
    """Where the ride started and finished."""
    for (x, y), key, color in (
        (points[0], "details.start", theme.now.title),
        (points[-1], "details.finish", theme.now.accent),
    ):
        axes.scatter(
            [x], [y], s=60, color=color, edgecolors=theme.now.surface, linewidths=2, zorder=5
        )
        axes.annotate(
            tr(key).upper(), (x, y), xytext=(0, -15), textcoords="offset points",
            ha="center", fontsize=8, fontweight="bold", color=color, zorder=5,
        )  # fmt: skip


def track_chart(
    segments: Sequence[Sequence[Sample]], title: str, with_map: bool = False
) -> Canvas | None:
    """The shape of the route, ready to receive a map behind it."""
    longitudes, latitudes = track_points(segments)
    points = [
        (nan, nan) if isnan(lon) else project(lon, lat)
        for lon, lat in zip(longitudes, latitudes, strict=True)
    ]
    xs, ys = [x for x, _ in points], [y for _, y in points]
    known = [(x, y) for x, y in points if not isnan(x)]
    if not known:
        return None
    canvas = Canvas(320)
    canvas.setFixedHeight(320)  # the figure's own default is too tall here
    canvas.setAccessibleName(title)
    axes = canvas.figure.add_subplot()
    if with_map:  # a white edge keeps the line readable over roads and forests
        axes.plot(xs, ys, color=theme.now.surface, linewidth=5, zorder=1)
    axes.plot(xs, ys, color=theme.now.primary, linewidth=2.5 if with_map else 1.5, zorder=2)
    left, top, right, bottom = view_box([x for x, _ in known], [y for _, y in known], MAP_ASPECT)
    axes.set_xlim(left, right, auto=None)
    axes.set_ylim(bottom, top, auto=None)  # y grows to the south
    axes.set_aspect("equal", adjustable="datalim")
    _mark_ends(axes, known)
    if with_map:
        axes.set_axis_off()
    else:  # a plain grid stands in for the map
        axes.set_axis_on()
        axes.grid(True, color=theme.now.line, linewidth=0.8)
        axes.tick_params(length=0, labelbottom=False, labelleft=False)
        axes.spines[:].set_visible(False)
    return canvas
