# SPDX-License-Identifier: GPL-3.0-only
"""One position is marked on the route and on every chart, then cleared."""

from PySide6.QtWidgets import QApplication

from sweetspot.core.mercator import project
from sweetspot.core.sample import Sample
from sweetspot.ui.charts import line_chart, track_chart
from sweetspot.ui.hover import RouteHover
from sweetspot.ui.plot_data import nearest_index

SEGMENT = [Sample(i, 0.0, i / 1000, altitude_m=100.0 + i, distance_m=i * 1000.0) for i in range(4)]


def test_nearest_sample() -> None:
    assert nearest_index([0.0, 1.0, 2.0], 1.4) == 1
    assert nearest_index([0.0, 1.0, 2.0], 9.0) == 2
    assert nearest_index([], 1.0) is None


def test_marks_and_clears(application: QApplication) -> None:
    hover = RouteHover([SEGMENT], "pt-BR")
    chart = line_chart([SEGMENT], "altitude_m", "Altitude", "m")
    track = track_chart([SEGMENT], "Route")
    assert chart is not None and track is not None
    hover.add_chart(chart, "altitude_m", "m", 0)
    hover.add_track(track)
    hover.show(2)
    assert chart.figure.axes[0].get_title(loc="right") == "km 2,0 · 102 m"
    assert hover.marker is not None
    assert list(hover.marker.get_xdata()) == [project(0.002, 0.0)[0]]
    hover.show(None)
    assert chart.figure.axes[0].get_title(loc="right") == ""
    assert list(hover.marker.get_xdata()) == []


def test_moving_over_the_route_does_not_redraw_it(application: QApplication) -> None:
    hover = RouteHover([SEGMENT], "pt-BR")
    chart = line_chart([SEGMENT], "altitude_m", "Altitude", "m")
    track = track_chart([SEGMENT], "Route")
    assert chart is not None and track is not None
    hover.add_chart(chart, "altitude_m", "m", 0)
    hover.add_track(track)
    drawings: list[object] = []
    for canvas in (chart, track):
        canvas.draw()
        canvas.mpl_connect("draw_event", drawings.append)
    for index in (1, 2, 3, None):
        hover.show(index)
    application.processEvents()
    assert drawings == []
