# SPDX-License-Identifier: GPL-3.0-only
"""Use cases for workouts: check, keep and export to a file."""

import sqlite3
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

from sweetspot.core.errors import InvalidWorkoutError
from sweetspot.core.workout import (
    PERCENT_RANGE,
    REPEAT_RANGE,
    SECONDS_RANGE,
    Block,
    Workout,
    WorkoutExporter,
)
from sweetspot.database import workouts
from sweetspot.platform.files import atomic_write

list_workouts = workouts.list_workouts
delete_workout = workouts.delete_workout


def _inside(value: int, limits: tuple[int, int]) -> bool:
    return limits[0] <= value <= limits[1]


def _valid(block: Block) -> bool:
    rest_ok = block.rest_s == 0 or (
        _inside(block.rest_s, SECONDS_RANGE) and _inside(block.rest_pct, PERCENT_RANGE)
    )
    return (
        rest_ok
        and _inside(block.repeat, REPEAT_RANGE)
        and _inside(block.work_s, SECONDS_RANGE)
        and _inside(block.work_pct, PERCENT_RANGE)
    )


def save_workout(connection: sqlite3.Connection, workout: Workout) -> Workout:
    if not workout.name.strip():
        raise InvalidWorkoutError("workouts.error_name")
    if not workout.blocks or not all(map(_valid, workout.blocks)):
        raise InvalidWorkoutError("workouts.error_blocks")
    return workouts.save_workout(connection, replace(workout, name=workout.name.strip()))


class ZwoExporter:
    """The XML workout file of Zwift, also read by several training tools."""

    extension = ".zwo"

    def encode(self, workout: Workout) -> bytes:
        root = ElementTree.Element("workout_file")
        for tag, text in (
            ("name", workout.name),
            ("description", workout.notes),
            ("sportType", "bike"),
        ):
            ElementTree.SubElement(root, tag).text = text
        steps = ElementTree.SubElement(root, "workout")
        for block in workout.blocks:
            work = f"{block.work_pct / 100:.2f}"
            if block.rest_s:
                ElementTree.SubElement(
                    steps,
                    "IntervalsT",
                    Repeat=str(block.repeat),
                    OnDuration=str(block.work_s),
                    OffDuration=str(block.rest_s),
                    OnPower=work,
                    OffPower=f"{block.rest_pct / 100:.2f}",
                )
                continue
            for _ in range(block.repeat):
                ElementTree.SubElement(steps, "SteadyState", Duration=str(block.work_s), Power=work)
        ElementTree.indent(root)
        data: bytes = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)
        return data


def export_workout(workout: Workout, destination: Path, exporter: WorkoutExporter) -> Path:
    """Write the file, adding the extension if it is missing."""
    if destination.suffix.lower() != exporter.extension:
        destination = destination.with_name(destination.name + exporter.extension)
    atomic_write(destination, exporter.encode(workout))
    return destination
