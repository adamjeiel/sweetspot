# SPDX-License-Identifier: GPL-3.0-only
"""Delete an activity, sending its file and pictures to the system trash."""

import logging
import sqlite3
from collections.abc import Callable
from pathlib import Path

from sweetspot.core.errors import DeleteFailedError
from sweetspot.database.activities import delete_row, get_activity
from sweetspot.database.images import delete_image_rows_of, list_images

logger = logging.getLogger(__name__)

# Returns True when the file really went to the trash.
MoveToTrash = Callable[[Path], bool]


def delete_activity(
    connection: sqlite3.Connection, library: Path, activity_id: int, move_to_trash: MoveToTrash
) -> None:
    """Remove the record and trash the file. If trashing fails, keep both."""
    path = library / get_activity(connection, activity_id).file_path
    pictures = [library / image.file_path for image in list_images(connection, activity_id)]
    # An error inside this block undoes the DELETE.
    with connection:
        delete_row(connection, activity_id)
        delete_image_rows_of(connection, activity_id)
        if path.exists() and not move_to_trash(path):
            raise DeleteFailedError("activity.error_cannot_delete")
    # Only now: a picture that cannot be trashed just stays in the folder.
    for picture in pictures:
        if picture.exists() and not move_to_trash(picture):
            logger.warning("Picture not moved to the trash: %s", picture.name)
