# SPDX-License-Identifier: GPL-3.0-only
"""Save and read the athlete's workouts with plain SQL."""

import json
import sqlite3
from dataclasses import astuple, replace

from sweetspot.core.workout import Block, Workout


def list_workouts(connection: sqlite3.Connection) -> list[Workout]:
    rows = connection.execute("SELECT * FROM workout ORDER BY name COLLATE NOCASE, id")
    return [
        Workout(
            row["id"],
            row["name"],
            tuple(Block(*values) for values in json.loads(row["blocks"])),
            row["notes"],
        )
        for row in rows
    ]


def save_workout(connection: sqlite3.Connection, workout: Workout) -> Workout:
    blocks = json.dumps([astuple(block) for block in workout.blocks])
    values = (workout.name, workout.notes, blocks)
    with connection:
        if workout.id is None:
            cursor = connection.execute(
                "INSERT INTO workout (name, notes, blocks) VALUES (?, ?, ?)", values
            )
            return replace(workout, id=cursor.lastrowid)
        connection.execute(
            "UPDATE workout SET name = ?, notes = ?, blocks = ? WHERE id = ?",
            (*values, workout.id),
        )
    return workout


def delete_workout(connection: sqlite3.Connection, workout_id: int) -> None:
    with connection:
        connection.execute("DELETE FROM workout WHERE id = ?", (workout_id,))
