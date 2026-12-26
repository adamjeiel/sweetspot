# SPDX-License-Identifier: GPL-3.0-only
"""A damaged library can be restored and unknown files are only moved."""

from datetime import datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Modality
from sweetspot.core.errors import BackupError, DatabaseDamagedError, DatabaseNewerError
from sweetspot.database.activities import list_activities
from sweetspot.services import recovery
from sweetspot.services.backup import create_backup
from sweetspot.services.import_activity import prepare_gpx, save_activity

NOW = datetime(2026, 1, 10, 8, 0)


def library_with_backup(tmp_path: Path) -> tuple[Path, Path]:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    source = tmp_path / "ride.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>")
    data = tmp_path / "data"
    connection = recovery.open_library(data)
    save_activity(connection, data / "activities", prepare_gpx(connection, source), Modality.XC)
    backup = create_backup(connection, data, tmp_path / "copy.zip").path
    connection.close()
    return data, backup


def test_damaged_database_is_kept_and_library_restored(tmp_path: Path) -> None:
    data, backup = library_with_backup(tmp_path)
    (data / "library.db").write_bytes(b"garbage" * 100)
    (data / "settings.json").write_text("{")
    with pytest.raises(DatabaseDamagedError):
        recovery.open_library(data)
    connection = recovery.restore_damaged_library(data, backup, NOW)
    assert len(list_activities(connection)) == 1
    kept = data / "library-damaged-2026-01-10_080000.db"
    assert kept.read_bytes().startswith(b"garbage")


def test_bad_backup_leaves_damaged_database_in_place(tmp_path: Path) -> None:
    data, _ = library_with_backup(tmp_path)
    (data / "library.db").write_bytes(b"garbage" * 100)
    (tmp_path / "bad.zip").write_text("nothing")
    with pytest.raises(BackupError):
        recovery.restore_damaged_library(data, tmp_path / "bad.zip", NOW)
    assert (data / "library.db").read_bytes().startswith(b"garbage")


def test_newer_database_is_not_called_damaged(tmp_path: Path) -> None:
    connection = recovery.open_library(tmp_path)
    connection.execute("PRAGMA user_version = 99")
    connection.close()
    with pytest.raises(DatabaseNewerError):
        recovery.open_library(tmp_path)


def test_only_unknown_files_of_the_app_are_moved(tmp_path: Path) -> None:
    data, _ = library_with_backup(tmp_path)
    library = data / "activities"
    orphan = library / "2026" / "2026-05-05_101010_0123abcd.gpx"
    orphan.write_text("orphan")
    (library / "2026" / "my-own-route.gpx").write_text("mine")
    connection = recovery.open_library(data)
    assert recovery.find_orphans(connection, library) == [orphan]
    moved = recovery.set_aside_orphans(library, [orphan])
    assert moved[0].parent == library / "recovered"
    assert moved[0].read_text() == "orphan"
    assert not orphan.exists()
    assert recovery.find_orphans(connection, library) == []
    assert (library / "2026" / "my-own-route.gpx").exists()
