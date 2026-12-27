# SPDX-License-Identifier: GPL-3.0-only
"""Turn samples into the lists the charts draw. No Qt here."""

from bisect import bisect_left
from collections.abc import Sequence
from math import nan

from sweetspot.core.metrics import distance_between
from sweetspot.core.sample import Sample

# A long silence plus a jump means the route in between is unknown.
GAP_S = 30.0
GAP_M = 100.0


def chart_points(segments: Sequence[Sequence[Sample]], field: str) -> tuple[list[float], ...]:
    """Kilometres and values. NaN leaves a hole in the line instead of guessing."""
    kilometres: list[float] = []
    values: list[float] = []
    before_m = 0.0
    for segment in segments:
        for sample in segment:
            value = getattr(sample, field)
            kilometres.append((before_m + (sample.distance_m or 0.0)) / 1000)
            values.append(nan if value is None else float(value))
        if segment:
            before_m += segment[-1].distance_m or 0.0
            kilometres.append(before_m / 1000)
            values.append(nan)
    return kilometres, values


def track_points(segments: Sequence[Sequence[Sample]]) -> tuple[list[float], ...]:
    """Longitudes and latitudes, broken where the route is unknown."""
    longitudes: list[float] = []
    latitudes: list[float] = []
    for segment in segments:
        previous: Sample | None = None
        for sample in segment:
            if sample.longitude_deg is None or sample.latitude_deg is None:
                continue
            if (
                previous
                and sample.offset_s - previous.offset_s > GAP_S
                and distance_between(previous, sample) > GAP_M
            ):
                longitudes.append(nan)
                latitudes.append(nan)
            longitudes.append(sample.longitude_deg)
            latitudes.append(sample.latitude_deg)
            previous = sample
        longitudes.append(nan)
        latitudes.append(nan)
    return longitudes, latitudes


def route_samples(
    segments: Sequence[Sequence[Sample]],
) -> tuple[list[float], list[Sample]]:
    """Every sample with its kilometre, in the same scale as the charts."""
    kilometres: list[float] = []
    samples: list[Sample] = []
    before_m = 0.0
    for segment in segments:
        for sample in segment:
            kilometres.append((before_m + (sample.distance_m or 0.0)) / 1000)
            samples.append(sample)
        if segment:
            before_m += segment[-1].distance_m or 0.0
    return kilometres, samples


def nearest_index(kilometres: Sequence[float], x: float) -> int | None:
    """The sample closest to a kilometre. The list is in riding order."""
    if not kilometres:
        return None
    after = bisect_left(kilometres, x)
    around = [i for i in (after - 1, after) if 0 <= i < len(kilometres)]
    return min(around, key=lambda i: abs(kilometres[i] - x))
