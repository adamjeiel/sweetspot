# SPDX-License-Identifier: GPL-3.0-only
"""Totals calculated from invented points along the equator."""

from sweetspot.core.metrics import add_distance_and_speed, compute_metrics
from sweetspot.core.sample import Sample

DEGREES_PER_10_M = 10 / 111_194.93


def ride(steps: int, seconds: float = 1.0, altitudes: list[float] | None = None) -> list[Sample]:
    """Points 10 m apart."""
    return [
        Sample(
            offset_s=i * seconds,
            latitude_deg=0.0,
            longitude_deg=i * DEGREES_PER_10_M,
            altitude_m=altitudes[i] if altitudes else None,
        )
        for i in range(steps + 1)
    ]


def test_steady_ride() -> None:
    result = compute_metrics([ride(60)])
    assert round(result.distance_m) == 600
    assert result.moving_time_s == 60
    assert round(result.max_speed_kmh or 0) == 36
    assert result.elevation_gain_m is None
    assert not result.suspected_indoor


def test_pause_counts_as_elapsed_but_not_moving() -> None:
    samples = ride(10)
    stopped = Sample(offset_s=610, latitude_deg=0.0, longitude_deg=samples[-1].longitude_deg)
    result = compute_metrics([[*samples, stopped]])
    assert result.elapsed_time_s == 610
    assert result.moving_time_s == 10


def test_small_elevation_noise_is_ignored() -> None:
    result = compute_metrics([ride(4, altitudes=[10.0, 10.5, 10.0, 13.0, 11.0])])
    assert result.elevation_gain_m == 3.0


def test_almost_still_activity_is_flagged_as_indoor() -> None:
    assert compute_metrics([ride(2, seconds=600)]).suspected_indoor


def test_gap_between_segments_is_not_counted() -> None:
    far = [
        Sample(offset_s=1000 + i, latitude_deg=1.0, longitude_deg=i * DEGREES_PER_10_M)
        for i in range(11)
    ]
    result = compute_metrics([ride(10), far])
    assert round(result.distance_m) == 200
    assert result.moving_time_s == 20


def test_points_without_position_add_no_distance() -> None:
    result = compute_metrics([[Sample(offset_s=0), Sample(offset_s=60)]])
    assert result.distance_m == 0
    assert result.avg_speed_kmh is None


def test_series_has_running_distance_and_smoothed_speed() -> None:
    series = add_distance_and_speed(ride(20))
    assert round(series[-1].distance_m or 0) == 200
    assert series[9].speed_kmh is None  # less than 10 s of history
    assert round(series[10].speed_kmh or 0) == 36


def test_series_peak_matches_the_maximum_shown() -> None:
    samples = ride(30)
    speeds = [s.speed_kmh for s in add_distance_and_speed(samples) if s.speed_kmh]
    assert max(speeds) == compute_metrics([samples]).max_speed_kmh


def test_empty_segment() -> None:
    assert add_distance_and_speed([]) == []
