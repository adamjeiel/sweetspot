# SPDX-License-Identifier: GPL-3.0-only
"""Saving and reading activities in a temporary database."""

import sqlite3
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import DuplicateActivityError
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.database.connection import migrate, open_database

RIDE = Activity(
    id=None,
    file_hash="abc",
    file_path="2026/ride.gpx",
    source_format="gpx",
    start_time_utc=datetime(2026, 2, 8, 11, 39, tzinfo=UTC),
    utc_offset_s=-10800,
    modality=Modality.XC,
    title="Trail",
    notes="",
    moving_time_s=3600.0,
    elapsed_time_s=4000.0,
    distance_m=15000.0,
    elevation_gain_m=None,
    avg_speed_kmh=15.0,
    max_speed_kmh=40.0,
    avg_heart_rate_bpm=None,
    avg_power_w=None,
    avg_cadence_rpm=None,
    processing_version=1,
)


def test_saved_activity_survives_reopening(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    saved = add_activity(connection, RIDE)
    connection.close()
    assert list_activities(open_database(tmp_path / "library.db")) == [saved]


def test_same_file_is_not_saved_twice(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    add_activity(connection, RIDE)
    with pytest.raises(DuplicateActivityError):
        add_activity(connection, replace(RIDE, file_path="2026/copy.gpx"))
    assert len(list_activities(connection)) == 1


def test_broken_migration_changes_nothing(tmp_path: Path) -> None:
    (tmp_path / "0001_broken.sql").write_text("CREATE TABLE a (x); NOT SQL;", encoding="utf-8")
    connection = sqlite3.connect(tmp_path / "library.db")
    with pytest.raises(sqlite3.Error):
        migrate(connection, tmp_path)
    assert connection.execute("PRAGMA user_version").fetchone()[0] == 0
    assert connection.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_newest_activity_comes_first(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    add_activity(connection, RIDE)
    newer = replace(
        RIDE, file_hash="def", file_path="b", start_time_utc=datetime(2026, 3, 1, tzinfo=UTC)
    )
    add_activity(connection, newer)
    assert [a.file_hash for a in list_activities(connection)] == ["def", "abc"]


def test_other_database_rules_are_not_reported_as_duplicates(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    with pytest.raises(sqlite3.IntegrityError):
        add_activity(connection, replace(RIDE, source_format="kml"))
