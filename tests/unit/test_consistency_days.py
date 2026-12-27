# SPDX-License-Identifier: GPL-3.0-only
"""The grid starts on a Sunday, ends today and adds up rides of the same day."""

from datetime import UTC, date, datetime

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.consistency import Day, recent_days


def ride(day: int, seconds: float) -> Activity:
    return Activity(
        id=day, file_hash=str(day), file_path="a.gpx", source_format="gpx",
        start_time_utc=datetime(2026, 12, day, 12, tzinfo=UTC), utc_offset_s=0,
        modality=Modality.ROAD, title="", notes="", moving_time_s=seconds,
        elapsed_time_s=seconds, distance_m=10_000, elevation_gain_m=None, avg_speed_kmh=None,
        max_speed_kmh=None, avg_heart_rate_bpm=None, avg_power_w=None, avg_cadence_rpm=None,
        processing_version=1,
    )  # fmt: skip


def test_grid_and_sums() -> None:
    days = recent_days([ride(22, 1800), ride(22, 1800)], date(2026, 12, 23))
    assert days[0].date == date(2026, 9, 20) and days[0].date.weekday() == 6
    assert days[-1].date == date(2026, 12, 23) and len(days) == 13 * 7 + 4
    assert days[-2] == Day(date(2026, 12, 22), 2, 3600, 20_000)
    assert (days[-2].level, days[-1].level) == (2, 0)


def test_levels() -> None:
    hours = (0.5, 1, 2, 3, 6)
    assert [Day(date.min, 1, h * 3600, 0).level for h in hours] == [1, 2, 3, 4, 4]
