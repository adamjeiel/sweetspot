# SPDX-License-Identifier: GPL-3.0-only
"""Search the library."""

import sqlite3

from sweetspot.core.activity import Activity
from sweetspot.core.filters import Filters, filter_activities
from sweetspot.database.activities import list_activities


def search_activities(connection: sqlite3.Connection, filters: Filters) -> list[Activity]:
    """Matching activities, newest first."""
    return filter_activities(list_activities(connection), filters)
