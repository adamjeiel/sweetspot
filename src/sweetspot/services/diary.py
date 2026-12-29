# SPDX-License-Identifier: GPL-3.0-only
"""The training notebook: how each ride felt, and what was written about it."""

import sqlite3
from dataclasses import dataclass

from sweetspot.core.activity import Activity, ActivityImage
from sweetspot.database.activities import list_activities, update_diary
from sweetspot.database.images import list_images

FEELINGS = range(1, 6)  # very bad to great
EFFORTS = range(1, 11)


@dataclass(frozen=True)
class Entry:
    """One ride that has something written or a picture."""

    activity: Activity
    images: tuple[ActivityImage, ...]


def save_diary(
    connection: sqlite3.Connection,
    activity_id: int,
    notes: str,
    feeling: int | None,
    effort: int | None,
) -> None:
    """None means not informed."""
    if (feeling is not None and feeling not in FEELINGS) or (
        effort is not None and effort not in EFFORTS
    ):
        raise ValueError("feeling or effort out of range")
    update_diary(connection, activity_id, notes.strip(), feeling, effort)


def diary_entries(connection: sqlite3.Connection) -> list[Entry]:
    """Newest first."""
    pictures: dict[int, list[ActivityImage]] = {}
    for image in list_images(connection):
        pictures.setdefault(image.activity_id, []).append(image)
    entries = []
    for activity in list_activities(connection):
        images = tuple(pictures.get(activity.id or 0, ()))
        if activity.notes or activity.feeling or activity.effort or images:
            entries.append(Entry(activity, images))
    return entries
