# SPDX-License-Identifier: GPL-3.0-only
"""Performance of the rides of the last weeks, read from their files."""

import logging
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from sweetspot.core.activity import Activity
from sweetspot.core.equipment import Bike
from sweetspot.core.errors import SweetspotError
from sweetspot.core.performance import (
    BEST_DURATIONS_S,
    best_effort,
    normalized_power,
    one_second_series,
    training_load,
)
from sweetspot.core.sample import Sample
from sweetspot.core.totals import local_date
from sweetspot.database.activities import list_activities
from sweetspot.database.bikes import list_bikes
from sweetspot.services.activity_details import read_series
from sweetspot.services.power import ride_power
from sweetspot.services.settings import Settings

logger = logging.getLogger(__name__)

WEEKS = 6


@dataclass(frozen=True)
class Effort:
    """What one ride's power says, before the FTP is applied."""

    seconds: int
    normalized_w: float | None
    bests: tuple[float | None, ...]  # in the order of BEST_DURATIONS_S
    estimated: bool


@dataclass(frozen=True)
class RideLoad:
    activity: Activity
    effort: Effort
    intensity: float | None  # None without FTP
    load: float | None


@dataclass(frozen=True)
class Report:
    rides: list[RideLoad]  # newest first, only those with power
    weeks: list[tuple[date, float]]  # Sunday and total load, oldest first
    without_power: int = 0

    def best(self, index: int) -> RideLoad | None:
        found = [r for r in self.rides if r.effort.bests[index] is not None]
        return max(found, key=lambda r: r.effort.bests[index] or 0.0, default=None)


# Reading files is the slow part; the key holds everything that changes the result.
_known: dict[tuple[object, ...], Effort | None] = {}


def _effort(library: Path, activity: Activity, bike: Bike | None, settings: Settings) -> (
    Effort | None
):  # fmt: skip
    key = (
        library, activity.file_hash, activity.modality, bike,
        settings.weight_kg, settings.height_cm, settings.estimate_power,
    )  # fmt: skip
    if key in _known:
        return _known[key]
    try:
        segments = read_series(library, activity)
    except SweetspotError:
        logger.warning("Performance skipped a ride whose file cannot be read")
        return None  # not remembered: the file may come back
    power = ride_power(segments, activity, bike, settings)
    runs = one_second_series(power.segments)
    effort = None
    if runs:
        effort = Effort(
            sum(map(len, runs)),
            normalized_power(runs),
            tuple(best_effort(runs, seconds) for seconds in BEST_DURATIONS_S),
            power.estimated,
        )
    _known[key] = effort
    return effort


def ride_numbers(
    segments: Sequence[Sequence[Sample]], ftp_w: int
) -> tuple[float, float | None, float | None] | None:
    """Normalized power, intensity and load of one ride, as the analysis screen counts them.

    None without enough power. Intensity and load also need the FTP.
    """
    runs = one_second_series(segments)
    normalized = normalized_power(runs)
    if normalized is None:
        return None
    if not ftp_w:
        return normalized, None, None
    load = training_load(sum(map(len, runs)), normalized, ftp_w)
    return normalized, normalized / ftp_w, load


def performance_report(
    connection: sqlite3.Connection, library: Path, settings: Settings, today: date
) -> Report:
    """The current week and the five before it, Sunday to Saturday."""
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    starts = [sunday - timedelta(weeks=w) for w in range(WEEKS - 1, -1, -1)]
    loads = dict.fromkeys(starts, 0.0)
    bikes = {bike.id: bike for bike in list_bikes(connection)}
    rides: list[RideLoad] = []
    without = 0
    for activity in list_activities(connection):
        day = local_date(activity)
        if not starts[0] <= day <= today:
            continue
        effort = _effort(library, activity, bikes.get(activity.bike_id), settings)
        if effort is None:
            without += 1
            continue
        intensity = load = None
        if settings.ftp_w and effort.normalized_w is not None:
            intensity = effort.normalized_w / settings.ftp_w
            load = training_load(effort.seconds, effort.normalized_w, settings.ftp_w)
            loads[day - timedelta(days=(day.weekday() + 1) % 7)] += load
        rides.append(RideLoad(activity, effort, intensity, load))
    return Report(rides, list(loads.items()), without)
