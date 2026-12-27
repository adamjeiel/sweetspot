# SPDX-License-Identifier: GPL-3.0-only
"""Open the database and bring its structure up to date."""

import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


def migrate(connection: sqlite3.Connection, folder: Path = MIGRATIONS) -> None:
    """Apply, in order, each migration newer than the database.

    Each one runs in its own transaction together with its version number,
    so a failure leaves the database as it was before that file.
    """
    current = connection.execute("PRAGMA user_version").fetchone()[0]
    for script in sorted(folder.glob("*.sql")):
        version = int(script.name.split("_")[0])
        if version <= current:
            continue
        sql = script.read_text(encoding="utf-8")
        try:
            connection.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {version};\nCOMMIT;")
        except sqlite3.Error:
            connection.rollback()
            raise


def _copy_before_migrating(connection: sqlite3.Connection, path: Path, folder: Path) -> None:
    """Keep the old database when an update is about to change its structure."""
    current = connection.execute("PRAGMA user_version").fetchone()[0]
    newest = max(int(script.name.split("_")[0]) for script in folder.glob("*.sql"))
    if not 0 < current < newest:
        return
    destination = path.with_name(f"{path.stem}-before-v{newest}{path.suffix}")
    if destination.exists():
        return
    # Write aside first: a half written copy must not pass for a good one.
    partial = destination.with_suffix(".partial")
    partial.unlink(missing_ok=True)
    copy = sqlite3.connect(partial)
    try:
        connection.backup(copy)
    finally:
        copy.close()
    partial.replace(destination)


def open_database(path: Path) -> sqlite3.Connection:
    """Open (or create) the database file, ready to use."""
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        _copy_before_migrating(connection, path, MIGRATIONS)
        migrate(connection)
    except (OSError, sqlite3.Error):
        connection.close()
        raise
    return connection
