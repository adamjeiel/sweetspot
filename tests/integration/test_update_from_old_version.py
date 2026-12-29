# SPDX-License-Identifier: GPL-3.0-only
"""An old library is copied, upgraded and recalculated without losing anything."""

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path

from sweetspot.database.activities import list_activities
from sweetspot.database.connection import MIGRATIONS
from sweetspot.services.startup import start

POINT = (
    '<trkpt lat="{lat}" lon="0"><ele>{ele}</ele><time>2026-01-01T10:00:{sec:02d}Z</time>'
    "<extensions><hr>150</hr></extensions></trkpt>"
)


def old_library(folder: Path, file_hash: str) -> None:
    """A database as version 1 of the app left it."""
    connection = sqlite3.connect(folder / "library.db")
    connection.executescript((MIGRATIONS / "0001_initial.sql").read_text())
    connection.execute("PRAGMA user_version = 1")
    connection.execute(
        "INSERT INTO activity VALUES (1, ?, '2026/a.gpx', 'gpx', '2026-01-01T10:00:00+00:00', 0,"
        " 'xc', 'Old', '', 50, 50, 111, 10, 8, 9, 150, NULL, NULL, 1)",
        (file_hash,),
    )
    connection.commit()
    connection.close()


def gpx() -> bytes:
    points = "".join(POINT.format(lat=i * 0.0001, ele=100 + i, sec=i * 5) for i in range(11))
    return f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>".encode()


def test_copies_the_database_and_fills_the_new_values(tmp_path: Path) -> None:
    ride = tmp_path / "activities" / "2026" / "a.gpx"
    ride.parent.mkdir(parents=True)
    ride.write_bytes(gpx())
    old_library(tmp_path, hashlib.sha256(gpx()).hexdigest())
    session = start(tmp_path, datetime(2026, 1, 2))
    (activity,) = list_activities(session.connection)
    assert activity.climbing_time_s == 50.0
    assert activity.hr_seconds == {150: 50.0}
    assert activity.processing_version == 2
    assert activity.distance_m == 111  # old values are not touched
    copy = sqlite3.connect(tmp_path / "library-before-v6.db")
    assert copy.execute("PRAGMA user_version").fetchone()[0] == 1
    copy.close()
    session.connection.close()


def test_missing_file_is_left_for_later(tmp_path: Path) -> None:
    old_library(tmp_path, "abc")
    session = start(tmp_path, datetime(2026, 1, 2))
    (activity,) = list_activities(session.connection)
    assert activity.processing_version == 1
    assert activity.hr_seconds is None
    session.connection.close()
