# SPDX-License-Identifier: GPL-3.0-only
"""Rides count for their bike, tasks come due, and deleting a bike keeps the rides."""

from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.equipment import Bike, Task
from sweetspot.core.errors import InvalidEquipmentError
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.database.connection import open_database
from sweetspot.services import equipment

RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 12, 23, 12, tzinfo=UTC), 0, Modality.XC, "Ride",
    "", 5400.0, 6000.0, 30_500.0, 800.0, 20.0, 40.0, None, None, None, 1,
)  # fmt: skip


def test_task_comes_due_and_delete_keeps_rides(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    add_activity(connection, RIDE)
    bike = equipment.save_bike(connection, Bike(None, "XC", weight_kg=11.5, is_default=True))
    assert bike.id is not None
    assert equipment.assign_rides_without_bike(connection, bike.id) == 1
    equipment.add_task(connection, Task(None, bike.id, "Chain", 30, 0, date(2026, 12, 1)))
    equipment.add_task(connection, Task(None, bike.id, "Fork", 0, 90, date(2026, 12, 1)))
    chain, fork = equipment.task_states(connection, bike.id, date(2026, 12, 28))
    assert chain.is_due and chain.km_left == -0.5
    assert not fork.is_due and fork.days_left == 63
    equipment.delete_bike(connection, bike.id)
    assert equipment.list_bikes(connection) == []
    assert list_activities(connection)[0].bike_id is None
    connection.close()


def test_only_one_default_and_bad_values(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "library.db")
    equipment.save_bike(connection, Bike(None, "A", is_default=True))
    equipment.save_bike(connection, Bike(None, "B", is_default=True))
    assert [b.is_default for b in equipment.list_bikes(connection)] == [False, True]
    with pytest.raises(InvalidEquipmentError):
        equipment.save_bike(connection, Bike(None, "C", weight_kg=200))
    with pytest.raises(InvalidEquipmentError):
        equipment.add_task(connection, Task(None, 1, "x", 0, 0, date(2026, 1, 1)))
    connection.close()
