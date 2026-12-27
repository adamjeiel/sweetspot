# SPDX-License-Identifier: GPL-3.0-only
"""First use saves the choices; import waits for the user to decide."""

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox

from sweetspot.database.activities import list_activities
from sweetspot.i18n.translator import set_language
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import Session, start
from sweetspot.ui.import_page import FILE, MODALITY, STATUS
from sweetspot.ui.main_window import MainWindow
from sweetspot.ui.setup_dialog import SetupDialog

NOW = datetime(2026, 1, 10)


@pytest.fixture(autouse=True)
def restore_language() -> Iterator[None]:
    yield
    set_language("pt-BR")


def gpx(tmp_path: Path, name: str, day: int, step_s: int = 1) -> Path:
    """Points 11 m apart; a large step makes it look like an indoor test."""
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}">'
        f"<time>2026-01-{day:02d}T10:{i * step_s // 60:02d}:{i * step_s % 60:02d}Z</time></trkpt>"
        for i in range(30)
    )
    path = tmp_path / name
    path.write_text(
        f"<gpx><trk><name>{name}</name><type>cycling</type><trkseg>{points}</trkseg></trk></gpx>"
    )
    return path


def open_window(tmp_path: Path) -> tuple[Session, MainWindow]:
    session = start(tmp_path, NOW)
    return session, MainWindow(session, tmp_path, NOW.date())


def test_first_use_saves_the_answers(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, NOW)
    dialog = SetupDialog(session.connection, tmp_path, session.settings)
    dialog.language.setCurrentIndex(1)
    assert dialog.windowTitle() == "Welcome to Sweetspot"
    dialog.name.setText(" Ana ")
    dialog.folder.setText(str(tmp_path / "rides"))
    dialog.save()
    saved = load_settings(tmp_path)
    assert saved == dialog.settings
    assert (saved.language, saved.athlete_name) == ("en", "Ana")
    assert saved.library_folder == str(tmp_path / "rides")


def test_import_needs_a_mark_and_a_modality(application: QApplication, tmp_path: Path) -> None:
    session, window = open_window(tmp_path)
    page = window.import_page
    (tmp_path / "bad.gpx").write_text("not xml")
    page.load([gpx(tmp_path, "a.gpx", 1), gpx(tmp_path, "slow.gpx", 2, 20), tmp_path / "bad.gpx"])
    marks = [page.table.item(row, FILE).checkState() for row in range(2)]
    assert marks == [Qt.CheckState.Checked, Qt.CheckState.Unchecked]
    assert not page.save_button.isEnabled()
    assert page.table.cellWidget(2, MODALITY) is None
    page.for_all.setCurrentIndex(3)
    assert page.save_button.isEnabled()
    page.save()
    assert [a.title for a in list_activities(session.connection)] == ["a.gpx"]
    assert page.table.item(0, STATUS).text() == "Importado"
    assert not page.save_button.isEnabled()
    assert window.dashboard.metrics["activities"].value.text() == "1"


def test_each_row_can_have_its_own_modality(application: QApplication, tmp_path: Path) -> None:
    session, window = open_window(tmp_path)
    page = window.import_page
    page.load([gpx(tmp_path, "a.gpx", 1), gpx(tmp_path, "b.gpx", 2)])
    for row, choice in enumerate((1, 2)):
        box = page.table.cellWidget(row, MODALITY)
        assert isinstance(box, QComboBox)
        box.setCurrentIndex(choice)
    page.save()
    assert {a.modality for a in list_activities(session.connection)} == {"road", "gravel"}
