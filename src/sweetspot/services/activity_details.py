# SPDX-License-Identifier: GPL-3.0-only
"""Point-by-point data of one activity, for charts and the track drawing."""

import hashlib
import sqlite3
from pathlib import Path

from sweetspot.core.activity import Activity
from sweetspot.core.errors import ActivityFileError, ImportRejectedError
from sweetspot.core.metrics import add_distance_and_speed
from sweetspot.core.sample import Sample
from sweetspot.database.activities import get_activity
from sweetspot.importers.gpx import parse_gpx

KEPT_RIDES = 3
# By file hash, so an entry can never belong to different contents.
_recent: dict[str, list[list[Sample]]] = {}


def load_activity(connection: sqlite3.Connection, activity_id: int) -> Activity:
    """The stored summary of one activity."""
    return get_activity(connection, activity_id)


def load_series(
    connection: sqlite3.Connection, library: Path, activity_id: int
) -> list[list[Sample]]:
    """Segments of one activity, ready to plot. The last few stay in memory.

    The file is still read and checked every time; only the parsing is skipped.
    """
    activity = get_activity(connection, activity_id)
    data = _checked_bytes(library, activity)
    found = _recent.pop(activity.file_hash, None)
    if found is None:
        found = _parse(data)
    _recent[activity.file_hash] = found  # now the newest
    while len(_recent) > KEPT_RIDES:
        del _recent[next(iter(_recent))]
    return found


def read_series(library: Path, activity: Activity) -> list[list[Sample]]:
    """Same, for an activity already loaded. No cache and no database."""
    return _parse(_checked_bytes(library, activity))


def _checked_bytes(library: Path, activity: Activity) -> bytes:
    try:
        data = (library / activity.file_path).read_bytes()
    except OSError as exc:
        raise ActivityFileError("activity.error_file") from exc
    if hashlib.sha256(data).hexdigest() != activity.file_hash:
        raise ActivityFileError("activity.error_file")
    return data


def _parse(data: bytes) -> list[list[Sample]]:
    try:
        track = parse_gpx(data)
    except ImportRejectedError as exc:
        raise ActivityFileError("activity.error_file") from exc
    return [add_distance_and_speed(segment) for segment in track.segments]
