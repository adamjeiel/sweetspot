# SPDX-License-Identifier: GPL-3.0-only
"""One bad file in a batch must not stop the good ones."""

from pathlib import Path

import pytest

from sweetspot.core.activity import Modality
from sweetspot.database.activities import list_activities
from sweetspot.database.connection import open_database
from sweetspot.services import import_batch as batch


def gpx(tmp_path: Path, name: str, day: int = 1, title: str = "Ride") -> Path:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-{day:02d}T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    path = tmp_path / name
    path.write_text(f"<gpx><trk><name>{title}</name><trkseg>{points}</trkseg></trk></gpx>")
    return path


def error_keys(items: list[batch.BatchItem]) -> list[str | None]:
    return [item.error.message_key if item.error else None for item in items]


def test_bad_and_repeated_files_are_isolated(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    (tmp_path / "bad.gpx").write_text("not xml")
    good = gpx(tmp_path, "a.gpx")
    other = gpx(tmp_path, "b.gpx", day=2)
    items = batch.prepare_batch(connection, [good, tmp_path / "bad.gpx", good, other])
    assert error_keys(items) == [None, "import.error_corrupted", "import.error_duplicate", None]
    assert list_activities(connection) == []


def test_similar_files_inside_the_batch_are_reported(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    first = gpx(tmp_path, "a.gpx")
    items = batch.prepare_batch(connection, [first, gpx(tmp_path, "b.gpx", title="Copy")])
    assert items[1].similar_in_batch == [first]


def test_saves_each_choice_and_reports_each_result(tmp_path: Path) -> None:
    connection = open_database(tmp_path / "db")
    paths = [gpx(tmp_path, "a.gpx"), gpx(tmp_path, "b.gpx", day=2)]
    items = batch.prepare_batch(connection, paths)
    choices = [batch.Choice(i.path, i.file_hash, Modality.XC) for i in items]
    paths[0].write_text("changed after the preview")
    results = batch.save_batch(connection, tmp_path / "library", choices)
    assert results[0].error is not None
    assert results[1].activity is not None
    assert list_activities(connection) == [results[1].activity]


def test_unexpected_error_is_logged_and_isolated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def crash(*_: object) -> None:
        raise RuntimeError("bug")

    connection = open_database(tmp_path / "db")
    monkeypatch.setattr(batch, "prepare_gpx", crash)
    items = batch.prepare_batch(connection, [tmp_path / "a.gpx"])
    assert error_keys(items) == ["import.error_unexpected"]
    results = batch.save_batch(
        connection, tmp_path, [batch.Choice(tmp_path / "a.gpx", "x", Modality.XC)]
    )
    assert results[0].error is not None
    assert "Could not import a.gpx" in caplog.text
