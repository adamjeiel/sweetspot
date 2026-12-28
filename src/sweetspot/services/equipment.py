# SPDX-License-Identifier: GPL-3.0-only
"""Use cases for bikes: check the values, add up distances, say what is due."""

import sqlite3
from dataclasses import replace
from datetime import date

from sweetspot.core.equipment import (
    BIKE_WEIGHT_KG_RANGE,
    TYRE_PRESSURE_PSI_RANGE,
    TYRE_WIDTH_MM_RANGE,
    Bike,
    Task,
    TaskState,
    task_state,
)
from sweetspot.core.errors import InvalidEquipmentError
from sweetspot.core.totals import local_date
from sweetspot.database import bikes
from sweetspot.database.activities import list_activities

list_bikes = bikes.list_bikes
delete_bike = bikes.delete_bike
delete_task = bikes.delete_task
set_task_done = bikes.set_task_done
set_activity_bike = bikes.set_activity_bike
assign_rides_without_bike = bikes.assign_rides_without_bike


def save_bike(connection: sqlite3.Connection, bike: Bike) -> Bike:
    if not bike.name.strip():
        raise InvalidEquipmentError("bikes.error_name")
    for value, (low, high) in (
        (bike.weight_kg, BIKE_WEIGHT_KG_RANGE),
        (bike.tyre_width_mm, TYRE_WIDTH_MM_RANGE),
        (bike.tyre_pressure_psi, TYRE_PRESSURE_PSI_RANGE),
    ):
        if not (value == 0 or low <= value <= high):
            raise InvalidEquipmentError("bikes.error_value")
    return bikes.save_bike(connection, replace(bike, name=bike.name.strip()))


def add_task(connection: sqlite3.Connection, task: Task) -> None:
    if not task.title.strip():
        raise InvalidEquipmentError("bikes.error_task_title")
    if task.every_km <= 0 and task.every_days <= 0:
        raise InvalidEquipmentError("bikes.error_task_interval")
    bikes.add_task(connection, replace(task, title=task.title.strip()))


def bike_distance_m(connection: sqlite3.Connection, bike_id: int) -> float:
    return sum(a.distance_m or 0.0 for a in list_activities(connection) if a.bike_id == bike_id)


def task_states(connection: sqlite3.Connection, bike_id: int, today: date) -> list[TaskState]:
    """Due tasks first. Distance counts rides after the day the task was done."""
    rides = [a for a in list_activities(connection) if a.bike_id == bike_id]
    states = [
        task_state(
            task,
            sum(a.distance_m or 0.0 for a in rides if local_date(a) > task.last_done),
            today,
        )
        for task in bikes.list_tasks(connection, bike_id)
    ]
    return sorted(states, key=lambda state: not state.is_due)
