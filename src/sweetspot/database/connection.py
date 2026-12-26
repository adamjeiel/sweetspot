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


def open_database(path: Path) -> sqlite3.Connection:
    """Open (or create) the database file, ready to use."""
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        migrate(connection)
    except sqlite3.Error:
        connection.close()
        raise
    return connection
