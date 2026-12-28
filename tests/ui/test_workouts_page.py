# SPDX-License-Identifier: GPL-3.0-only
"""A template becomes a personal workout and can be exported."""

from datetime import date, datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from sweetspot.services.startup import start
from sweetspot.ui import dialogs
from sweetspot.ui.main_window import MainWindow


def test_template_to_personal_workout(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow(start(tmp_path, datetime(2026, 12, 26)), tmp_path, date(2026, 12, 26))
    window.profile_page.ftp.setValue(200)
    window.profile_page.save()
    page = window.workouts_page
    assert "@ 180 W" in page.summary.text()
    page.save()
    assert page.current is not None
    page.rows[1].work_pct.setValue(95)
    assert "@ 190 W" in page.summary.text()
    page.save()
    monkeypatch.setattr(dialogs, "ask_workout_to_save", lambda *_: tmp_path / "w.zwo")
    page.export()
    assert b'OnPower="0.95"' in (tmp_path / "w.zwo").read_bytes()
