# SPDX-License-Identifier: GPL-3.0-only
"""Backups bring back what was lost and bad backups change nothing."""

import sqlite3
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import BackupError
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.database.connection import open_database
from sweetspot.platform.archive import write_archive
from sweetspot.services import backup as service
from sweetspot.services.settings import Settings, load_settings, save_settings

NOW = datetime(2026, 1, 10, 8, 0)
RIDE = Activity(
    None, "abc", "2026/a.gpx", "gpx", datetime(2026, 1, 1, tzinfo=UTC), 0, Modality.XC, "Ride",
    "", 60.0, 60.0, 100.0, None, 6.0, 8.0, None, None, None, 1,
)  # fmt: skip


def library_with_one_ride(tmp_path: Path) -> tuple[sqlite3.Connection, Path]:
    connection = open_database(tmp_path / "library.db")
    add_activity(connection, RIDE)
    ride_file = tmp_path / "activities" / "2026" / "a.gpx"
    ride_file.parent.mkdir(parents=True)
    ride_file.write_text("original")
    save_settings(tmp_path, Settings(str(tmp_path / "activities"), "en", "Ana"))
    return connection, ride_file


def test_restore_brings_back_records_files_and_profile(tmp_path: Path) -> None:
    connection, ride_file = library_with_one_ride(tmp_path)
    before = list_activities(connection)
    made = service.create_backup(connection, tmp_path, tmp_path / "copy.zip")
    connection.execute("DELETE FROM activity")
    connection.commit()
    ride_file.unlink()
    save_settings(tmp_path, Settings(str(tmp_path / "activities"), "pt-BR", "Other"))
    safety = service.restore_backup(connection, tmp_path, made.path, NOW)
    assert list_activities(connection) == before
    assert ride_file.read_text() == "original"
    assert load_settings(tmp_path).athlete_name == "Ana"
    assert safety.exists()


def test_missing_file_is_reported(tmp_path: Path) -> None:
    connection, ride_file = library_with_one_ride(tmp_path)
    ride_file.unlink()
    made = service.create_backup(connection, tmp_path, tmp_path / "copy.zip")
    assert made.missing_files == ["2026/a.gpx"]


@pytest.mark.parametrize("damage", ["not_a_zip", "changed_entry", "unsafe_name", "bad_database"])
def test_bad_backup_changes_nothing(tmp_path: Path, damage: str) -> None:
    connection, ride_file = library_with_one_ride(tmp_path)
    before = list_activities(connection)
    bad = tmp_path / "bad.zip"
    if damage == "not_a_zip":
        bad.write_text("nothing")
    elif damage == "changed_entry":
        with zipfile.ZipFile(bad, "w") as archive:
            archive.writestr("library.db", "x")
            archive.writestr("manifest.json", '{"library.db": "wrong"}')
    else:
        name = "../escape" if damage == "unsafe_name" else "library.db"
        write_archive(bad, {name: ride_file})
    with pytest.raises(BackupError):
        service.restore_backup(connection, tmp_path, bad, NOW)
    assert list_activities(connection) == before
    assert ride_file.read_text() == "original"
    assert not (tmp_path / "backups").exists()


def test_newer_database_is_refused(tmp_path: Path) -> None:
    connection, _ = library_with_one_ride(tmp_path)
    connection.execute("PRAGMA user_version = 99")
    made = service.create_backup(connection, tmp_path, tmp_path / "copy.zip")
    with pytest.raises(BackupError):
        service.restore_backup(connection, tmp_path, made.path, NOW)


def test_failed_backup_leaves_no_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    connection, _ = library_with_one_ride(tmp_path)

    def fail(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(zipfile.ZipFile, "writestr", fail)
    with pytest.raises(BackupError):
        service.create_backup(connection, tmp_path, tmp_path / "out" / "copy.zip")
    assert list((tmp_path / "out").iterdir()) == []


def test_automatic_backup_is_daily_and_keeps_seven(tmp_path: Path) -> None:
    connection, _ = library_with_one_ride(tmp_path)
    manual = service.create_backup(connection, tmp_path, tmp_path / "backups" / "manual.zip")
    for day in range(9):
        assert service.automatic_backup(connection, tmp_path, NOW + timedelta(days=day))
    assert service.automatic_backup(connection, tmp_path, NOW + timedelta(days=8)) is None
    names = sorted(p.name for p in (tmp_path / "backups").glob("auto-*.zip"))
    assert len(names) == 7 and names[0] == "auto-2026-01-12.zip"
    assert manual.path.exists()


def test_empty_library_is_not_backed_up_automatically(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    assert service.automatic_backup(connection, tmp_path, NOW) is None
