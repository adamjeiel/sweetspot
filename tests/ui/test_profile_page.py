# SPDX-License-Identifier: GPL-3.0-only
"""The profile is saved whole, drives the dashboard and survives other saves."""

from datetime import date, datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui.main_window import MainWindow


def open_window(tmp_path: Path) -> MainWindow:
    session = start(tmp_path, datetime(2026, 12, 26))
    return MainWindow(session, tmp_path, date(2026, 12, 26))


def test_profile_is_saved_and_applied(application: QApplication, tmp_path: Path) -> None:
    window = open_window(tmp_path)
    page = window.profile_page
    page.name.setText("Ana")
    page.weight.setValue(72.5)
    page.height_box.setValue(175)
    page.ftp.setValue(200)
    page.metric_boxes["power"].setChecked(False)
    page.save()
    saved = load_settings(tmp_path)
    assert (saved.athlete_name, saved.weight_kg, saved.height_cm, saved.ftp_w) == (
        "Ana", 72.5, 175, 200,
    )  # fmt: skip
    assert saved.hidden_metrics == ("power",)
    assert window.dashboard.stats.cards["power"].isHidden()
    assert "Z2: 111 a 150 W" in page.power_list.text()


def test_saving_the_language_keeps_the_profile(application: QApplication, tmp_path: Path) -> None:
    window = open_window(tmp_path)
    window.profile_page.weight.setValue(80)
    window.profile_page.save()
    window.settings_page.language.setCurrentIndex(1)
    window.settings_page.save_language()
    assert load_settings(tmp_path).weight_kg == 80


def test_zone_limits_must_go_up(application: QApplication, tmp_path: Path) -> None:
    page = open_window(tmp_path).profile_page
    page.hr_boxes[1].setValue(50)
    page.save()
    assert page.settings.hr_zone_limits == (60, 70, 80, 90)
    assert "maior que o anterior" in page.message.text()
