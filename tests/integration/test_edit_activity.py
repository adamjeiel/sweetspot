# SPDX-License-Identifier: GPL-3.0-only
"""Editing keeps the measured data and rejects bad input."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import ActivityNotFoundError, InvalidActivityError
from sweetspot.database.activities import add_activity, get_activity
from sweetspot.database.connection import open_database
from sweetspot.services.edit_activity import edit_activity

RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 1, 1, tzinfo=UTC), 0, Modality.XC, "Old", "",
    60.0, 60.0, 100.0, None, 6.0, 8.0, None, None, None, 1,
)  # fmt: skip


def test_changes_only_the_edited_fields(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    saved = add_activity(connection, RIDE)
    assert saved.id is not None
    result = edit_activity(connection, saved.id, "  New  ", "Mud", Modality.GRAVEL)
    assert result == replace(saved, title="New", notes="Mud", modality=Modality.GRAVEL)


def test_empty_title_changes_nothing(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    saved = add_activity(connection, RIDE)
    assert saved.id is not None
    with pytest.raises(InvalidActivityError):
        edit_activity(connection, saved.id, "   ", "Mud", Modality.ROAD)
    assert get_activity(connection, saved.id) == saved


def test_unknown_activity(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    with pytest.raises(ActivityNotFoundError):
        edit_activity(connection, 99, "Title", "", Modality.ROAD)
