# SPDX-License-Identifier: GPL-3.0-only
"""Calculate new values for activities saved by an older version."""

import logging
import sqlite3
from pathlib import Path

from sweetspot.core.errors import ActivityFileError
from sweetspot.core.metrics import climbing_time, heart_rate_seconds
from sweetspot.database.activities import list_activities, update_processed
from sweetspot.services.activity_details import load_series
from sweetspot.services.import_activity import PROCESSING_VERSION

logger = logging.getLogger(__name__)


def reprocess_library(connection: sqlite3.Connection, library: Path) -> int:
    """Fill the new values and return how many activities could not be read.

    Only the new values change. A file that is missing is tried again next time.
    """
    failed = 0
    for activity in list_activities(connection):
        if activity.processing_version >= PROCESSING_VERSION or activity.id is None:
            continue
        try:
            segments = load_series(connection, library, activity.id)
        except ActivityFileError:
            logger.warning("Could not reprocess activity %s", activity.id)
            failed += 1
            continue
        has_altitude = any(s.altitude_m is not None for segment in segments for s in segment)
        climbing = climbing_time(segments) if has_altitude else None
        heart = heart_rate_seconds(segments) or None
        update_processed(connection, activity.id, climbing, heart, PROCESSING_VERSION)
    return failed
