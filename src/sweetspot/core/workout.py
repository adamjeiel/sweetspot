# SPDX-License-Identifier: GPL-3.0-only
"""Structured workouts with targets as a share of the FTP, and how they are exported."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from sweetspot.core.performance import training_load

REPEAT_RANGE = (1, 50)
SECONDS_RANGE = (10, 6 * 3600)
PERCENT_RANGE = (30, 300)


@dataclass(frozen=True)
class Block:
    """One effort, optionally repeated with a rest after each repetition."""

    repeat: int = 1
    work_s: int = 600
    work_pct: int = 60
    rest_s: int = 0  # 0 means no rest
    rest_pct: int = 50


@dataclass(frozen=True)
class Workout:
    id: int | None
    name: str
    blocks: tuple[Block, ...]
    notes: str = ""


class WorkoutExporter(Protocol):
    """What a bike computer or a training service needs from us: a file in its format."""

    extension: str

    def encode(self, workout: Workout) -> bytes: ...


def intervals(workout: Workout) -> Iterator[tuple[int, int]]:
    """Every (seconds, percent) in the order it is ridden."""
    for block in workout.blocks:
        for _ in range(block.repeat):
            yield block.work_s, block.work_pct
            if block.rest_s:
                yield block.rest_s, block.rest_pct


def duration_s(workout: Workout) -> int:
    return sum(seconds for seconds, _ in intervals(workout))


def planned_load(workout: Workout) -> float:
    """Expected TSS if every target is held. The FTP cancels out."""
    return sum(training_load(seconds, percent, 100) for seconds, percent in intervals(workout))


def _b(minutes: float, percent: int, repeat: int = 1, rest_min: float = 0) -> Block:
    return Block(repeat, round(minutes * 60), percent, round(rest_min * 60), 55)


# Ready-made workouts; the name is a translation key.
TEMPLATES: dict[str, tuple[Block, ...]] = {
    "recovery": (_b(45, 50),),
    "endurance": (_b(10, 55), _b(70, 68), _b(10, 50)),
    "sweet_spot": (_b(15, 60), _b(20, 90, repeat=2, rest_min=5), _b(10, 50)),
    "threshold": (_b(15, 60), _b(12, 100, repeat=3, rest_min=5), _b(10, 50)),
    "vo2max": (_b(15, 60), _b(3, 115, repeat=5, rest_min=3), _b(10, 50)),
    "short": (_b(15, 60), _b(0.5, 130, repeat=12, rest_min=0.5), _b(10, 50)),
}
