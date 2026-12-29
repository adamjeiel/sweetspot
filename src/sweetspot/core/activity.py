# SPDX-License-Identifier: GPL-3.0-only
"""The summary of one activity, as stored in the library."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class Modality(StrEnum):
    """Kinds of cycling in the MVP."""

    ROAD = "road"
    GRAVEL = "gravel"
    XC = "xc"


@dataclass(frozen=True)
class Activity:
    """One activity. Missing values are None, never zero."""

    id: int | None  # None until the database saves it
    file_hash: str
    file_path: str  # relative to the activity folder
    source_format: str  # "gpx" or "fit"
    start_time_utc: datetime
    utc_offset_s: int
    modality: Modality
    title: str
    notes: str
    moving_time_s: float | None
    elapsed_time_s: float
    distance_m: float | None
    elevation_gain_m: float | None
    avg_speed_kmh: float | None
    max_speed_kmh: float | None
    avg_heart_rate_bpm: float | None
    avg_power_w: float | None
    avg_cadence_rpm: float | None
    processing_version: int
    climbing_time_s: float | None = None
    hr_seconds: dict[int, float] | None = None  # moving seconds at each bpm
    favorite: bool = False  # marked by the athlete to keep at hand
    bike_id: int | None = None  # the bike used, if told
    feeling: int | None = None  # 1 very bad to 5 great
    effort: int | None = None  # 1 very easy to 10 all out


@dataclass(frozen=True)
class ActivityImage:
    """A picture attached to an activity."""

    id: int | None
    activity_id: int
    file_path: str  # relative to the activity folder
    file_hash: str
