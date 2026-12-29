# SPDX-License-Identifier: GPL-3.0-only
"""Back up database, settings and activity files, and restore them."""

import sqlite3
import tempfile
import zipfile
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from sweetspot.core.errors import BackupError, SweetspotError
from sweetspot.database.activities import list_activities
from sweetspot.database.images import list_images
from sweetspot.database.snapshot import check_database, copy_database, replace_contents
from sweetspot.platform.archive import extract_archive, write_archive
from sweetspot.platform.files import atomic_write
from sweetspot.services.reprocess import reprocess_library
from sweetspot.services.settings import load_settings, save_settings

KEPT_AUTOMATIC = 7
DATABASE_ENTRY = "library.db"
SETTINGS_ENTRY = "settings.json"
FILES_PREFIX = "activities/"


@dataclass(frozen=True)
class Backup:
    """A finished backup and the activity files that could not be included."""

    path: Path
    missing_files: list[str]


def create_backup(connection: sqlite3.Connection, data_folder: Path, destination: Path) -> Backup:
    """Write one backup file. The current data is only read."""
    try:
        settings = load_settings(data_folder)
        library = Path(settings.library_folder)
        with tempfile.TemporaryDirectory() as folder:
            staging = Path(folder)
            copy_database(connection, staging / DATABASE_ENTRY)
            save_settings(staging, settings)
            entries = {
                DATABASE_ENTRY: staging / DATABASE_ENTRY,
                SETTINGS_ENTRY: staging / SETTINGS_ENTRY,
            }
            missing = []
            names = [activity.file_path for activity in list_activities(connection)]
            names += [image.file_path for image in list_images(connection)]
            for name in names:
                source = library / name
                if source.is_file():
                    entries[FILES_PREFIX + name] = source
                else:
                    missing.append(name)
            write_archive(destination, entries)
    except (OSError, sqlite3.Error) as exc:
        raise BackupError("backup.error_create") from exc
    return Backup(destination, missing)


def last_backup(data_folder: Path) -> datetime | None:
    """When the newest automatic backup was written."""
    times = [path.stat().st_mtime for path in (data_folder / "backups").glob("auto-*.zip")]
    return datetime.fromtimestamp(max(times)) if times else None


def automatic_backup(
    connection: sqlite3.Connection, data_folder: Path, now: datetime
) -> Backup | None:
    """Once a day, keeping the newest seven. Manual backups are never removed."""
    folder = data_folder / "backups"
    destination = folder / f"auto-{now:%Y-%m-%d}.zip"
    # An empty library must not push older, useful backups out.
    if destination.exists() or not list_activities(connection):
        return None
    backup = create_backup(connection, data_folder, destination)
    for old in sorted(folder.glob("auto-*.zip"))[:-KEPT_AUTOMATIC]:
        old.unlink()
    return backup


def _extract_checked(source: Path, staging: Path) -> list[str]:
    """Extract a backup and validate its database and settings."""
    try:
        entries = extract_archive(source, staging)
        check_database(staging / DATABASE_ENTRY)
        load_settings(staging)
    except (
        OSError,
        ValueError,
        KeyError,
        zipfile.BadZipFile,
        sqlite3.Error,
        SweetspotError,
    ) as exc:
        raise BackupError("backup.error_invalid") from exc
    return entries


def check_backup(source: Path) -> None:
    """Raise BackupError unless the backup can be restored."""
    with tempfile.TemporaryDirectory() as folder:
        _extract_checked(source, Path(folder))


def restore_backup(
    connection: sqlite3.Connection, data_folder: Path, source: Path, now: datetime
) -> Path:
    """Replace the library with a backup and return the safety copy made first.

    Everything is checked before anything changes. The current activity folder
    is kept, because a backup may come from another computer.
    """
    current = load_settings(data_folder)
    library = Path(current.library_folder)
    with tempfile.TemporaryDirectory() as folder:
        staging = Path(folder)
        entries = _extract_checked(source, staging)
        saved = load_settings(staging)
        safety = data_folder / "backups" / f"before-restore-{now:%Y-%m-%d_%H%M%S}.zip"
        create_backup(connection, data_folder, safety)
        try:
            for entry in entries:
                if entry.startswith(FILES_PREFIX):
                    target = library / entry.removeprefix(FILES_PREFIX)
                    atomic_write(target, (staging / entry).read_bytes())
            replace_contents(connection, staging / DATABASE_ENTRY)
            save_settings(data_folder, replace(saved, library_folder=current.library_folder))
        except (OSError, sqlite3.Error) as exc:
            raise BackupError("backup.error_restore") from exc
    # The backup may come from an older version of the app.
    reprocess_library(connection, library)
    return safety
