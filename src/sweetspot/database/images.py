# SPDX-License-Identifier: GPL-3.0-only
"""Save and read the pictures of activities with plain SQL."""

import sqlite3
from dataclasses import asdict, replace

from sweetspot.core.activity import ActivityImage


def add_image(connection: sqlite3.Connection, image: ActivityImage) -> ActivityImage:
    query = (
        "INSERT INTO activity_image (activity_id, file_path, file_hash) "
        "VALUES (:activity_id, :file_path, :file_hash)"
    )
    with connection:
        cursor = connection.execute(query, asdict(image))
    return replace(image, id=cursor.lastrowid)


def list_images(
    connection: sqlite3.Connection, activity_id: int | None = None
) -> list[ActivityImage]:
    """Pictures of one activity, or of all of them, oldest first."""
    query = "SELECT * FROM activity_image"
    values: tuple[int, ...] = ()
    if activity_id is not None:
        query += " WHERE activity_id = ?"
        values = (activity_id,)
    rows = connection.execute(f"{query} ORDER BY id", values)
    return [ActivityImage(**dict(row)) for row in rows]


def delete_image_row(connection: sqlite3.Connection, image_id: int) -> None:
    """The caller opens and closes the transaction."""
    connection.execute("DELETE FROM activity_image WHERE id = ?", (image_id,))


def delete_image_rows_of(connection: sqlite3.Connection, activity_id: int) -> None:
    """The caller opens and closes the transaction."""
    connection.execute("DELETE FROM activity_image WHERE activity_id = ?", (activity_id,))
