# SPDX-License-Identifier: GPL-3.0-only
"""Load the library and summarize it."""

import sqlite3

from sweetspot.core.activity import Activity
from sweetspot.core.totals import total
from sweetspot.core.zones import estimate_max_hr
from sweetspot.database.activities import list_activities


def estimated_max_heart_rate(connection: sqlite3.Connection) -> int | None:
    """The highest heart rate found in all the rides."""
    return estimate_max_hr(total(list_activities(connection)).hr_seconds)


def all_activities(connection: sqlite3.Connection) -> list[Activity]:
    return list_activities(connection)
