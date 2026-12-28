# SPDX-License-Identifier: GPL-3.0-only
"""Save and read bikes and maintenance tasks with plain SQL."""

import sqlite3
from dataclasses import asdict, replace
from datetime import date

from sweetspot.core.activity import Modality
from sweetspot.core.equipment import Bike, Handlebar, Task, Tread, TyreType


def _bike(row: sqlite3.Row) -> Bike:
    values = dict(row)
    values["kind"] = Modality(values["kind"])
    values["handlebar"] = Handlebar(values["handlebar"])
    values["tyre_type"] = TyreType(values["tyre_type"])
    values["tread"] = Tread(values["tread"])
    values["is_default"] = bool(values["is_default"])
    return Bike(**values)


def list_bikes(connection: sqlite3.Connection) -> list[Bike]:
    rows = connection.execute("SELECT * FROM bike ORDER BY name COLLATE NOCASE, id")
    return [_bike(row) for row in rows]


def default_bike_id(connection: sqlite3.Connection) -> int | None:
    row = connection.execute("SELECT id FROM bike WHERE is_default = 1").fetchone()
    return None if row is None else row[0]


def save_bike(connection: sqlite3.Connection, bike: Bike) -> Bike:
    """Insert or update. Only one bike stays the default one."""
    values = asdict(bike)
    del values["id"]
    with connection:
        if bike.is_default:
            connection.execute("UPDATE bike SET is_default = 0")
        # Column names come from the dataclass, never from the user.
        if bike.id is None:
            marks = ", ".join(f":{name}" for name in values)
            cursor = connection.execute(
                f"INSERT INTO bike ({', '.join(values)}) VALUES ({marks})", values
            )
            return replace(bike, id=cursor.lastrowid)
        changes = ", ".join(f"{name} = :{name}" for name in values)
        connection.execute(f"UPDATE bike SET {changes} WHERE id = :id", values | {"id": bike.id})
    return bike


def delete_bike(connection: sqlite3.Connection, bike_id: int) -> None:
    """Remove the bike and its tasks. Its rides stay, without a bike."""
    with connection:
        connection.execute("UPDATE activity SET bike_id = NULL WHERE bike_id = ?", (bike_id,))
        connection.execute("DELETE FROM maintenance WHERE bike_id = ?", (bike_id,))
        connection.execute("DELETE FROM bike WHERE id = ?", (bike_id,))


def set_activity_bike(
    connection: sqlite3.Connection, activity_id: int, bike_id: int | None
) -> None:
    with connection:
        connection.execute("UPDATE activity SET bike_id = ? WHERE id = ?", (bike_id, activity_id))


def assign_rides_without_bike(connection: sqlite3.Connection, bike_id: int) -> int:
    with connection:
        cursor = connection.execute(
            "UPDATE activity SET bike_id = ? WHERE bike_id IS NULL", (bike_id,)
        )
    return cursor.rowcount


def list_tasks(connection: sqlite3.Connection, bike_id: int) -> list[Task]:
    rows = connection.execute("SELECT * FROM maintenance WHERE bike_id = ? ORDER BY id", (bike_id,))
    return [
        Task(**{**dict(row), "last_done": date.fromisoformat(row["last_done"])}) for row in rows
    ]


def add_task(connection: sqlite3.Connection, task: Task) -> None:
    with connection:
        connection.execute(
            "INSERT INTO maintenance (bike_id, title, every_km, every_days, last_done) "
            "VALUES (?, ?, ?, ?, ?)",
            (task.bike_id, task.title, task.every_km, task.every_days, task.last_done.isoformat()),
        )


def set_task_done(connection: sqlite3.Connection, task_id: int, day: date) -> None:
    with connection:
        connection.execute(
            "UPDATE maintenance SET last_done = ? WHERE id = ?", (day.isoformat(), task_id)
        )


def delete_task(connection: sqlite3.Connection, task_id: int) -> None:
    with connection:
        connection.execute("DELETE FROM maintenance WHERE id = ?", (task_id,))
