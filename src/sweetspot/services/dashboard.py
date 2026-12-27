# SPDX-License-Identifier: GPL-3.0-only
"""Load the library and summarize it."""

import sqlite3
from datetime import date

from sweetspot.core.activity import Activity
from sweetspot.core.totals import Dashboard, build_dashboard, total
from sweetspot.core.zones import estimate_max_hr
from sweetspot.database.activities import list_activities


def load_dashboard(connection: sqlite3.Connection, day: date) -> Dashboard:
    """Totals of the periods around the day."""
    return build_dashboard(list_activities(connection), day)


def count_activities(connection: sqlite3.Connection) -> int:
    """How many activities the library has."""
    return len(list_activities(connection))


def estimated_max_heart_rate(connection: sqlite3.Connection) -> int | None:
    """The highest heart rate found in all the rides."""
    return estimate_max_hr(total(list_activities(connection)).hr_seconds)


def latest_activity(connection: sqlite3.Connection) -> Activity | None:
    """The ride that started last."""
    activities = list_activities(connection)
    return activities[0] if activities else None
