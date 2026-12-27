# SPDX-License-Identifier: GPL-3.0-only
"""Totals calculated from GPS points (docs/CONTRACTS.md, section 5)."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import asin, cos, radians, sin, sqrt

from sweetspot.core.sample import Sample

EARTH_RADIUS_M = 6_371_000
MOVING_SPEED_KMH = 2.0
ELEVATION_THRESHOLD_M = 1.0
MAX_SPEED_WINDOW_S = 10.0
# A longer span includes a recording gap, so it says nothing about top speed.
MAX_SPEED_SPAN_LIMIT_S = 30.0
INDOOR_SPEED_KMH = 5.0
CLIMB_SLOPE = 0.03
# Slope is measured over this distance, because point to point altitude is noisy.
CLIMB_CHUNK_M = 50.0
# A longer silence says nothing about the heart rate in between.
HR_GAP_S = 30.0

Segment = Sequence[Sample]
Step = tuple[float, float]  # (meters, seconds) between two neighbour points


@dataclass(frozen=True)
class Metrics:
    """Totals of one activity."""

    distance_m: float
    elapsed_time_s: float
    moving_time_s: float
    elevation_gain_m: float | None
    avg_speed_kmh: float | None
    max_speed_kmh: float | None
    suspected_indoor: bool
    climbing_time_s: float | None = None
    hr_seconds: dict[int, float] | None = None


def distance_between(a: Sample, b: Sample) -> float:
    """Haversine distance: the length of the arc between two points on Earth."""
    if None in (a.latitude_deg, a.longitude_deg, b.latitude_deg, b.longitude_deg):
        return 0.0
    lat_a, lon_a = radians(a.latitude_deg), radians(a.longitude_deg)  # type: ignore[arg-type]
    lat_b, lon_b = radians(b.latitude_deg), radians(b.longitude_deg)  # type: ignore[arg-type]
    h = sin((lat_b - lat_a) / 2) ** 2
    h += cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(h))


def _steps(segment: Segment) -> list[Step]:
    return [
        (distance_between(a, b), b.offset_s - a.offset_s)
        for a, b in zip(segment, segment[1:], strict=False)
    ]


def _is_moving(step: Step) -> bool:
    meters, seconds = step
    return seconds > 0 and meters / seconds * 3.6 >= MOVING_SPEED_KMH


def _elevation_gain(segment: Segment) -> float:
    """Sum climbs, ignoring changes smaller than the threshold (sensor noise)."""
    heights = [s.altitude_m for s in segment if s.altitude_m is not None]
    if not heights:
        return 0.0
    reference, gain = heights[0], 0.0
    for height in heights[1:]:
        if abs(height - reference) >= ELEVATION_THRESHOLD_M:
            gain += max(height - reference, 0.0)
            reference = height
    return gain


def climbing_time(segments: Sequence[Segment]) -> float:
    """Moving time on stretches that climb 3% or more."""
    total = 0.0
    for segment in segments:
        meters, seconds, bottom = 0.0, 0.0, 0.0
        for a, b in zip(segment, segment[1:], strict=False):
            step = (distance_between(a, b), b.offset_s - a.offset_s)
            if a.altitude_m is None or b.altitude_m is None:
                meters, seconds = 0.0, 0.0
                continue
            if not _is_moving(step):
                continue
            if meters == 0.0:
                bottom = a.altitude_m
            meters += step[0]
            seconds += step[1]
            if meters >= CLIMB_CHUNK_M:
                if (b.altitude_m - bottom) / meters >= CLIMB_SLOPE:
                    total += seconds
                meters, seconds = 0.0, 0.0
    return total


def heart_rate_seconds(segments: Sequence[Segment]) -> dict[int, float]:
    """Moving time at each heart rate, so zones can be recalculated at any time."""
    result: dict[int, float] = {}
    for segment in segments:
        for a, b in zip(segment, segment[1:], strict=False):
            step = (distance_between(a, b), b.offset_s - a.offset_s)
            if b.heart_rate_bpm is None or step[1] > HR_GAP_S or not _is_moving(step):
                continue
            result[b.heart_rate_bpm] = result.get(b.heart_rate_bpm, 0.0) + step[1]
    return result


def window_speeds(steps: list[Step]) -> list[float | None]:
    """Speed at the end of each step, averaged over the last few seconds.

    None where there is not enough history, or the window includes a gap.
    """
    speeds: list[float | None] = []
    start, meters, seconds = 0, 0.0, 0.0
    for step_meters, step_seconds in steps:
        meters += step_meters
        seconds += step_seconds
        while seconds - steps[start][1] >= MAX_SPEED_WINDOW_S:
            meters -= steps[start][0]
            seconds -= steps[start][1]
            start += 1
        usable = MAX_SPEED_WINDOW_S <= seconds <= MAX_SPEED_SPAN_LIMIT_S
        speeds.append(meters / seconds * 3.6 if usable else None)
    return speeds


def add_distance_and_speed(segment: Segment) -> list[Sample]:
    """Fill the running distance and the smoothed speed of each point.

    The distance starts at zero in each segment and counts only moving steps.
    """
    if not segment:
        return []
    steps = _steps(segment)
    total = 0.0
    result = [replace(segment[0], distance_m=0.0)]
    for sample, step, speed in zip(segment[1:], steps, window_speeds(steps), strict=True):
        total += step[0] if _is_moving(step) else 0.0
        result.append(replace(sample, distance_m=total, speed_kmh=speed))
    return result


def compute_metrics(segments: Sequence[Segment]) -> Metrics:
    """Calculate the totals. Nothing is measured across the gap between segments."""
    steps_by_segment = [_steps(segment) for segment in segments]
    moving = [step for steps in steps_by_segment for step in steps if _is_moving(step)]
    distance = sum(meters for meters, _ in moving)
    moving_time = sum(seconds for _, seconds in moving)
    elapsed = segments[-1][-1].offset_s - segments[0][0].offset_s
    has_altitude = any(s.altitude_m is not None for segment in segments for s in segment)
    maximums = [v for steps in steps_by_segment for v in window_speeds(steps) if v is not None]
    # Indoor tests show GPS jitter, so use all the distance over all the time.
    raw_distance = sum(meters for steps in steps_by_segment for meters, _ in steps)
    return Metrics(
        distance_m=distance,
        elapsed_time_s=elapsed,
        moving_time_s=moving_time,
        elevation_gain_m=sum(map(_elevation_gain, segments)) if has_altitude else None,
        avg_speed_kmh=distance / moving_time * 3.6 if moving_time else None,
        max_speed_kmh=max(maximums, default=None),
        suspected_indoor=elapsed > 0 and raw_distance / elapsed * 3.6 < INDOOR_SPEED_KMH,
        climbing_time_s=climbing_time(segments) if has_altitude else None,
        hr_seconds=heart_rate_seconds(segments) or None,
    )
