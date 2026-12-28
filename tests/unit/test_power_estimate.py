# SPDX-License-Identifier: GPL-3.0-only
"""The estimate follows physics: climbing and speed cost power, coasting costs none."""

from dataclasses import replace

from sweetspot.core.activity import Modality
from sweetspot.core.equipment import Bike
from sweetspot.core.power import (
    average_watts,
    estimate_segment,
    power_seconds,
    rider_for,
)
from sweetspot.core.sample import Sample

RIDER = rider_for(75.0, 178, Bike(None, "b", weight_kg=9), Modality.ROAD)


def steady(kmh: float, grade: float) -> list[Sample]:
    meters = kmh / 3.6
    return [
        Sample(float(t), distance_m=meters * t, altitude_m=500 + meters * t * grade)
        for t in range(120)
    ]


def average(samples: list[Sample]) -> float:
    powers = estimate_segment(samples, RIDER)
    filled = [replace(s, power_w=w) for s, w in zip(samples, powers, strict=True)]
    found = average_watts(power_seconds([filled]))
    assert found is not None
    return found


def test_usual_values_are_plausible() -> None:
    assert RIDER.mass_kg == 84
    assert 150 < average(steady(30, 0)) < 190
    assert 190 < average(steady(12, 0.06)) < 230
    assert average(steady(35, -0.08)) == 0


def test_knobby_tyres_off_road_cost_more() -> None:
    trail = rider_for(75.0, 178, None, Modality.XC)
    assert trail.crr > 3 * RIDER.crr


def test_no_altitude_gives_no_value() -> None:
    samples = [Sample(float(t), distance_m=5.0 * t) for t in range(10)]
    assert estimate_segment(samples, RIDER) == [None] * 10
