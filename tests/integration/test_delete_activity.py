# SPDX-License-Identifier: GPL-3.0-only
"""Deleting trashes the file, and keeps everything if that is not possible."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import ActivityNotFoundError, DeleteFailedError
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.database.connection import open_database
from sweetspot.services.delete_activity import delete_activity

RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 1, 1, tzinfo=UTC), 0, Modality.XC, "Ride", "",
    60.0, 60.0, 100.0, None, 6.0, 8.0, None, None, None, 1,
)  # fmt: skip


@pytest.mark.parametrize("file_exists", [True, False])
def test_removes_the_activity(tmp_path: Path, file_exists: bool) -> None:
    connection = open_database(tmp_path / "db")
    saved = add_activity(connection, RIDE)
    if file_exists:
        (tmp_path / "a.gpx").write_text("data")
    trashed: list[Path] = []

    def fake_trash(path: Path) -> bool:
        trashed.append(path)
        return True

    assert saved.id is not None
    delete_activity(connection, tmp_path, saved.id, fake_trash)
    assert list_activities(connection) == []
    assert trashed == ([tmp_path / "a.gpx"] if file_exists else [])


def test_keeps_everything_when_trash_fails(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    saved = add_activity(connection, RIDE)
    (tmp_path / "a.gpx").write_text("data")
    assert saved.id is not None
    with pytest.raises(DeleteFailedError):
        delete_activity(connection, tmp_path, saved.id, lambda _: False)
    assert list_activities(connection) == [saved]
    assert (tmp_path / "a.gpx").exists()


def test_unknown_activity(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    with pytest.raises(ActivityNotFoundError):
        delete_activity(connection, tmp_path, 99, lambda _: True)
