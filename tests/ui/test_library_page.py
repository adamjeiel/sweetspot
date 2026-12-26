# SPDX-License-Identifier: GPL-3.0-only
"""Searching, editing and deleting from the library screen."""

from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from sweetspot.core.activity import Activity, Modality
from sweetspot.database.activities import add_activity, list_activities
from sweetspot.services.startup import start
from sweetspot.ui.edit_dialog import EditDialog
from sweetspot.ui.main_window import MainWindow

RIDE = Activity(
    None, "a", "a.gpx", "gpx", datetime(2026, 3, 1, 12, tzinfo=UTC), 0, Modality.XC,
    "Trilha São João", "lama", 3600.0, 3600.0, 20_000.0, 500.0, 20.0, 40.0, None, None, None, 1,
)  # fmt: skip
ROAD = Activity(
    None, "b", "b.gpx", "gpx", datetime(2026, 5, 1, 12, tzinfo=UTC), 0, Modality.ROAD,
    "Treino", "", 3600.0, 3600.0, 30_000.0, None, 30.0, 50.0, None, None, None, 1,
)  # fmt: skip


def window_with_rides(tmp_path: Path) -> MainWindow:
    session = start(tmp_path, datetime(2026, 12, 26))
    add_activity(session.connection, RIDE)
    add_activity(session.connection, ROAD)
    return MainWindow(session, tmp_path, date(2026, 12, 26))


def test_lists_and_filters(application: QApplication, tmp_path: Path) -> None:
    page = window_with_rides(tmp_path).library_page
    assert [page.table.item(row, 1).text() for row in range(2)] == ["Treino", "Trilha São João"]
    assert not page.edit_button.isEnabled()
    page.bar.text.setText("sao")
    assert page.table.rowCount() == 1
    page.bar.text.clear()
    page.bar.modality.setCurrentIndex(1)
    assert [a.title for a in page.activities] == ["Treino"]
    page.bar.modality.setCurrentIndex(0)
    page.bar.last_day.enabled.setChecked(True)
    page.bar.first_day.enabled.setChecked(True)
    page.bar.first_day.edit.setDate(page.bar.first_day.edit.date().addMonths(3))
    assert [a.title for a in page.activities] == ["Treino"]


def test_edit_keeps_the_dialog_until_the_title_is_valid(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = window_with_rides(tmp_path)
    page = window.library_page
    titles = iter(["  ", "Novo"])
    warnings: list[str] = []

    def fill(dialog: EditDialog) -> QDialog.DialogCode:
        dialog.title_field.setText(next(titles))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(EditDialog, "exec", fill)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    page.table.selectRow(0)
    page.edit_selected()
    assert len(warnings) == 1
    assert page.table.item(0, 1).text() == "Novo"


@pytest.mark.parametrize(("confirmed", "left"), [(False, 2), (True, 1)])
def test_delete_asks_first(
    application: QApplication, tmp_path: Path, confirmed: bool, left: int
) -> None:
    window = window_with_rides(tmp_path)
    page = window.library_page
    page.confirm_delete = lambda _: confirmed  # type: ignore[method-assign]
    page.move_to_trash = lambda _: True
    page.table.selectRow(0)
    page.delete_selected()
    assert len(list_activities(window.session.connection)) == left
    assert window.dashboard.cards["count"].value.text() == str(left)
