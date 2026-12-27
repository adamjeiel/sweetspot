# SPDX-License-Identifier: GPL-3.0-only
"""Repeated roads stand out; a ride far away does not shrink the drawing."""

from sweetspot.core.heatmap import CELL, build_heatmap


def road(y: float, start: float = 0.3) -> list[list[tuple[float, float]]]:
    return [[(start + i * CELL, y) for i in range(50)]]


def test_repeated_road_is_the_peak() -> None:
    other = [[(0.3, 0.4 + i * CELL) for i in range(1, 50)]]
    heat = build_heatmap([road(0.4), road(0.4), road(0.4), other])
    assert heat is not None and heat.routes == heat.total == 4
    levels = {line[4] for line in heat.lines}
    assert {0, 3} <= levels


def test_far_ride_is_left_out() -> None:
    heat = build_heatmap([road(0.4), road(0.4), road(0.6)])
    assert heat is not None and (heat.routes, heat.total) == (2, 3)


def test_gaps_and_empty_rides_draw_nothing() -> None:
    assert build_heatmap([]) is None
    assert build_heatmap([[[(0.3, 0.4), (0.31, 0.4)]]]) is None
