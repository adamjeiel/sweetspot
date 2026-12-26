# SPDX-License-Identifier: GPL-3.0-only
"""Load the library and summarize it."""

import sqlite3
from datetime import date

from sweetspot.core.totals import Dashboard, build_dashboard
from sweetspot.database.activities import list_activities


def load_dashboard(connection: sqlite3.Connection, day: date) -> Dashboard:
    """Totals of the periods around the day."""
    return build_dashboard(list_activities(connection), day)


def count_activities(connection: sqlite3.Connection) -> int:
    """How many activities the library has."""
    return len(list_activities(connection))
