# SPDX-License-Identifier: GPL-3.0-only
"""A week, month or year: its totals, how it compares and how it is split."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from sweetspot.core.activity import Activity
from sweetspot.core.totals import Totals, local_date, total, week_start

KINDS = ("week", "month", "year")
HISTORY = 6  # periods in the small trend line, the current one included


@dataclass(frozen=True)
class Bar:
    """Distance of one day, week or month of the period."""

    start: date
    distance_m: float | None  # None when it has not happened yet


@dataclass(frozen=True)
class Overview:
    """Everything the dashboard shows about one period."""

    kind: str
    totals: Totals
    previous: Totals  # the period before, up to the same number of days
    history: list[Totals]  # oldest first
    bars: list[Bar]


def period_start(kind: str, day: date) -> date:
    if kind == "week":
        return week_start(day)
    return day.replace(day=1) if kind == "month" else date(day.year, 1, 1)


def _next_start(kind: str, start: date) -> date:
    if kind == "week":
        return start + timedelta(days=7)
    if kind == "month":
        return (start + timedelta(days=31)).replace(day=1)
    return date(start.year + 1, 1, 1)


def _between(dated: list[tuple[date, Activity]], first: date, last: date) -> Totals:
    return total([a for d, a in dated if first <= d <= last])


def _bar_starts(kind: str, start: date) -> list[date]:
    """Days of a week, weeks of a month (starting on Sunday) or months of a year."""
    if kind == "year":
        return [date(start.year, month, 1) for month in range(1, 13)]
    end = _next_start(kind, start)
    days = [start + timedelta(days=i) for i in range((end - start).days)]
    if kind == "week":
        return days
    return [d for d in days if d == start or d == week_start(d)]


def overview(activities: Sequence[Activity], day: date, kind: str) -> Overview:
    """Summarize the period that contains the day."""
    dated = [(local_date(a), a) for a in activities]
    start = period_start(kind, day)
    starts = [start]
    while len(starts) < HISTORY:
        starts.insert(0, period_start(kind, starts[0] - timedelta(days=1)))
    history = [_between(dated, s, _next_start(kind, s) - timedelta(days=1)) for s in starts[:-1]]
    totals = _between(dated, start, day)
    # Comparing a week that just began with a whole week would always look bad.
    until = min(starts[-2] + (day - start), start - timedelta(days=1))
    bar_starts = _bar_starts(kind, start)
    ends = [*bar_starts[1:], _next_start(kind, start)]
    bars = []
    for first, end in zip(bar_starts, ends, strict=True):
        meters = None
        if first <= day:
            meters = _between(dated, first, end - timedelta(days=1)).distance_m or 0.0
        bars.append(Bar(first, meters))
    return Overview(kind, totals, _between(dated, starts[-2], until), [*history, totals], bars)
