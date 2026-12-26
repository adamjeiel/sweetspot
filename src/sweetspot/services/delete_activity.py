# SPDX-License-Identifier: GPL-3.0-only
"""Delete an activity, sending its file to the system trash."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from sweetspot.core.errors import DeleteFailedError
from sweetspot.database.activities import delete_row, get_activity

# Returns True when the file really went to the trash.
MoveToTrash = Callable[[Path], bool]


def delete_activity(
    connection: sqlite3.Connection, library: Path, activity_id: int, move_to_trash: MoveToTrash
) -> None:
    """Remove the record and trash the file. If trashing fails, keep both."""
    path = library / get_activity(connection, activity_id).file_path
    # An error inside this block undoes the DELETE.
    with connection:
        delete_row(connection, activity_id)
        if path.exists() and not move_to_trash(path):
            raise DeleteFailedError("activity.error_cannot_delete")
