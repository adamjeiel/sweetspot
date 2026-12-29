# SPDX-License-Identifier: GPL-3.0-only
"""The chat asks before sending, shows the answer and recovers from a failure."""

import json
import time
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.integrations import gemini
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import start
from sweetspot.ui import dialogs
from sweetspot.ui.assistant_page import answer_html
from sweetspot.ui.main_window import MainWindow

NOW = datetime(2026, 1, 10)


def window_with_one_ride(tmp_path: Path) -> MainWindow:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><name>Ride</name><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path / "data", NOW)
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    save_activity(session.connection, library, preview, Modality.XC)
    return MainWindow(session, tmp_path / "data", NOW.date())


def wait(application: QApplication, window: MainWindow) -> None:
    until = time.monotonic() + 5
    while window.chat.waiting and time.monotonic() < until:
        application.processEvents()
        time.sleep(0.01)
    assert not window.chat.waiting


def test_nothing_leaves_without_a_key_and_a_yes(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent: list[bytes] = []
    answers = [False, True]

    def post(url: str, headers: dict[str, str], body: bytes) -> tuple[int, bytes]:
        sent.append(body)
        content = {"candidates": [{"content": {"parts": [{"text": "**Nice** ride"}]}}]}
        return 200, json.dumps(content).encode()

    monkeypatch.setattr(gemini, "post", post)
    monkeypatch.setattr(dialogs, "confirm", lambda *_: answers.pop(0))
    window = window_with_one_ride(tmp_path)
    page = window.assistant_page
    assert not page.send_button.isEnabled()
    page.key.setText("my-key")
    page.save_key()
    assert page.send_button.isEnabled() and not page.key.text()
    page.question.setPlainText("How was it?")
    page.send()  # the user says no
    assert sent == [] and page.question.toPlainText() == "How was it?"
    page.send()
    wait(application, window)
    assert window.chat.turns == [("user", "How was it?"), ("model", "**Nice** ride")]
    assert len(page.bubbles) == 2
    page.question.setPlainText("And more?")
    page.send()  # same data: no new question
    wait(application, window)
    assert len(sent) == 2 and answers == []


def test_failed_question_comes_back(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gemini, "post", lambda *_: (429, b""))
    monkeypatch.setattr(dialogs, "confirm", lambda *_: True)
    window = window_with_one_ride(tmp_path)
    page = window.assistant_page
    page.key.setText("my-key")
    page.save_key()
    page.question.setPlainText("How was it?")
    page.send()
    wait(application, window)
    assert window.chat.turns == []
    assert page.question.toPlainText() == "How was it?"
    assert page.status.text()


def test_ride_button_chooses_that_ride(application: QApplication, tmp_path: Path) -> None:
    window = window_with_one_ride(tmp_path)
    ride = window.assistant_page.ride.itemData(1)
    window.ask_about(ride)
    assert window.chat.selection.activity_id == ride
    assert window.stack.currentWidget() is window.assistant_page


def test_answer_cannot_load_pictures_or_html(application: QApplication) -> None:
    shown = answer_html('![x](/etc/hostname) <img src="file:///x"> **bold**')
    assert "<img" not in shown and "bold" in shown
