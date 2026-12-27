# SPDX-License-Identifier: GPL-3.0-only
"""Change what the user may edit in an activity."""

import sqlite3

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import InvalidActivityError
from sweetspot.database.activities import get_activity, set_favorite, update_details


def edit_activity(
    connection: sqlite3.Connection,
    activity_id: int,
    title: str,
    notes: str,
    modality: Modality,
) -> Activity:
    """Save the new details and return the updated activity."""
    title = title.strip()
    if not title:
        raise InvalidActivityError("activity.error_empty_title")
    update_details(connection, activity_id, title, notes.strip(), modality)
    return get_activity(connection, activity_id)


def mark_favorite(connection: sqlite3.Connection, activity_id: int, favorite: bool) -> None:
    set_favorite(connection, activity_id, favorite)
