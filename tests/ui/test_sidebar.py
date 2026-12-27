# SPDX-License-Identifier: GPL-3.0-only
"""The sidebar shows the athlete and last ride, and its buttons act on them."""

from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity
from sweetspot.services.startup import start
from sweetspot.ui import dialogs
from sweetspot.ui.main_window import MainWindow

RIDE = Activity(
    None, "abc", "2026/a.gpx", "gpx", datetime(2026, 12, 20, 12, tzinfo=UTC), 0,
    Modality.GRAVEL, "Ride", "", 60.0, 60.0, 30500.0, None, 6.0, 8.0, None, None, None, 2,
)  # fmt: skip


def test_empty_library(application: QApplication, tmp_path: Path) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, date(2026, 12, 26))
    sidebar = window.sidebar
    assert sidebar.logo.pixmap() and not sidebar.logo.pixmap().isNull()
    assert sidebar.last_ride.value.text() == "—"
    assert sidebar.last_ride.button is not None and sidebar.last_ride.button.isHidden()


def test_shows_and_opens_the_newest_ride(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    add_activity(session.connection, replace(RIDE, hr_seconds={180: 60.0}))
    older = replace(
        RIDE,
        file_hash="old",
        file_path="2026/b.gpx",
        start_time_utc=datetime(2026, 1, 1, tzinfo=UTC),
    )
    add_activity(session.connection, older)
    window = MainWindow(session, tmp_path, date(2026, 12, 26))
    sidebar = window.sidebar
    assert sidebar.last_ride.value.text() == "30,5 km"
    assert sidebar.last_ride.note.text() == "20/12/2026 · Gravel"
    assert "180" in sidebar.athlete.note.text()
    assert sidebar.last_ride.button is not None
    sidebar.last_ride.button.click()
    assert window.stack.currentWidget() is window.details_page


def test_quick_backup(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, date(2026, 12, 26))
    destination = tmp_path / "copy.zip"
    monkeypatch.setattr(dialogs, "ask_backup_to_save", lambda *_: destination)
    assert window.sidebar.backup.button is not None
    window.sidebar.backup.button.click()
    assert destination.is_file()
    assert window.stack.currentWidget() is window.settings_page
