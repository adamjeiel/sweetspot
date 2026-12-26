# SPDX-License-Identifier: GPL-3.0-only
"""Import many GPX files. A problem in one file never stops the others."""

import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.duplicates import looks_like_same_ride
from sweetspot.core.errors import (
    DuplicateActivityError,
    ImportFailedError,
    ImportRejectedError,
    SweetspotError,
)
from sweetspot.platform.files import local_utc_offset_s
from sweetspot.services.import_activity import Preview, prepare_gpx, save_activity

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BatchItem:
    """The light summary of one file, without its points, to keep memory low."""

    path: Path
    error: SweetspotError | None = None
    file_hash: str = ""
    title: str = ""
    day: date | None = None  # local date of the ride
    distance_m: float = 0.0
    needs_cycling_confirmation: bool = False
    suspected_indoor: bool = False
    similar_saved: list[Activity] = field(default_factory=list)
    similar_in_batch: list[Path] = field(default_factory=list)


@dataclass(frozen=True)
class Choice:
    """A file the user decided to import."""

    path: Path
    file_hash: str
    modality: Modality


@dataclass(frozen=True)
class BatchResult:
    """Either the saved activity or the reason it was not saved."""

    path: Path
    activity: Activity | None = None
    error: SweetspotError | None = None


def _unexpected(path: Path) -> SweetspotError:
    # Called inside an except block, so the log keeps the technical details.
    logger.exception("Could not import %s", path.name)
    return ImportRejectedError("import.error_unexpected")


def _same_ride(a: Preview, b: Preview) -> bool:
    return looks_like_same_ride(
        a.track.start_time_utc,
        a.metrics.elapsed_time_s,
        a.metrics.distance_m,
        b.track.start_time_utc,
        b.metrics.elapsed_time_s,
        b.metrics.distance_m,
    )


def _summary(path: Path, preview: Preview, in_batch: list[Path]) -> BatchItem:
    start = preview.track.start_time_utc
    return BatchItem(
        path=path,
        file_hash=preview.file_hash,
        title=preview.default_title,
        day=(start + timedelta(seconds=local_utc_offset_s(start))).date(),
        distance_m=preview.metrics.distance_m,
        needs_cycling_confirmation=preview.track.activity_type is None,
        suspected_indoor=preview.metrics.suspected_indoor,
        similar_saved=preview.possible_duplicates,
        similar_in_batch=in_batch,
    )


def prepare_batch(connection: sqlite3.Connection, paths: list[Path]) -> list[BatchItem]:
    """Check every file without saving anything."""
    items: list[BatchItem] = []
    accepted: list[tuple[Path, Preview]] = []
    for path in paths:
        try:
            preview = prepare_gpx(connection, path)
            if any(preview.file_hash == other.file_hash for _, other in accepted):
                raise DuplicateActivityError("import.error_duplicate")
        except SweetspotError as error:
            items.append(BatchItem(path, error))
            continue
        except Exception:
            items.append(BatchItem(path, _unexpected(path)))
            continue
        similar = [other for other, earlier in accepted if _same_ride(preview, earlier)]
        items.append(_summary(path, preview, similar))
        # Keep only what the comparisons need: drop the bytes and the points.
        light = Preview(b"", preview.file_hash, "", preview.track, preview.metrics, [])
        light.track.segments.clear()
        accepted.append((path, light))
    return items


def save_batch(
    connection: sqlite3.Connection, library: Path, choices: list[Choice]
) -> list[BatchResult]:
    """Save each chosen file on its own, reading it again."""
    results = []
    for choice in choices:
        try:
            preview = prepare_gpx(connection, choice.path)
            if preview.file_hash != choice.file_hash:
                raise ImportFailedError("import.error_file_changed")
            activity = save_activity(connection, library, preview, choice.modality)
            results.append(BatchResult(choice.path, activity=activity))
        except SweetspotError as error:
            results.append(BatchResult(choice.path, error=error))
        except Exception:
            results.append(BatchResult(choice.path, error=_unexpected(choice.path)))
    return results
