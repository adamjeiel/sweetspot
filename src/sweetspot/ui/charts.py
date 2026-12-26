# SPDX-License-Identifier: GPL-3.0-only
"""Matplotlib drawings inside Qt."""

from collections.abc import Sequence
from math import cos, isnan, radians

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtGui import QWheelEvent

from sweetspot.core.sample import Sample
from sweetspot.ui.plot_data import chart_points, track_points
from sweetspot.ui.theme import TEAL


class Canvas(FigureCanvasQTAgg):
    """A figure that lets the mouse wheel scroll the page behind it."""

    def __init__(self, height: int) -> None:
        super().__init__(Figure(layout="constrained"))
        self.setMinimumHeight(height)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 (Qt name)
        event.ignore()


def line_chart(
    segments: Sequence[Sequence[Sample]], field: str, title: str, unit: str
) -> Canvas | None:
    """A value along the distance, or None if the file never recorded it."""
    kilometres, values = chart_points(segments, field)
    if all(isnan(value) for value in values):
        return None
    canvas = Canvas(220)
    canvas.setAccessibleName(title)
    axes = canvas.figure.add_subplot()
    axes.plot(kilometres, values, color=TEAL, linewidth=1)
    axes.set_title(title, loc="left", fontsize=10)
    axes.set_xlabel("km", fontsize=8)
    axes.set_ylabel(unit, fontsize=8)
    axes.tick_params(labelsize=8)
    axes.grid(alpha=0.3)
    axes.margins(x=0)
    return canvas


def track_chart(segments: Sequence[Sequence[Sample]], title: str) -> Canvas | None:
    """The shape of the route, without any map."""
    longitudes, latitudes = track_points(segments)
    known = [value for value in latitudes if not isnan(value)]
    if not known:
        return None
    canvas = Canvas(360)
    canvas.setAccessibleName(title)
    axes = canvas.figure.add_subplot()
    axes.plot(longitudes, latitudes, color=TEAL, linewidth=1.5)
    # A degree of longitude is shorter than one of latitude away from the equator.
    axes.set_aspect(1 / cos(radians(sum(known) / len(known))), adjustable="datalim")
    axes.set_title(title, loc="left", fontsize=10)
    axes.set_axis_off()
    return canvas
