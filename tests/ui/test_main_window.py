# SPDX-License-Identifier: GPL-3.0-only
"""The dashboard shows the library and navigation changes pages."""

from datetime import UTC, date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow

TODAY = date(2026, 12, 26)
RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 12, 23, 12, tzinfo=UTC), 0, Modality.XC, "Ride",
    "", 5400.0, 6000.0, 30_500.0, 800.0, 20.0, 40.0, None, None, None, 1,
)  # fmt: skip


def test_empty_library(application: QApplication, tmp_path: Path) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, TODAY)
    assert window.dashboard.cards["year"].value.text() == "0,0 km"
    assert not window.dashboard.empty.isHidden()


def test_shows_totals_and_changes_page(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    add_activity(session.connection, RIDE)
    window = MainWindow(session, tmp_path, TODAY)
    cards = window.dashboard.cards
    assert cards["week"].value.text() == "30,5 km"
    assert cards["time"].value.text() == "1h 30m"
    assert cards["elevation"].value.text() == "800 m"
    assert window.dashboard.bars[Modality.XC].bar.value() == 1000
    window.buttons.button(1).click()
    assert window.stack.currentIndex() == 1
