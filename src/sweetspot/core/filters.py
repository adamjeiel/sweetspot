# SPDX-License-Identifier: GPL-3.0-only
"""Filter the library by date, modality and words."""

import unicodedata
from dataclasses import dataclass
from datetime import date

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.totals import local_date


@dataclass(frozen=True)
class Filters:
    """An empty field does not filter anything."""

    text: str = ""
    modality: Modality | None = None
    first_day: date | None = None
    last_day: date | None = None


def normalize(text: str) -> str:
    """Ignore case and accents, so 'gravel sao joao' finds 'Gravel São João'."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def _matches(activity: Activity, filters: Filters) -> bool:
    day = local_date(activity)
    if filters.modality is not None and activity.modality != filters.modality:
        return False
    if filters.first_day is not None and day < filters.first_day:
        return False
    if filters.last_day is not None and day > filters.last_day:
        return False
    searched = normalize(f"{activity.title} {activity.notes}")
    return all(word in searched for word in normalize(filters.text).split())


def filter_activities(activities: list[Activity], filters: Filters) -> list[Activity]:
    """Keep the activities that satisfy every filter, in the same order."""
    return [a for a in activities if _matches(a, filters)]
