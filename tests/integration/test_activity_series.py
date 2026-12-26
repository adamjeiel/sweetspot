# SPDX-License-Identifier: GPL-3.0-only
"""Series come from the stored file, and a damaged file is reported."""

from pathlib import Path

import pytest

from sweetspot.core.activity import Modality
from sweetspot.core.errors import ActivityFileError
from sweetspot.database.connection import open_database
from sweetspot.services.activity_details import load_series
from sweetspot.services.import_activity import prepare_gpx, save_activity


@pytest.mark.parametrize("damage", [None, "missing", "changed"])
def test_load_series(tmp_path: Path, damage: str | None) -> None:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>")
    connection = open_database(tmp_path / "db")
    preview = prepare_gpx(connection, source)
    saved = save_activity(connection, tmp_path, preview, Modality.XC)
    assert saved.id is not None
    stored = tmp_path / saved.file_path
    if damage == "missing":
        stored.unlink()
    elif damage == "changed":
        stored.write_text("changed")
    if damage:
        with pytest.raises(ActivityFileError):
            load_series(connection, tmp_path, saved.id)
    else:
        series = load_series(connection, tmp_path, saved.id)
        assert series[0][-1].distance_m == pytest.approx(saved.distance_m)
