# SPDX-License-Identifier: GPL-3.0-only
"""Five heart rate zones, as shares of the athlete's maximum."""

from collections.abc import Mapping

# Upper limit of zones 1 to 4, as a percentage of the maximum heart rate.
ZONE_LIMITS = (60, 70, 80, 90)
ZONE_COUNT = len(ZONE_LIMITS) + 1
# The highest value only counts after this long, so one sensor spike is ignored.
MIN_PEAK_S = 5.0


def zone_floors(max_bpm: int) -> list[int]:
    """The first heart rate of zones 2 to 5."""
    # A limit belongs to the zone below it. Integers avoid float rounding errors.
    return [max_bpm * limit // 100 + 1 for limit in ZONE_LIMITS]


def zone_seconds(hr_seconds: Mapping[int, float], max_bpm: int) -> list[float]:
    """Time spent in each zone."""
    floors = zone_floors(max_bpm)
    totals = [0.0] * ZONE_COUNT
    for bpm, seconds in hr_seconds.items():
        totals[sum(bpm >= floor for floor in floors)] += seconds
    return totals


def main_zone(hr_seconds: Mapping[int, float], max_bpm: int) -> int | None:
    """The zone (1 to 5) with most time, or None without heart rate data."""
    totals = zone_seconds(hr_seconds, max_bpm)
    if not any(totals):
        return None
    return totals.index(max(totals)) + 1


def estimate_max_hr(hr_seconds: Mapping[int, float]) -> int | None:
    """The highest heart rate that was held for a few seconds."""
    above = 0.0
    for bpm in sorted(hr_seconds, reverse=True):
        above += hr_seconds[bpm]
        if above >= MIN_PEAK_S:
            return bpm
    return None
