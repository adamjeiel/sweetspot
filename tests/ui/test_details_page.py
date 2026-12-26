# SPDX-License-Identifier: GPL-3.0-only
"""Opening an activity shows what its file has, and nothing else."""

from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow


def window_with_one_ride(tmp_path: Path) -> tuple[MainWindow, Path]:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><ele>{i}</ele>'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><name>Ride</name><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path / "data", datetime(2026, 1, 10))
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    saved = save_activity(session.connection, library, preview, Modality.XC)
    window = MainWindow(session, tmp_path / "data", datetime(2026, 1, 10).date())
    return window, library / saved.file_path


def test_opens_from_the_library(application: QApplication, tmp_path: Path) -> None:
    window, _ = window_with_one_ride(tmp_path)
    window.library_page.table.selectRow(0)
    window.library_page.open_button.click()
    page = window.details_page
    assert window.stack.currentWidget() is page
    assert page.title.text() == "Ride"
    assert page.charts == ["track", "altitude", "speed"]  # no heart rate in the file
    assert "avg_heart_rate" not in page.cards


def test_missing_file_keeps_the_numbers(application: QApplication, tmp_path: Path) -> None:
    window, stored = window_with_one_ride(tmp_path)
    stored.unlink()
    window.open_details(window.library_page.activities[0].id or 0)
    assert window.details_page.charts == []
    assert "distance" in window.details_page.cards


def test_deleted_activity_clears_the_page(application: QApplication, tmp_path: Path) -> None:
    window, _ = window_with_one_ride(tmp_path)
    page = window.library_page
    window.open_details(page.activities[0].id or 0)
    page.confirm_delete = lambda _: True  # type: ignore[method-assign]
    page.move_to_trash = lambda _: True
    page.table.selectRow(0)
    page.delete_selected()
    assert window.details_page.activity_id is None
    assert window.details_page.cards == {}
