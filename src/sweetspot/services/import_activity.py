# SPDX-License-Identifier: GPL-3.0-only
"""Import one GPX file in two steps: look first, save after the user agrees."""

import hashlib
import sqlite3
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.duplicates import looks_like_same_ride
from sweetspot.core.errors import (
    DuplicateActivityError,
    ImportFailedError,
    ImportRejectedError,
)
from sweetspot.core.metrics import Metrics, compute_metrics
from sweetspot.database.activities import add_activity, has_file_hash, list_activities
from sweetspot.database.bikes import default_bike_id
from sweetspot.importers.gpx import GpxTrack, parse_gpx
from sweetspot.platform.files import atomic_write, local_utc_offset_s

PROCESSING_VERSION = 2


@dataclass(frozen=True)
class Preview:
    """What the user sees before deciding to save."""

    data: bytes  # the exact bytes that were checked and will be copied
    file_hash: str
    default_title: str
    track: GpxTrack
    metrics: Metrics
    possible_duplicates: list[Activity]


def prepare_gpx(connection: sqlite3.Connection, path: Path) -> Preview:
    """Read and check a file without changing anything."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ImportRejectedError("import.error_unreadable") from exc
    file_hash = hashlib.sha256(data).hexdigest()
    if has_file_hash(connection, file_hash):
        raise DuplicateActivityError("import.error_duplicate")
    track = parse_gpx(data)
    metrics = compute_metrics(track.segments)
    similar = [
        other
        for other in list_activities(connection)
        if looks_like_same_ride(
            track.start_time_utc,
            metrics.elapsed_time_s,
            metrics.distance_m,
            other.start_time_utc,
            other.elapsed_time_s,
            other.distance_m,
        )
    ]
    return Preview(data, file_hash, track.title or path.stem, track, metrics, similar)


def _average(preview: Preview, field: str) -> float | None:
    samples = (s for segment in preview.track.segments for s in segment)
    values = [value for s in samples if (value := getattr(s, field)) is not None]
    return sum(values) / len(values) if values else None


def _build_activity(preview: Preview, modality: Modality) -> Activity:
    """Turn a preview into the record that goes to the database."""
    start = preview.track.start_time_utc
    offset = local_utc_offset_s(start)
    local = start + timedelta(seconds=offset)
    file_path = f"{local:%Y}/{local:%Y-%m-%d_%H%M%S}_{preview.file_hash[:8]}.gpx"
    metrics = preview.metrics
    return Activity(
        id=None,
        file_hash=preview.file_hash,
        file_path=file_path,
        source_format="gpx",
        start_time_utc=start,
        utc_offset_s=offset,
        modality=modality,
        title=preview.default_title,
        notes="",
        moving_time_s=metrics.moving_time_s,
        elapsed_time_s=metrics.elapsed_time_s,
        distance_m=metrics.distance_m,
        elevation_gain_m=metrics.elevation_gain_m,
        avg_speed_kmh=metrics.avg_speed_kmh,
        max_speed_kmh=metrics.max_speed_kmh,
        avg_heart_rate_bpm=_average(preview, "heart_rate_bpm"),
        avg_power_w=_average(preview, "power_w"),
        avg_cadence_rpm=_average(preview, "cadence_rpm"),
        processing_version=PROCESSING_VERSION,
        climbing_time_s=metrics.climbing_time_s,
        hr_seconds=metrics.hr_seconds,
    )


def save_activity(
    connection: sqlite3.Connection, library: Path, preview: Preview, modality: Modality
) -> Activity:
    """Copy the file and record it. If recording fails, the copy is removed."""
    if has_file_hash(connection, preview.file_hash):
        raise DuplicateActivityError("import.error_duplicate")
    activity = _build_activity(preview, modality)
    destination = library / activity.file_path
    # Never overwrite, and later delete, a different file that has the same name.
    if destination.exists() and destination.read_bytes() != preview.data:
        raise ImportFailedError("import.error_cannot_save")
    try:
        atomic_write(destination, preview.data)
        with_bike = replace(activity, bike_id=default_bike_id(connection))
        return add_activity(connection, with_bike)
    except (OSError, sqlite3.Error) as exc:
        destination.unlink(missing_ok=True)
        raise ImportFailedError("import.error_cannot_save") from exc
