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


def load_activity(connection: sqlite3.Connection, activity_id: int) -> Activity:
    """The stored summary of one activity."""
    return get_activity(connection, activity_id)


def load_series(
    connection: sqlite3.Connection, library: Path, activity_id: int
) -> list[list[Sample]]:
    """Read the stored file again and return its segments, ready to plot."""
    return read_series(library, get_activity(connection, activity_id))


def read_series(library: Path, activity: Activity) -> list[list[Sample]]:
    """Same, for an activity already loaded. Does not touch the database."""
    try:
        data = (library / activity.file_path).read_bytes()
        if hashlib.sha256(data).hexdigest() != activity.file_hash:
            raise ActivityFileError("activity.error_file")
        track = parse_gpx(data)
    except (OSError, ImportRejectedError) as exc:
        raise ActivityFileError("activity.error_file") from exc
    return [add_distance_and_speed(segment) for segment in track.segments]
