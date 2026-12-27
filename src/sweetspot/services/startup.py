# SPDX-License-Identifier: GPL-3.0-only
"""Everything that must happen before the first screen."""

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sweetspot.core.errors import BackupError
from sweetspot.platform.logs import start_logging, stop_logging
from sweetspot.platform.paths import data_dir
from sweetspot.services.backup import automatic_backup
from sweetspot.services.recovery import open_library
from sweetspot.services.reprocess import reprocess_library
from sweetspot.services.settings import Settings, load_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Session:
    """What the interface needs to begin."""

    connection: sqlite3.Connection
    settings: Settings
    first_use: bool
    backup_failed: bool  # the app still opens, but the user must be warned


def default_data_folder() -> Path:
    """Where this system keeps the app's data."""
    return data_dir()


def start(data_folder: Path, now: datetime) -> Session:
    """Start logging, load settings, open the library and make the daily backup.

    Damaged settings or database raise, so the interface can offer recovery.
    """
    start_logging(data_folder / "logs")
    first_use = not (data_folder / "settings.json").exists()
    settings = load_settings(data_folder)
    connection = open_library(data_folder)
    backup_failed = False
    try:
        automatic_backup(connection, data_folder, now)
    except (BackupError, OSError):
        logger.exception("Automatic backup failed")
        backup_failed = True
    reprocess_library(connection, Path(settings.library_folder))
    return Session(connection, settings, first_use, backup_failed)


def release_log() -> None:
    """Close the log file, so its folder can be removed."""
    stop_logging()
