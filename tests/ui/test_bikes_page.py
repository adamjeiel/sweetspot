# SPDX-License-Identifier: GPL-3.0-only
"""A bike is added on screen and chosen for a ride."""

from datetime import UTC, date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow

RIDE = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 12, 23, 12, tzinfo=UTC), 0, Modality.XC, "Ride",
    "", 5400.0, 6000.0, 30_500.0, 800.0, 20.0, 40.0, None, None, None, 1,
)  # fmt: skip


def test_add_a_bike_and_pick_it_for_a_ride(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 26))
    ride = add_activity(session.connection, RIDE)
    window = MainWindow(session, tmp_path, date(2026, 12, 26))
    page = window.bikes_page
    page.texts["name"].setText("Gravel")
    page.save()
    assert page.picker.currentText().startswith("Gravel")
    page.task_title.setText("Corrente")
    page.task_km.setValue(200)
    page.add_task()
    assert "faltam 200 km" in page.task_rows[0]
    window.open_details(ride.id or 0)
    picker = window.details_page.bike_picker
    assert picker is not None
    picker.setCurrentIndex(1)
    picker.activated.emit(1)
    application.processEvents()
    assert list_activities(session.connection)[0].bike_id == page.shown.id
