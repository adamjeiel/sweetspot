# SPDX-License-Identifier: GPL-3.0-only
"""Keep the pictures of each activity inside the activity folder."""

import hashlib
import sqlite3
from pathlib import Path

from sweetspot.core.activity import ActivityImage
from sweetspot.core.errors import ImageError
from sweetspot.database import images as table
from sweetspot.database.activities import get_activity
from sweetspot.platform.files import atomic_write
from sweetspot.services.delete_activity import MoveToTrash

FOLDER = "images"
MAX_PER_ACTIVITY = 12


def activity_images(connection: sqlite3.Connection, activity_id: int) -> list[ActivityImage]:
    return table.list_images(connection, activity_id)


def add_image(
    connection: sqlite3.Connection, library: Path, activity_id: int, jpeg: bytes
) -> ActivityImage:
    """Store an already reduced JPEG. The same picture twice is kept only once."""
    activity = get_activity(connection, activity_id)
    file_hash = hashlib.sha256(jpeg).hexdigest()
    existing = table.list_images(connection, activity_id)
    for image in existing:
        if image.file_hash == file_hash:
            return image
    if len(existing) >= MAX_PER_ACTIVITY:
        raise ImageError("images.error_limit", limit=MAX_PER_ACTIVITY)
    name = f"{FOLDER}/{activity.file_hash[:8]}_{file_hash[:16]}.jpg"
    try:
        atomic_write(library / name, jpeg)
    except OSError as exc:
        raise ImageError("images.error_save") from exc
    try:
        return table.add_image(connection, ActivityImage(None, activity_id, name, file_hash))
    except sqlite3.Error as exc:
        (library / name).unlink(missing_ok=True)
        raise ImageError("images.error_save") from exc


def remove_image(
    connection: sqlite3.Connection, library: Path, image_id: int, move_to_trash: MoveToTrash
) -> None:
    """Remove the record and trash the copy. If trashing fails, keep both."""
    found = [image for image in table.list_images(connection) if image.id == image_id]
    if not found:
        return
    path = library / found[0].file_path
    # An error inside this block undoes the DELETE.
    with connection:
        table.delete_image_row(connection, image_id)
        if path.exists() and not move_to_trash(path):
            raise ImageError("images.error_delete")
