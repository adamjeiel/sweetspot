# SPDX-License-Identifier: GPL-3.0-only
"""Only local GPX files can be dropped, and dropping lists them for review."""

from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtWidgets import QApplication

from sweetspot.services.startup import start
from sweetspot.ui.drop_zone import gpx_paths
from sweetspot.ui.main_window import MainWindow


def test_keeps_only_local_gpx(application: QApplication, tmp_path: Path) -> None:
    data = QMimeData()
    ride = tmp_path / "a.GPX"
    data.setUrls(
        [
            QUrl.fromLocalFile(str(ride)),
            QUrl.fromLocalFile(str(tmp_path / "b.jpg")),
            QUrl("https://example.com/c.gpx"),
        ]
    )
    assert gpx_paths(data) == [ride]


def test_dropped_files_are_listed(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    page = MainWindow(session, tmp_path, date(2026, 12, 26)).import_page
    bad = tmp_path / "bad.gpx"
    bad.write_text("not xml")
    assert page.review.isHidden()
    page.zone.dropped.emit([bad])
    assert page.table.rowCount() == 1
    assert not page.review.isHidden()
