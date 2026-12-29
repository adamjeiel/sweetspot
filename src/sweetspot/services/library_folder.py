# SPDX-License-Identifier: GPL-3.0-only
"""Change where activity files are kept, without risking them."""

import hashlib
import sqlite3
from dataclasses import replace
from pathlib import Path

from sweetspot.core.errors import LibraryFolderError
from sweetspot.database.activities import list_activities
from sweetspot.database.images import list_images
from sweetspot.platform.files import atomic_write
from sweetspot.services.settings import Settings, load_settings, save_settings


def _check_folders(old: Path, new: Path) -> None:
    if not new.is_absolute():
        raise LibraryFolderError("library.error_folder")
    old, new = old.resolve(), new.resolve()
    if old != new and (new.is_relative_to(old) or old.is_relative_to(new)):
        raise LibraryFolderError("library.error_nested")


def _copy_checked(source: Path, target: Path, file_hash: str, created: list[Path]) -> None:
    """Copy one file and read it back. Never overwrite a different file."""
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != file_hash:
        raise LibraryFolderError("library.error_source")
    if target.exists():
        if target.read_bytes() != data:
            raise LibraryFolderError("library.error_conflict")
        return
    created.append(target)
    atomic_write(target, data)
    if target.read_bytes() != data:
        raise LibraryFolderError("library.error_copy")


def change_library_folder(
    connection: sqlite3.Connection, data_folder: Path, new_folder: Path
) -> Settings:
    """Copy every file, check it, and only then start using the new folder.

    The old folder is left untouched. On failure, only the copies made here are
    removed and the settings stay as they were.
    """
    settings = load_settings(data_folder)
    old = Path(settings.library_folder)
    _check_folders(old, new_folder)
    changed = replace(settings, library_folder=str(new_folder))
    created: list[Path] = []
    try:
        new_folder.mkdir(parents=True, exist_ok=True)
        if old.resolve() != new_folder.resolve():
            for activity in list_activities(connection):
                source = old / activity.file_path
                if not source.is_file():
                    raise LibraryFolderError("library.error_source")
                _copy_checked(source, new_folder / activity.file_path, activity.file_hash, created)
            for image in list_images(connection):
                # A picture already lost must not keep the user in the old folder.
                if (old / image.file_path).is_file():
                    target = new_folder / image.file_path
                    _copy_checked(old / image.file_path, target, image.file_hash, created)
        save_settings(data_folder, changed)
    except (OSError, LibraryFolderError) as exc:
        for path in created:
            path.unlink(missing_ok=True)
        if isinstance(exc, LibraryFolderError):
            raise
        raise LibraryFolderError("library.error_copy") from exc
    return changed
