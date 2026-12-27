# SPDX-License-Identifier: GPL-3.0-only
"""Prove that a packaged app has all it needs, without touching user data."""

import tempfile
import traceback
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import release_log, start
from sweetspot.ui.main_window import MainWindow

# A packaged Windows app has no console, so failures go to this file.
ERROR_FILE = Path("smoke-error.txt")


def _ride() -> str:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><ele>{i}</ele>'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    return f"<gpx><trk><type>cycling</type><trkseg>{points}</trkseg></trk></gpx>"


def _exercise(application: QApplication, folder: Path) -> None:
    """Import one ride and draw it, which needs every bundled file and library."""
    source = folder / "ride.gpx"
    source.write_text(_ride(), encoding="utf-8")
    session = start(folder / "data", datetime.now())
    try:
        library = Path(session.settings.library_folder)
        preview = prepare_gpx(session.connection, source)
        saved = save_activity(session.connection, library, preview, Modality.ROAD)
        window = MainWindow(session, folder / "data", datetime.now().date())
        window.show()
        window.open_details(saved.id or 0)
        application.processEvents()
        if not window.details_page.charts or window.sidebar.logo.pixmap().isNull():
            raise RuntimeError("Charts or images are missing from the package")
        window.close()
    finally:
        session.connection.close()


def run_smoke_test(application: QApplication) -> int:
    """Return 0 when the app can import and show a ride."""
    with tempfile.TemporaryDirectory() as folder:
        try:
            _exercise(application, Path(folder))
        except Exception:
            ERROR_FILE.write_text(traceback.format_exc(), encoding="utf-8")
            return 1
        finally:
            release_log()
    return 0
