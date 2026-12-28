# SPDX-License-Identifier: GPL-3.0-only
"""The power of one ride: measured when the file has it, estimated otherwise."""

import sqlite3
from dataclasses import dataclass, replace

from sweetspot.core.activity import Activity
from sweetspot.core.equipment import Bike
from sweetspot.core.power import average_watts, estimate_segment, power_seconds, rider_for
from sweetspot.core.sample import Sample
from sweetspot.database.bikes import list_bikes
from sweetspot.services.settings import Settings


@dataclass(frozen=True)
class RidePower:
    """Series with power filled in, and where it came from."""

    segments: list[list[Sample]]
    estimated: bool = False
    average_w: float | None = None
    seconds: dict[int, float] | None = None  # moving time at each watt value
    mass_kg: float = 0.0  # used by the estimate
    bike_name: str = ""  # empty when usual values were used
    missing: str = ""  # "weight" or "altitude" when there is nothing to show


def bike_of(connection: sqlite3.Connection, activity: Activity) -> Bike | None:
    return next((b for b in list_bikes(connection) if b.id == activity.bike_id), None)


def ride_power(
    segments: list[list[Sample]], activity: Activity, bike: Bike | None, settings: Settings
) -> RidePower:
    """Never changes the series given, which may be cached."""
    if any(s.power_w is not None for segment in segments for s in segment):
        seconds = power_seconds(segments)
        return RidePower(segments, average_w=average_watts(seconds), seconds=seconds)
    if not settings.estimate_power:
        return RidePower(segments)
    if not settings.weight_kg:
        return RidePower(segments, missing="weight")
    rider = rider_for(settings.weight_kg, settings.height_cm, bike, activity.modality)
    filled = [
        [
            replace(sample, power_w=value)
            for sample, value in zip(segment, estimate_segment(segment, rider), strict=True)
        ]
        for segment in segments
    ]
    seconds = power_seconds(filled)
    if not seconds:
        return RidePower(segments, missing="altitude")
    return RidePower(
        filled,
        estimated=True,
        average_w=average_watts(seconds),
        seconds=seconds,
        mass_kg=rider.mass_kg,
        bike_name=bike.name if bike else "",
    )
