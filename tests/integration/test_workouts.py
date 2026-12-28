# SPDX-License-Identifier: GPL-3.0-only
"""Workouts are kept, checked and written as a readable .zwo file."""

from pathlib import Path
from xml.etree import ElementTree

import pytest

from sweetspot.core.errors import InvalidWorkoutError
from sweetspot.core.workout import TEMPLATES, Block, Workout, duration_s, planned_load
from sweetspot.database.connection import open_database
from sweetspot.services import workouts


def test_one_hour_at_ftp_is_a_load_of_100() -> None:
    hour = Workout(None, "x", (Block(1, 3600, 100),))
    assert (duration_s(hour), planned_load(hour)) == (3600, 100)


def test_save_reload_and_export(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    saved = workouts.save_workout(connection, Workout(None, " SS <2x20> ", TEMPLATES["sweet_spot"]))
    assert workouts.list_workouts(connection) == [saved]
    path = workouts.export_workout(saved, tmp_path / "out", workouts.ZwoExporter())
    root = ElementTree.fromstring(path.read_bytes())
    assert path.name == "out.zwo" and root.findtext("name") == "SS <2x20>"
    interval = root.find("workout/IntervalsT")
    assert interval is not None and interval.get("Repeat") == "2"
    assert interval.get("OnPower") == "0.90"
    with pytest.raises(InvalidWorkoutError):
        workouts.save_workout(connection, Workout(None, "x", (Block(1, 5, 90),)))
    workouts.delete_workout(connection, saved.id or 0)
    assert workouts.list_workouts(connection) == []
    connection.close()
