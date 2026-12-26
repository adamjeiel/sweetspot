# SPDX-License-Identifier: GPL-3.0-only
"""The full path from a GPX file to the library, in a temporary folder."""

import sqlite3
from pathlib import Path

import pytest

from sweetspot.core.activity import Modality
from sweetspot.core.errors import DuplicateActivityError, ImportFailedError, ImportRejectedError
from sweetspot.database.activities import list_activities
from sweetspot.database.connection import open_database
from sweetspot.services import import_activity as service


def gpx(tmp_path: Path, name: str, title: str = "Ride") -> Path:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    path = tmp_path / name
    path.write_text(f"<gpx><trk><name>{title}</name><trkseg>{points}</trkseg></trk></gpx>")
    return path


def test_import_copies_the_file_and_saves_it(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    source = gpx(tmp_path, "a.gpx")
    preview = service.prepare_gpx(connection, source)
    saved = service.save_activity(connection, tmp_path / "library", preview, Modality.ROAD)
    assert (tmp_path / "library" / saved.file_path).read_bytes() == source.read_bytes()
    assert list_activities(connection) == [saved]
    with pytest.raises(DuplicateActivityError):
        service.prepare_gpx(connection, source)


def test_similar_ride_is_reported_not_blocked(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    first = service.prepare_gpx(connection, gpx(tmp_path, "a.gpx"))
    service.save_activity(connection, tmp_path / "library", first, Modality.ROAD)
    second = service.prepare_gpx(connection, gpx(tmp_path, "b.gpx", title="Other"))
    assert len(second.possible_duplicates) == 1


def test_failed_save_leaves_no_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object) -> None:
        raise sqlite3.OperationalError("disk full")

    connection = open_database(tmp_path / "db")
    preview = service.prepare_gpx(connection, gpx(tmp_path, "a.gpx"))
    monkeypatch.setattr(service, "add_activity", fail)
    with pytest.raises(ImportFailedError):
        service.save_activity(connection, tmp_path / "library", preview, Modality.XC)
    assert not list((tmp_path / "library").rglob("*.gpx"))


def test_never_overwrites_a_different_file(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    preview = service.prepare_gpx(connection, gpx(tmp_path, "a.gpx"))
    saved = service.save_activity(connection, tmp_path / "library", preview, Modality.XC)
    connection.execute("DELETE FROM activity")
    (tmp_path / "library" / saved.file_path).write_bytes(b"something else")
    with pytest.raises(ImportFailedError):
        service.save_activity(connection, tmp_path / "library", preview, Modality.XC)
    assert (tmp_path / "library" / saved.file_path).read_bytes() == b"something else"


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    with pytest.raises(ImportRejectedError):
        service.prepare_gpx(connection, tmp_path / "nothing.gpx")
