# SPDX-License-Identifier: GPL-3.0-only
"""Bikes and their maintenance. The specs are the ones a power estimate will need."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from sweetspot.core.activity import Modality


class Handlebar(StrEnum):
    DROP = "drop"
    FLAT = "flat"
    AERO = "aero"


class TyreType(StrEnum):
    CLINCHER = "clincher"
    TUBELESS = "tubeless"
    TUBULAR = "tubular"


class Tread(StrEnum):
    SLICK = "slick"
    SEMI = "semi"
    KNOBBY = "knobby"


# 0 is always accepted and means "not informed".
BIKE_WEIGHT_KG_RANGE = (4, 40)
TYRE_WIDTH_MM_RANGE = (18, 130)
TYRE_PRESSURE_PSI_RANGE = (5, 160)


@dataclass(frozen=True)
class Bike:
    """One bike of the athlete."""

    id: int | None
    name: str
    kind: Modality = Modality.ROAD
    model: str = ""
    frame: str = ""
    handlebar: Handlebar = Handlebar.DROP
    size: str = ""
    weight_kg: float = 0.0
    tyre_model: str = ""
    tyre_type: TyreType = TyreType.CLINCHER
    tread: Tread = Tread.SLICK
    tyre_width_mm: int = 0
    tyre_pressure_psi: int = 0
    notes: str = ""
    is_default: bool = False  # new rides get this bike


@dataclass(frozen=True)
class Task:
    """Something to redo after some distance, some days, or both."""

    id: int | None
    bike_id: int
    title: str
    every_km: int
    every_days: int
    last_done: date


@dataclass(frozen=True)
class TaskState:
    """What is left before a task is due. None when it has no such interval."""

    task: Task
    km_left: float | None
    days_left: int | None

    @property
    def is_due(self) -> bool:
        return any(left is not None and left <= 0 for left in (self.km_left, self.days_left))


def task_state(task: Task, ridden_m: float, today: date) -> TaskState:
    km_left = task.every_km - ridden_m / 1000 if task.every_km else None
    days_left = task.every_days - (today - task.last_done).days if task.every_days else None
    return TaskState(task, km_left, days_left)
