# SPDX-License-Identifier: GPL-3.0-only
"""The advanced mode is a switch that opens the analysis; "+" opens the import."""

from datetime import date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui.header import PAGES
from sweetspot.ui.main_window import MainWindow

POINT = (
    '<trkpt lat="{lat}" lon="0"><ele>100</ele><time>2026-12-23T10:{m:02d}:{s:02d}Z</time>'
    "<extensions><power>200</power></extensions></trkpt>"
)


def test_open_from_dashboard(application: QApplication, tmp_path: Path) -> None:
    points = "".join(POINT.format(lat=i * 0.0003, m=i * 5 // 60, s=i * 5 % 60) for i in range(121))
    source = tmp_path / "ride.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path, datetime(2026, 12, 26))
    preview = prepare_gpx(session.connection, source)
    library = Path(session.settings.library_folder)
    save_activity(session.connection, library, preview, Modality.ROAD)
    window = MainWindow(session, tmp_path, date(2026, 12, 26))
    window.profile_page.ftp.setValue(200)
    window.profile_page.save()
    window.dashboard.advanced.click()
    assert window.settings.advanced_mode and load_settings(tmp_path).advanced_mode
    window.dashboard.analysis.click()
    page = window.performance_page
    assert window.stack.currentWidget() is page
    assert page.rides.item(0, 2).text() == "200 W"
    assert page.rides.item(0, 3).text() == "1,00"
    assert page.bests.item(2, 1).text() == "200 W"  # 5 minutes
    assert round(page.chart.bars[-1][1] or 0, 2) == 16.67  # ten minutes at the FTP
    window.buttons.button(0).click()
    assert window.stack.currentWidget() is window.dashboard
    window.open_details(page.ride_ids[0])
    cards = window.details_page.cards
    assert cards["np"].value.text() == "200"
    assert cards["intensity"].value.text() == "1,00"
    assert cards["load"].value.text() == "17"
    window.buttons.button(0).click()
    window.dashboard.advanced.click()
    assert not load_settings(tmp_path).advanced_mode
    assert "np" not in window.details_page.cards
    assert window.dashboard.analysis.isHidden()
    assert window.buttons.button(PAGES.index("import")).isHidden()
    window.dashboard.add.click()
    assert window.stack.currentWidget() is window.import_page
    assert window.buttons.checkedId() == 0
