# SPDX-License-Identifier: GPL-3.0-only
"""One recorded point of an activity."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """A point in time. Missing values are None, never zero."""

    offset_s: float
    latitude_deg: float | None = None
    longitude_deg: float | None = None
    altitude_m: float | None = None
    distance_m: float | None = None
    speed_kmh: float | None = None
    heart_rate_bpm: int | None = None
    power_w: int | None = None
    cadence_rpm: int | None = None
