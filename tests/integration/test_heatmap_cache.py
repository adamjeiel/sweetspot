# SPDX-License-Identifier: GPL-3.0-only
"""Route copies are made from the stored files and removed with the activity."""

from datetime import datetime
from pathlib import Path

from sweetspot.core.activity import Modality
from sweetspot.services.heatmap import load_heatmap
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import start


def test_cache_follows_the_activities(tmp_path: Path) -> None:
    points = "".join(
        f'<trkpt lat="-23.5" lon="{-46.6 + i / 2000}">'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>", encoding="utf-8")
    data, library = tmp_path / "data", tmp_path / "library"
    session = start(data, datetime(2026, 1, 10))
    saved = save_activity(
        session.connection, library, prepare_gpx(session.connection, source), Modality.XC
    )
    session.connection.close()

    heat = load_heatmap(data, library, [saved])
    assert heat is not None and heat.routes == 1
    copy = data / "routes" / f"{saved.file_hash}.json"
    assert copy.is_file()
    (library / saved.file_path).unlink()
    assert load_heatmap(data, library, [saved]) == heat  # the copy is enough
    assert load_heatmap(data, library, []) is None
    assert not copy.exists()
