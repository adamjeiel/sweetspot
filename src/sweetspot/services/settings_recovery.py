# SPDX-License-Identifier: GPL-3.0-only
"""Replace a damaged settings file without losing it."""

import logging
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from sweetspot.core.errors import SweetspotError
from sweetspot.platform.archive import extract_archive
from sweetspot.services.settings import Settings, load_settings, save_settings

logger = logging.getLogger(__name__)


def settings_from_backups(data_folder: Path) -> Settings | None:
    """The settings of the newest backup that has a readable copy."""
    backups = (data_folder / "backups").glob("*.zip")
    for backup in sorted(backups, key=lambda path: path.stat().st_mtime, reverse=True):
        with tempfile.TemporaryDirectory() as folder:
            try:
                if "settings.json" not in extract_archive(backup, Path(folder)):
                    continue
                return load_settings(Path(folder))
            except (OSError, ValueError, KeyError, zipfile.BadZipFile, SweetspotError):
                logger.warning("No usable settings in %s", backup.name)
    return None


def replace_settings(data_folder: Path, settings: Settings | None, now: datetime) -> None:
    """Set the damaged file aside and write new settings, or none for first use."""
    damaged = data_folder / "settings.json"
    if damaged.exists():
        damaged.rename(data_folder / f"settings-damaged-{now:%Y-%m-%d_%H%M%S}.json")
    if settings is not None:
        save_settings(data_folder, settings)
