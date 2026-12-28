# SPDX-License-Identifier: GPL-3.0-only
"""Training zones, as shares of the maximum heart rate or of the FTP."""

from collections.abc import Mapping, Sequence

# Upper limit of zones 1 to 4, as a percentage of the maximum heart rate.
ZONE_LIMITS = (60, 70, 80, 90)
ZONE_COUNT = len(ZONE_LIMITS) + 1
# Upper limit of power zones 1 to 6, as a percentage of the FTP (Coggan's seven zones).
POWER_ZONE_LIMITS = (55, 75, 90, 105, 120, 150)
# The highest value only counts after this long, so one sensor spike is ignored.
MIN_PEAK_S = 5.0


def zone_floors(reference: int, limits: Sequence[int] = ZONE_LIMITS) -> list[int]:
    """The first value of each zone above the first one."""
    # A limit belongs to the zone below it. Integers avoid float rounding errors.
    return [reference * limit // 100 + 1 for limit in limits]


def valid_limits(limits: Sequence[object], count: int, highest: int) -> bool:
    """Whether the limits are whole percentages that only go up."""
    if len(limits) != count:
        return False
    previous = 0
    for limit in limits:
        if type(limit) is not int or not previous < limit <= highest:
            return False
        previous = limit
    return True


def zone_seconds(
    hr_seconds: Mapping[int, float], max_bpm: int, limits: Sequence[int] = ZONE_LIMITS
) -> list[float]:
    """Time spent in each zone."""
    floors = zone_floors(max_bpm, limits)
    totals = [0.0] * (len(floors) + 1)
    for bpm, seconds in hr_seconds.items():
        totals[sum(bpm >= floor for floor in floors)] += seconds
    return totals


def main_zone(
    hr_seconds: Mapping[int, float], max_bpm: int, limits: Sequence[int] = ZONE_LIMITS
) -> int | None:
    """The zone (1 to 5) with most time, or None without heart rate data."""
    totals = zone_seconds(hr_seconds, max_bpm, limits)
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
