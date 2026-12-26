# SPDX-License-Identifier: GPL-3.0-only
"""Holes in the data stay holes in the drawing."""

from math import isnan

from sweetspot.core.sample import Sample
from sweetspot.ui.plot_data import chart_points, track_points


def point(offset: float, lon: float, distance: float, hr: int | None = None) -> Sample:
    return Sample(offset, 0.0, lon, distance_m=distance, heart_rate_bpm=hr)


def test_distance_continues_across_segments() -> None:
    segments = [[point(0, 0, 0, 100), point(1, 0, 1000)], [point(9, 0, 500, 120)]]
    kilometres, values = chart_points(segments, "heart_rate_bpm")
    assert kilometres == [0, 1, 1, 1.5, 1.5]
    assert values[0] == 100 and isnan(values[1])


def test_track_breaks_only_on_a_long_jump() -> None:
    pause = [point(0, 0, 0), point(100, 0.0001, 0)]  # stopped, same place
    jump = [point(0, 0, 0), point(100, 0.01, 0)]  # 1 km without recording
    assert [isnan(v) for v in track_points([pause])[0]] == [False, False, True]
    assert [isnan(v) for v in track_points([jump])[0]] == [False, True, False, True]
