# SPDX-License-Identifier: GPL-3.0-only
"""The details page is only rebuilt when what it shows changes."""

from datetime import date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.services.edit_activity import edit_activity
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow


def test_rebuilds_only_after_a_change(application: QApplication, tmp_path: Path) -> None:
    points = "".join(
        f'<trkpt lat="-23.5" lon="{-46.6 + i / 2000}">'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>", encoding="utf-8")
    session = start(tmp_path / "data", datetime(2026, 1, 10))
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    ride = save_activity(session.connection, library, preview, Modality.XC).id or 0
    window = MainWindow(session, tmp_path / "data", date(2026, 1, 10))
    window.open_details(ride)
    page = window.details_page
    first = page.widget()

    window.refresh()
    assert page.widget() is first
    edit_activity(session.connection, ride, "New name", "", Modality.XC)
    window.refresh()
    assert page.widget() is not first and page.title.text() == "New name"
