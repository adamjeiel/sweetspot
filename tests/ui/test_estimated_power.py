# SPDX-License-Identifier: GPL-3.0-only
"""Details asks for the weight first, then shows an estimate labeled as one."""

from datetime import date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication, QLabel

from sweetspot.core.activity import Modality
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow

POINT = (
    '<trkpt lat="{lat}" lon="0"><ele>{ele}</ele>'
    "<time>2026-01-01T10:{minute:02d}:{second:02d}Z</time></trkpt>"
)


def test_weight_then_estimate(application: QApplication, tmp_path: Path) -> None:
    points = "".join(
        POINT.format(lat=i * 0.0003, ele=100 + i, minute=i * 5 // 60, second=i * 5 % 60)
        for i in range(40)
    )
    source = tmp_path / "ride.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path, datetime(2026, 12, 26))
    preview = prepare_gpx(session.connection, source)
    library = Path(session.settings.library_folder)
    ride = save_activity(session.connection, library, preview, Modality.ROAD)
    window = MainWindow(session, tmp_path, date(2026, 12, 26))
    window.open_details(ride.id or 0)
    page = window.details_page

    def texts() -> str:
        return " ".join(item.text() for item in page.widget().findChildren(QLabel))

    assert "Informe seu peso" in texts()
    window.profile_page.weight.setValue(75)
    window.profile_page.ftp.setValue(200)
    window.profile_page.save()
    assert page.cards["est_power"].value.text().startswith("~")
    assert "est_power" in page.charts
    assert len(page.power_zones) == 7
