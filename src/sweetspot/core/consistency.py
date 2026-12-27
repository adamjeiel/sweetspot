# SPDX-License-Identifier: GPL-3.0-only
"""How much the athlete rode on each of the last days."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from sweetspot.core.activity import Activity
from sweetspot.core.totals import local_date, week_start

WEEKS = 14


@dataclass(frozen=True)
class Day:
    """The sum of one calendar day."""

    date: date
    count: int
    seconds: float
    distance_m: float

    @property
    def level(self) -> int:
        """0 is rest; 1 to 4 are up to 1 h, 2 h, 3 h and longer."""
        if not self.count:
            return 0
        return 1 + sum(self.seconds >= hours * 3600 for hours in (1, 2, 3))


def recent_days(activities: Sequence[Activity], today: date, weeks: int = WEEKS) -> list[Day]:
    """Every day from the first Sunday shown until today, oldest first."""
    first = week_start(today) - timedelta(weeks=weeks - 1)
    dated: dict[date, list[Activity]] = {}
    for activity in activities:
        dated.setdefault(local_date(activity), []).append(activity)
    days = []
    for offset in range((today - first).days + 1):
        day = first + timedelta(days=offset)
        rides = dated.get(day, [])
        seconds = sum(
            a.elapsed_time_s if a.moving_time_s is None else a.moving_time_s for a in rides
        )
        days.append(Day(day, len(rides), seconds, sum(a.distance_m or 0.0 for a in rides)))
    return days
