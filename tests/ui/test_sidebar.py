# SPDX-License-Identifier: GPL-3.0-only
"""Favorite rides are kept in the sidebar and open from it."""

from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity, get_activity
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow

RIDE = Activity(
    None, "abc", "2026/a.gpx", "gpx", datetime(2026, 12, 20, 12, tzinfo=UTC), 0,
    Modality.GRAVEL, "Climb & descent", "", 60.0, 60.0, 30500.0, None, 6.0, 8.0, None, None,
    None, 2,
)  # fmt: skip


def test_empty_library(application: QApplication, tmp_path: Path) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, date(2026, 12, 26))
    assert window.sidebar.favorites == []
    assert not window.sidebar.no_favorites.isHidden()
    assert not window.header.mark.pixmap().isNull()


def test_star_in_details_adds_and_removes(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    saved = add_activity(session.connection, replace(RIDE))
    assert saved.id is not None
    window = MainWindow(session, tmp_path, date(2026, 12, 26))
    window.open_details(saved.id)
    window.details_page.favorite.click()
    application.processEvents()
    assert get_activity(session.connection, saved.id).favorite
    [button] = window.sidebar.favorites
    assert "Climb && descent" in button.text() and "30,5 km" in button.text()
    window.show_page(0)
    button.click()
    assert window.stack.currentWidget() is window.details_page
    window.details_page.favorite.click()
    application.processEvents()
    assert window.sidebar.favorites == []
