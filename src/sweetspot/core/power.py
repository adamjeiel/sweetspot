# SPDX-License-Identifier: GPL-3.0-only
"""Power estimated from how the bike moved: rolling, climbing, air and acceleration.

Wind, drafting and road surface are unknown, so this is an estimate, not a measurement.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from math import atan, cos, exp, sin

from sweetspot.core.activity import Modality
from sweetspot.core.equipment import Bike, Handlebar, Tread, TyreType
from sweetspot.core.sample import Sample

GRAVITY = 9.8067
SEA_LEVEL_AIR = 1.225  # kg/m3
AIR_SCALE_HEIGHT_M = 8434.0
DRIVETRAIN = 0.97  # share of the pedal power that reaches the wheel
SPEED_WINDOW_S = 4.0  # to each side; smooths GPS noise
GRADE_WINDOW_M = 30.0  # to each side; altitude is noisier than position
MIN_GRADE_RUN_M = 20.0
MAX_GRADE = 0.25
MAX_ACCELERATION = 1.5  # m/s2
MAX_GAP_S = 30.0
MOVING_MS = 2 / 3.6
MAX_WATTS = 1500

# Used when the ride has no bike or the bike has no weight.
DEFAULT_BIKE_KG = {Modality.ROAD: 9.0, Modality.GRAVEL: 10.5, Modality.XC: 12.0}
# Frontal area times drag, for a 75 kg and 178 cm rider.
CDA = {Handlebar.DROP: 0.35, Handlebar.FLAT: 0.42, Handlebar.AERO: 0.28}
REFERENCE_BODY_AREA = 1.92
# Rolling resistance on smooth pavement, then how much each kind of ground adds.
TREAD_CRR = {Tread.SLICK: 0.005, Tread.SEMI: 0.007, Tread.KNOBBY: 0.010}
TYRE_FACTOR = {TyreType.CLINCHER: 1.0, TyreType.TUBELESS: 0.92, TyreType.TUBULAR: 0.97}
GROUND_FACTOR = {Modality.ROAD: 1.0, Modality.GRAVEL: 1.6, Modality.XC: 2.0}


@dataclass(frozen=True)
class Rider:
    """What the physics needs about rider and bike together."""

    mass_kg: float
    cda: float
    crr: float


def rider_for(weight_kg: float, height_cm: int, bike: Bike | None, ground: Modality) -> Rider:
    """Combine profile, bike and kind of ride. Missing specs take usual values."""
    bike = bike or _usual_bike(ground)
    cda = CDA[bike.handlebar]
    if height_cm:
        # Du Bois body surface area: a bigger body pushes more air.
        area = 0.007184 * weight_kg**0.425 * height_cm**0.725
        cda *= area / REFERENCE_BODY_AREA
    crr = TREAD_CRR[bike.tread] * TYRE_FACTOR[bike.tyre_type] * GROUND_FACTOR[ground]
    if ground == Modality.ROAD and bike.tyre_width_mm and bike.tyre_pressure_psi:
        # On pavement a softer tyre rolls worse. Off road it can help, so it is left alone.
        usual = 2100 / bike.tyre_width_mm
        crr *= min(max((usual / bike.tyre_pressure_psi) ** 0.3, 0.85), 1.25)
    mass = weight_kg + (bike.weight_kg or DEFAULT_BIKE_KG[ground])
    return Rider(mass, cda, crr)


def _usual_bike(ground: Modality) -> Bike:
    if ground == Modality.ROAD:
        return Bike(None, "")
    tread = Tread.SEMI if ground == Modality.GRAVEL else Tread.KNOBBY
    handlebar = Handlebar.DROP if ground == Modality.GRAVEL else Handlebar.FLAT
    return Bike(None, "", kind=ground, tread=tread, handlebar=handlebar)


def watts(rider: Rider, speed: float, grade: float, acceleration: float, altitude: float) -> int:
    """Pedal power for one moment. Speed in m/s. Coasting and braking give 0."""
    slope = atan(grade)
    air = SEA_LEVEL_AIR * exp(-altitude / AIR_SCALE_HEIGHT_M)
    force = (
        rider.mass_kg * GRAVITY * (rider.crr * cos(slope) + sin(slope))
        + 0.5 * air * rider.cda * speed**2
        + rider.mass_kg * acceleration
    )
    return round(min(max(force * speed / DRIVETRAIN, 0.0), MAX_WATTS))


def estimate_segment(samples: Sequence[Sample], rider: Rider) -> list[int | None]:
    """Watts at each point; None where speed or altitude is unknown."""
    result: list[int | None] = [None] * len(samples)
    # Points that have everything, keeping where each one came from.
    known = [
        (index, s.offset_s, s.distance_m, s.altitude_m)
        for index, s in enumerate(samples)
        if s.distance_m is not None and s.altitude_m is not None
    ]
    times = [point[1] for point in known]
    meters = [point[2] for point in known]
    around_time = _windows(times, SPEED_WINDOW_S)
    speeds = [
        (meters[high] - meters[low]) / (times[high] - times[low]) if times[high] > times[low] else 0
        for low, high in around_time
    ]
    around_distance = _windows(meters, GRADE_WINDOW_M)
    for i, (index, _, _, altitude) in enumerate(known):
        low, high = around_time[i]
        span = times[high] - times[low]
        if speeds[i] < MOVING_MS or span > MAX_GAP_S:
            result[index] = 0
            continue
        acceleration = (speeds[high] - speeds[low]) / span
        start, end = around_distance[i]
        run = meters[end] - meters[start]
        rise = known[end][3] - known[start][3]
        grade = rise / run if run >= MIN_GRADE_RUN_M else 0.0
        result[index] = watts(
            rider,
            speeds[i],
            min(max(grade, -MAX_GRADE), MAX_GRADE),
            min(max(acceleration, -MAX_ACCELERATION), MAX_ACCELERATION),
            altitude,
        )
    return result


def _windows(values: Sequence[float], half: float) -> list[tuple[int, int]]:
    """For each point, the first and last one within `half` of it (at least the neighbors).

    The values only go up, so both ends only move forward.
    """
    windows = []
    low = high = 0
    last = len(values) - 1
    for i, value in enumerate(values):
        while values[low] < value - half:
            low += 1
        high = max(high, i)
        while high < last and values[high + 1] <= value + half:
            high += 1
        windows.append((min(low, max(i - 1, 0)), max(high, min(i + 1, last))))
    return windows


def power_seconds(segments: Sequence[Sequence[Sample]]) -> dict[int, float]:
    """Moving time at each watt value. Coasting counts as 0 W, stops do not count."""
    seconds: dict[int, float] = {}
    for samples in segments:
        for before, after in zip(samples, samples[1:], strict=False):
            span = after.offset_s - before.offset_s
            if after.power_w is None or not 0 < span <= MAX_GAP_S:
                continue
            if before.distance_m is not None and after.distance_m is not None:
                if (after.distance_m - before.distance_m) / span < MOVING_MS:
                    continue
            seconds[after.power_w] = seconds.get(after.power_w, 0.0) + span
    return seconds


def average_watts(seconds: dict[int, float]) -> float | None:
    total = sum(seconds.values())
    return sum(w * s for w, s in seconds.items()) / total if total else None
