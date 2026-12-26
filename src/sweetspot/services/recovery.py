# SPDX-License-Identifier: GPL-3.0-only
"""Deal with a damaged database and with files that have no record.

Nothing is ever deleted here: damaged and unknown files are only set aside.
"""

import re
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from sweetspot.core.errors import DatabaseDamagedError, DatabaseNewerError, SettingsError
from sweetspot.database.activities import list_activities
from sweetspot.database.connection import open_database
from sweetspot.database.snapshot import is_newer
from sweetspot.services.backup import check_backup, restore_backup
from sweetspot.services.settings import load_settings

# Only names that the app itself creates, because the folder belongs to the user.
MANAGED_NAME = re.compile(r"\d{4}/\d{4}-\d{2}-\d{2}_\d{6}_[0-9a-f]{8}\.(gpx|fit)")
RECOVERED = "recovered"


def open_library(data_folder: Path) -> sqlite3.Connection:
    """Open the database, telling apart a damaged one from a newer one."""
    data_folder.mkdir(parents=True, exist_ok=True)
    path = data_folder / "library.db"
    try:
        if path.exists() and is_newer(path):
            raise DatabaseNewerError("database.error_newer")
        connection = open_database(path)
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            connection.close()
            raise DatabaseDamagedError("database.error_damaged")
    except sqlite3.OperationalError:
        raise  # locked or no permission: the file itself may be fine
    except sqlite3.DatabaseError as exc:
        raise DatabaseDamagedError("database.error_damaged") from exc
    return connection


def _set_aside(path: Path, now: datetime) -> None:
    if path.exists():
        path.rename(path.with_name(f"{path.stem}-damaged-{now:%Y-%m-%d_%H%M%S}{path.suffix}"))


def restore_damaged_library(data_folder: Path, source: Path, now: datetime) -> sqlite3.Connection:
    """Set the damaged database aside and restore a backup into a new one."""
    check_backup(source)  # a bad backup must leave everything where it is
    # A leftover journal would be applied to the new database, so move it too.
    for suffix in ("", "-journal", "-wal", "-shm"):
        _set_aside(data_folder / f"library.db{suffix}", now)
    try:
        load_settings(data_folder)
    except SettingsError:
        _set_aside(data_folder / "settings.json", now)
    connection = open_database(data_folder / "library.db")
    restore_backup(connection, data_folder, source, now)
    return connection


def find_orphans(connection: sqlite3.Connection, library: Path) -> list[Path]:
    """Activity files in the folder that no record points to."""
    known = {activity.file_path for activity in list_activities(connection)}
    orphans = []
    for path in sorted(library.glob("*/*")):
        name = path.relative_to(library).as_posix()
        if MANAGED_NAME.fullmatch(name) and name not in known:
            orphans.append(path)
    return orphans


def set_aside_orphans(library: Path, orphans: list[Path]) -> list[Path]:
    """Move the files the user confirmed into the 'recovered' folder."""
    folder = library / RECOVERED
    folder.mkdir(parents=True, exist_ok=True)
    moved = []
    for orphan in orphans:
        # mkstemp reserves a free name, so an earlier recovery is not overwritten.
        with tempfile.NamedTemporaryFile(
            dir=folder, prefix=f"{orphan.stem}-", suffix=orphan.suffix, delete=False
        ) as reserved:
            target = Path(reserved.name)
        orphan.replace(target)
        moved.append(target)
    return moved
