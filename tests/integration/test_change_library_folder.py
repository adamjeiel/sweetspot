# SPDX-License-Identifier: GPL-3.0-only
"""Moving to a new folder copies and checks first; failure changes nothing."""

import sqlite3
from pathlib import Path

import pytest

from sweetspot.core.activity import Modality
from sweetspot.core.errors import LibraryFolderError
from sweetspot.database.connection import open_database
from sweetspot.services import library_folder as service
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.settings import load_settings


def library(tmp_path: Path) -> tuple[sqlite3.Connection, list[str]]:
    """Two saved rides in the default folder."""
    connection = open_database(tmp_path / "db")
    files = []
    for day in (1, 2):
        points = "".join(
            f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-0{day}T10:00:{i:02d}Z</time></trkpt>'
            for i in range(30)
        )
        source = tmp_path / f"{day}.gpx"
        source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>")
        preview = prepare_gpx(connection, source)
        saved = save_activity(connection, tmp_path / "activities", preview, Modality.XC)
        files.append(saved.file_path)
    return connection, files


def test_copies_everything_and_keeps_the_old_folder(tmp_path: Path) -> None:
    connection, files = library(tmp_path)
    new = tmp_path / "new"
    service.change_library_folder(connection, tmp_path, new)
    assert load_settings(tmp_path).library_folder == str(new)
    for name in files:
        assert (new / name).read_bytes() == (tmp_path / "activities" / name).read_bytes()


@pytest.mark.parametrize(
    ("problem", "key"),
    [
        ("missing", "library.error_source"),
        ("changed", "library.error_source"),
        ("conflict", "library.error_conflict"),
        ("disk", "library.error_copy"),
    ],
)
def test_failure_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, problem: str, key: str
) -> None:
    connection, files = library(tmp_path)
    new = tmp_path / "new"
    # The list is newest first, so damaging the oldest fails after one copy.
    oldest = tmp_path / "activities" / files[0]
    if problem == "missing":
        oldest.unlink()
    elif problem == "changed":
        oldest.write_text("changed")
    elif problem == "conflict":
        (new / files[0]).parent.mkdir(parents=True)
        (new / files[0]).write_text("someone else's")
    else:
        real = service.atomic_write

        def fail_second(target: Path, data: bytes) -> None:
            if target == new / files[0]:
                raise OSError("disk full")
            real(target, data)

        monkeypatch.setattr(service, "atomic_write", fail_second)
    with pytest.raises(LibraryFolderError) as error:
        service.change_library_folder(connection, tmp_path, new)
    assert error.value.message_key == key
    assert load_settings(tmp_path).library_folder == str(tmp_path / "activities")
    assert not (new / files[1]).exists()


@pytest.mark.parametrize("folder", ["activities/inside", ".", "relative"])
def test_refuses_unsafe_folders(tmp_path: Path, folder: str) -> None:
    connection, _ = library(tmp_path)
    target = Path(folder) if folder == "relative" else tmp_path / folder
    with pytest.raises(LibraryFolderError):
        service.change_library_folder(connection, tmp_path, target)
