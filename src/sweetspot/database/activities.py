# SPDX-License-Identifier: GPL-3.0-only
"""Save and read activities with plain SQL."""

import json
import sqlite3
from dataclasses import asdict, replace
from datetime import datetime

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import ActivityNotFoundError, DuplicateActivityError


def _to_json(hr_seconds: dict[int, float] | None) -> str | None:
    return None if hr_seconds is None else json.dumps(hr_seconds)


def add_activity(connection: sqlite3.Connection, activity: Activity) -> Activity:
    """Insert a new activity and return it with its id."""
    values = asdict(activity)
    del values["id"]
    values["start_time_utc"] = activity.start_time_utc.isoformat()
    values["hr_seconds"] = _to_json(activity.hr_seconds)
    # Column names come from the dataclass, never from the user.
    columns = ", ".join(values)
    marks = ", ".join(f":{name}" for name in values)
    try:
        with connection:
            cursor = connection.execute(
                f"INSERT INTO activity ({columns}) VALUES ({marks})", values
            )
    except sqlite3.IntegrityError as exc:
        if "activity.file_hash" in str(exc):
            raise DuplicateActivityError("import.error_duplicate") from exc
        raise
    return replace(activity, id=cursor.lastrowid)


def _from_row(row: sqlite3.Row) -> Activity:
    values = dict(row)
    values["start_time_utc"] = datetime.fromisoformat(values["start_time_utc"])
    values["modality"] = Modality(values["modality"])
    if values["hr_seconds"] is not None:
        stored = json.loads(values["hr_seconds"])
        values["hr_seconds"] = {int(bpm): seconds for bpm, seconds in stored.items()}
    values["favorite"] = bool(values["favorite"])
    return Activity(**values)


def list_activities(connection: sqlite3.Connection) -> list[Activity]:
    """Return every activity, newest first."""
    rows = connection.execute("SELECT * FROM activity ORDER BY start_time_utc DESC")
    return [_from_row(row) for row in rows]


def has_file_hash(connection: sqlite3.Connection, file_hash: str) -> bool:
    """Tell whether this exact file is already saved."""
    query = "SELECT 1 FROM activity WHERE file_hash = ?"
    return connection.execute(query, (file_hash,)).fetchone() is not None


def get_activity(connection: sqlite3.Connection, activity_id: int) -> Activity:
    """Return one activity or raise ActivityNotFoundError."""
    row = connection.execute("SELECT * FROM activity WHERE id = ?", (activity_id,)).fetchone()
    if row is None:
        raise ActivityNotFoundError("activity.error_not_found")
    return _from_row(row)


def update_details(
    connection: sqlite3.Connection, activity_id: int, title: str, notes: str, modality: Modality
) -> None:
    """Change only the fields the user is allowed to edit."""
    query = "UPDATE activity SET title = ?, notes = ?, modality = ? WHERE id = ?"
    with connection:
        cursor = connection.execute(query, (title, notes, modality, activity_id))
    if cursor.rowcount == 0:
        raise ActivityNotFoundError("activity.error_not_found")


def update_diary(
    connection: sqlite3.Connection,
    activity_id: int,
    notes: str,
    feeling: int | None,
    effort: int | None,
) -> None:
    query = "UPDATE activity SET notes = ?, feeling = ?, effort = ? WHERE id = ?"
    with connection:
        cursor = connection.execute(query, (notes, feeling, effort, activity_id))
    if cursor.rowcount == 0:
        raise ActivityNotFoundError("activity.error_not_found")


def update_processed(
    connection: sqlite3.Connection,
    activity_id: int,
    climbing_time_s: float | None,
    hr_seconds: dict[int, float] | None,
    processing_version: int,
) -> None:
    """Store values calculated again from the activity file."""
    query = (
        "UPDATE activity SET climbing_time_s = ?, hr_seconds = ?, processing_version = ? "
        "WHERE id = ?"
    )
    values = (climbing_time_s, _to_json(hr_seconds), processing_version, activity_id)
    with connection:
        connection.execute(query, values)


def set_favorite(connection: sqlite3.Connection, activity_id: int, favorite: bool) -> None:
    query = "UPDATE activity SET favorite = ? WHERE id = ?"
    with connection:
        cursor = connection.execute(query, (favorite, activity_id))
    if cursor.rowcount == 0:
        raise ActivityNotFoundError("activity.error_not_found")


def delete_row(connection: sqlite3.Connection, activity_id: int) -> None:
    """Delete one record. The caller opens and closes the transaction."""
    connection.execute("DELETE FROM activity WHERE id = ?", (activity_id,))
