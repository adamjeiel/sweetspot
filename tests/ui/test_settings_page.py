# SPDX-License-Identifier: GPL-3.0-only
"""Profile, folder, backup, restore and leftovers from the screen."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui import dialogs, recovery_prompt
from sweetspot.ui.main_window import MainWindow

RIDE = Activity(
    None, "abc", "2026/2026-01-01_120000_0123abcd.gpx", "gpx",
    datetime(2026, 1, 1, 12, tzinfo=UTC), 0, Modality.XC, "Ride", "", 60.0, 60.0, 100.0, None,
    6.0, 8.0, None, None, None, 1,
)  # fmt: skip


def open_window(tmp_path: Path) -> MainWindow:
    session = start(tmp_path, datetime(2026, 12, 26))
    return MainWindow(session, tmp_path, datetime(2026, 12, 26).date())


def test_saves_the_profile(application: QApplication, tmp_path: Path) -> None:
    page = open_window(tmp_path).settings_page
    page.name.setText("Ana")
    page.language.setCurrentIndex(1)
    page.save_profile()
    saved = load_settings(tmp_path)
    assert (saved.athlete_name, saved.language) == ("Ana", "en")
    assert "abrir o app" in page.message.text()


def test_new_folder_is_used_by_every_page(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = open_window(tmp_path)
    monkeypatch.setattr(dialogs, "ask_folder", lambda *_: tmp_path / "rides")
    window.settings_page.change_folder()
    assert window.library_page.library == window.import_page.library == tmp_path / "rides"


def test_backup_then_restore(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = open_window(tmp_path / "data")
    connection = window.session.connection
    add_activity(connection, RIDE)
    copy = tmp_path / "copy.zip"
    monkeypatch.setattr(dialogs, "ask_backup_to_save", lambda *_: copy)
    monkeypatch.setattr(dialogs, "ask_backup_to_open", lambda *_: copy)
    monkeypatch.setattr(dialogs, "confirm", lambda *_: True)
    page = window.settings_page
    page.make_backup()
    assert "1 arquivo(s)" in page.message.text()  # the ride file does not exist
    connection.execute("DELETE FROM activity")
    connection.commit()
    page.restore()
    assert len(list_activities(connection)) == 1
    assert window.dashboard.cards["count"].value.text() == "1"


def test_moves_leftovers_only_after_confirmation(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = open_window(tmp_path)
    leftover = Path(window.session.settings.library_folder) / RIDE.file_path
    leftover.parent.mkdir(parents=True)
    leftover.write_text("x")
    monkeypatch.setattr(dialogs, "confirm", lambda *_: False)
    window.settings_page.clean_orphans()
    assert leftover.exists()
    monkeypatch.setattr(dialogs, "confirm", lambda *_: True)
    window.settings_page.clean_orphans()
    assert not leftover.exists()


def test_damaged_database_can_be_restored(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = open_window(tmp_path / "data")
    monkeypatch.setattr(dialogs, "ask_backup_to_save", lambda *_: tmp_path / "copy.zip")
    window.settings_page.make_backup()
    window.session.connection.close()
    (tmp_path / "data" / "library.db").write_bytes(b"garbage" * 100)
    monkeypatch.setattr(dialogs, "ask_backup_to_open", lambda *_: tmp_path / "copy.zip")
    monkeypatch.setattr(dialogs, "confirm", lambda *_: True)
    assert recovery_prompt.offer_restore(tmp_path / "data", datetime(2026, 12, 26))
    start(tmp_path / "data", datetime(2026, 12, 26))
