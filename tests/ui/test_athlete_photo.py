# SPDX-License-Identifier: GPL-3.0-only
"""The photo is shrunk, saved in the settings, shown on top and can be removed."""

import base64
from datetime import date, datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui import dialogs
from sweetspot.ui.main_window import MainWindow


def open_window(tmp_path: Path) -> MainWindow:
    session = start(tmp_path, datetime(2026, 12, 26))
    return MainWindow(session, tmp_path, date(2026, 12, 26))


def test_choose_then_remove(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "me.png"
    picture = QImage(600, 400, QImage.Format.Format_RGB32)
    picture.fill(QColor("red"))
    assert picture.save(str(source))
    original = source.read_bytes()
    window = open_window(tmp_path)
    page = window.settings_page
    page.name.setText("typing")
    monkeypatch.setattr(dialogs, "ask_photo", lambda *_: source)
    page.choose_photo()
    stored = QImage.fromData(base64.b64decode(load_settings(tmp_path).athlete_photo))
    assert (stored.width(), stored.height()) == (256, 256)
    assert page.name.text() == "typing"
    assert source.read_bytes() == original
    shown = window.header.photo.icon().pixmap(36, 36).toImage()
    assert shown.pixelColor(shown.width() // 2, shown.height() // 2) == QColor("red")
    page.remove_photo()
    assert load_settings(tmp_path).athlete_photo == ""


def test_bad_file_changes_nothing(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "broken.png"
    source.write_bytes(b"not a picture")
    page = open_window(tmp_path).settings_page
    monkeypatch.setattr(dialogs, "ask_photo", lambda *_: source)
    page.choose_photo()
    assert load_settings(tmp_path).athlete_photo == ""
    assert "PNG" in page.message.text()


def test_clicking_the_photo_opens_settings(application: QApplication, tmp_path: Path) -> None:
    window = open_window(tmp_path)
    window.header.photo.click()
    assert window.stack.currentWidget() is window.settings_page
