# SPDX-License-Identifier: GPL-3.0-only
"""Period limits: Sunday, local date, month and year."""

from dataclasses import replace
from datetime import UTC, date, datetime

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.totals import week_start
from sweetspot.core.trends import overview

RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 12, 27, 12, tzinfo=UTC), -10800, Modality.XC,
    "Ride", "", 60.0, 60.0, 1000.0, None, 6.0, 8.0, None, None, None, 1,
)  # fmt: skip


def on(*moment: int) -> Activity:
    return replace(RIDE, start_time_utc=datetime(*moment, tzinfo=UTC))


def test_week_starts_on_sunday() -> None:
    assert week_start(date(2026, 12, 27)) == date(2026, 12, 27)  # Sunday
    assert week_start(date(2026, 12, 26)) == date(2026, 12, 20)  # Saturday


def test_local_date_decides_the_week() -> None:
    # 02:00 UTC on Sunday is still Saturday night at UTC-3.
    activities = [on(2026, 12, 27, 2), on(2026, 12, 27, 12)]
    assert overview(activities, date(2026, 12, 27), "week").totals.count == 1


def test_week_can_cross_the_year() -> None:
    rides = [on(2026, 12, 29, 12), on(2027, 1, 1, 12)]
    counts = [overview(rides, date(2027, 1, 1), k).totals.count for k in ("week", "month", "year")]
    assert counts == [2, 1, 1]


def test_sums_ignore_missing_values() -> None:
    other = replace(RIDE, distance_m=None, modality=Modality.ROAD)
    totals = overview([RIDE, other], date(2026, 12, 27), "week").totals
    assert totals.distance_m == 1000
    assert totals.moving_time_s == 120
    assert totals.elevation_gain_m is None
    assert totals.distance_by_modality_m == {
        Modality.ROAD: 0,
        Modality.GRAVEL: 0,
        Modality.XC: 1000,
    }
    assert totals.count_by_modality == {Modality.ROAD: 1, Modality.GRAVEL: 0, Modality.XC: 1}


def test_empty_library() -> None:
    assert overview([], date(2026, 1, 1), "year").totals.distance_m is None


def test_compares_the_same_number_of_days() -> None:
    rides = [on(2026, 11, 2, 12), on(2026, 11, 20, 12), on(2026, 12, 1, 12)]
    result = overview(rides, date(2026, 12, 5), "month")
    assert (result.totals.count, result.previous.count) == (1, 1)
    assert result.history[-2].count == 2


def test_month_is_split_into_sunday_weeks() -> None:
    bars = overview([on(2026, 12, 7, 12)], date(2026, 12, 14), "month").bars
    assert [b.start.day for b in bars] == [1, 6, 13, 20, 27]
    assert [b.distance_m for b in bars] == [0.0, 1000.0, 0.0, None, None]
