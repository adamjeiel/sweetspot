# SPDX-License-Identifier: GPL-3.0-only
"""Notebook and pictures stay with their ride, in backups and in a new folder."""

import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import ImageError
from sweetspot.database.activities import get_activity
from sweetspot.services.backup import create_backup, restore_backup
from sweetspot.services.delete_activity import delete_activity
from sweetspot.services.diary import diary_entries, save_diary
from sweetspot.services.images import MAX_PER_ACTIVITY, activity_images, add_image, remove_image
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.library_folder import change_library_folder
from sweetspot.services.startup import Session, start

NOW = datetime(2026, 1, 10)


def ride(tmp_path: Path) -> tuple[Session, Path, Activity]:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><name>Ride</name><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path / "data", NOW)
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    saved = save_activity(session.connection, library, preview, Modality.ROAD)
    return session, library, saved


def trash(path: Path) -> bool:
    path.unlink()
    return True


def test_notebook_is_saved_with_the_ride(tmp_path: Path) -> None:
    session, _, saved = ride(tmp_path)
    assert diary_entries(session.connection) == []
    save_diary(session.connection, saved.id or 0, " Windy ", 4, 7)
    (entry,) = diary_entries(session.connection)
    assert (entry.activity.notes, entry.activity.feeling, entry.activity.effort) == ("Windy", 4, 7)
    with pytest.raises(ValueError):
        save_diary(session.connection, saved.id or 0, "", 6, None)


def test_the_database_refuses_impossible_values(tmp_path: Path) -> None:
    session, _, saved = ride(tmp_path)
    with pytest.raises(sqlite3.IntegrityError), session.connection:
        session.connection.execute("UPDATE activity SET effort = 11 WHERE id = ?", (saved.id,))


def test_same_picture_is_kept_once_and_there_is_a_limit(tmp_path: Path) -> None:
    session, library, saved = ride(tmp_path)
    first = add_image(session.connection, library, saved.id or 0, b"one")
    assert add_image(session.connection, library, saved.id or 0, b"one") == first
    assert (library / first.file_path).read_bytes() == b"one"
    for number in range(MAX_PER_ACTIVITY - 1):
        add_image(session.connection, library, saved.id or 0, str(number).encode())
    with pytest.raises(ImageError):
        add_image(session.connection, library, saved.id or 0, b"one too many")


def test_picture_stays_if_the_trash_refuses(tmp_path: Path) -> None:
    session, library, saved = ride(tmp_path)
    image = add_image(session.connection, library, saved.id or 0, b"one")
    with pytest.raises(ImageError):
        remove_image(session.connection, library, image.id or 0, lambda _: False)
    assert activity_images(session.connection, saved.id or 0) == [image]
    remove_image(session.connection, library, image.id or 0, trash)
    assert activity_images(session.connection, saved.id or 0) == []
    assert not (library / image.file_path).exists()


def test_deleting_the_ride_trashes_its_pictures(tmp_path: Path) -> None:
    session, library, saved = ride(tmp_path)
    image = add_image(session.connection, library, saved.id or 0, b"one")
    delete_activity(session.connection, library, saved.id or 0, trash)
    assert activity_images(session.connection, saved.id or 0) == []
    assert not (library / image.file_path).exists()


def test_backup_brings_pictures_and_notebook_back(tmp_path: Path) -> None:
    session, library, saved = ride(tmp_path)
    image = add_image(session.connection, library, saved.id or 0, b"one")
    save_diary(session.connection, saved.id or 0, "Legs fine", 5, 3)
    backup = create_backup(session.connection, tmp_path / "data", tmp_path / "b.zip")
    assert backup.missing_files == []
    delete_activity(session.connection, library, saved.id or 0, trash)
    restore_backup(session.connection, tmp_path / "data", backup.path, NOW)
    assert (library / image.file_path).read_bytes() == b"one"
    assert activity_images(session.connection, saved.id or 0) == [image]
    assert get_activity(session.connection, saved.id or 0).feeling == 5


def test_new_folder_receives_the_pictures(tmp_path: Path) -> None:
    session, library, saved = ride(tmp_path)
    image = add_image(session.connection, library, saved.id or 0, b"one")
    change_library_folder(session.connection, tmp_path / "data", tmp_path / "new")
    assert (tmp_path / "new" / image.file_path).read_bytes() == b"one"
    assert (library / image.file_path).exists()  # the old folder is left as it was
