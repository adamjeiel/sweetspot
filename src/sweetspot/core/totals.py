# SPDX-License-Identifier: GPL-3.0-only
"""Dashboard totals by week, month and year, using the local date of each ride."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from sweetspot.core.activity import Activity, Modality


@dataclass(frozen=True)
class Totals:
    """Sums for one period. None means no ride had that value."""

    count: int
    distance_m: float | None
    moving_time_s: float | None
    elevation_gain_m: float | None
    count_by_modality: dict[Modality, int]
    distance_by_modality_m: dict[Modality, float]
    climbing_time_s: float | None
    avg_power_w: float | None
    hr_seconds: dict[int, float]


@dataclass(frozen=True)
class Dashboard:
    """The three periods that contain the chosen day."""

    week: Totals
    month: Totals
    year: Totals


def local_date(activity: Activity) -> date:
    """The calendar day where and when the ride started."""
    return (activity.start_time_utc + timedelta(seconds=activity.utc_offset_s)).date()


def week_start(day: date) -> date:
    """The Sunday on or before the day."""
    # weekday() counts from Monday = 0, so Sunday is 6.
    return day - timedelta(days=(day.weekday() + 1) % 7)


def _sum(values: Iterable[float | None]) -> float | None:
    known = [value for value in values if value is not None]
    return sum(known) if known else None


def _average_power(activities: list[Activity]) -> float | None:
    """Mean power of the rides that have it, longer rides weighing more."""
    pairs = [(a.avg_power_w, a.moving_time_s) for a in activities]
    known = [(power, time) for power, time in pairs if power is not None and time]
    seconds = sum(time for _, time in known)
    return sum(power * time for power, time in known) / seconds if seconds else None


def _merge_heart_rates(activities: list[Activity]) -> dict[int, float]:
    merged: dict[int, float] = {}
    for activity in activities:
        for bpm, seconds in (activity.hr_seconds or {}).items():
            merged[bpm] = merged.get(bpm, 0.0) + seconds
    return merged


def total(activities: list[Activity]) -> Totals:
    """Add up a list of activities."""
    return Totals(
        count=len(activities),
        distance_m=_sum(a.distance_m for a in activities),
        moving_time_s=_sum(a.moving_time_s for a in activities),
        elevation_gain_m=_sum(a.elevation_gain_m for a in activities),
        count_by_modality={m: sum(a.modality == m for a in activities) for m in Modality},
        distance_by_modality_m={
            m: sum(a.distance_m or 0.0 for a in activities if a.modality == m) for m in Modality
        },
        climbing_time_s=_sum(a.climbing_time_s for a in activities),
        avg_power_w=_average_power(activities),
        hr_seconds=_merge_heart_rates(activities),
    )


def build_dashboard(activities: list[Activity], day: date) -> Dashboard:
    """Totals of the week, month and year around the day."""
    dated = [(local_date(a), a) for a in activities]
    return Dashboard(
        week=total([a for d, a in dated if week_start(d) == week_start(day)]),
        month=total([a for d, a in dated if (d.year, d.month) == (day.year, day.month)]),
        year=total([a for d, a in dated if d.year == day.year]),
    )
