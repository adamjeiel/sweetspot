# SPDX-License-Identifier: GPL-3.0-only
"""Copy and check whole databases, using SQLite's own backup tool."""

import sqlite3
from pathlib import Path

from sweetspot.database.connection import MIGRATIONS, migrate


def copy_database(connection: sqlite3.Connection, destination: Path) -> None:
    """Write a consistent copy of an open database."""
    copy = sqlite3.connect(destination)
    try:
        connection.backup(copy)
    finally:
        copy.close()


def _newest_version() -> int:
    return max(int(script.name.split("_")[0]) for script in MIGRATIONS.glob("*.sql"))


def is_newer(path: Path) -> bool:
    """Tell whether a newer version of the app made this database."""
    connection = sqlite3.connect(path)
    try:
        return connection.execute("PRAGMA user_version").fetchone()[0] > _newest_version()
    finally:
        connection.close()


def check_database(path: Path) -> None:
    """Raise sqlite3.Error if damaged or made by a newer version of the app."""
    connection = sqlite3.connect(path)
    try:
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("integrity check failed")
        if connection.execute("PRAGMA user_version").fetchone()[0] > _newest_version():
            raise sqlite3.DatabaseError("database is from a newer version")
    finally:
        connection.close()


def replace_contents(connection: sqlite3.Connection, source: Path) -> None:
    """Load a checked copy into the open database, all at once."""
    other = sqlite3.connect(source)
    try:
        migrate(other)
        other.backup(connection)
    finally:
        other.close()
