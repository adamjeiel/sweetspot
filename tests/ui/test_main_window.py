# SPDX-License-Identifier: GPL-3.0-only
"""The dashboard shows the library and navigation changes pages."""

from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow

TODAY = date(2026, 12, 26)
RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 12, 23, 12, tzinfo=UTC), 0, Modality.XC, "Ride",
    "", 5400.0, 6000.0, 30_500.0, 800.0, 20.0, 40.0, None, None, None, 1,
)  # fmt: skip


def test_empty_library(application: QApplication, tmp_path: Path) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, TODAY)
    assert window.dashboard.metrics["distance"].value.text() == "0,0 km"
    assert window.dashboard.stats.cards["zone"].value.text() == "—"
    assert not window.dashboard.empty.isHidden()


def test_shows_totals_and_changes_period(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    ride = replace(RIDE, climbing_time_s=600.0, hr_seconds={150: 100.0, 190: 20.0})
    add_activity(session.connection, ride)
    window = MainWindow(session, tmp_path, TODAY)
    page = window.dashboard
    page.periods.button(0).click()
    assert page.metrics["distance"].value.text() == "30,5 km"
    assert page.metrics["time"].value.text() == "1h 30m"
    assert page.metrics["elevation"].value.text() == "800 m"
    assert page.metrics["activities"].value.text() == "1"
    assert page.stats.cards["climbing"].value.text() == "0h 10m"
    assert page.stats.cards["power"].value.text() == "—"
    assert page.stats.cards["zone"].value.text() == "Z3"
    assert page.modalities.bars[Modality.XC].bar.value() == 1000
    assert len(page.volume.bars) == 7
    page.periods.button(2).click()
    assert len(page.volume.bars) == 12
    window.buttons.button(1).click()
    assert window.stack.currentWidget() is window.library_page


def test_typed_maximum_heart_rate_changes_the_zone(
    application: QApplication, tmp_path: Path
) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    add_activity(session.connection, replace(RIDE, hr_seconds={150: 100.0}))
    window = MainWindow(session, tmp_path, TODAY)
    zone = window.dashboard.stats.cards["zone"].value
    assert zone.text() == "Z5"  # estimated maximum is 150
    window.settings_page.max_hr.setValue(200)
    window.settings_page.save_heart_rate()
    assert zone.text() == "Z3"
    assert load_settings(tmp_path).max_heart_rate_bpm == 200
