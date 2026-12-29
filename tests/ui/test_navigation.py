# SPDX-License-Identifier: GPL-3.0-only
"""Five tabs on top, the rest in the sidebar, and a way back from a ride."""

from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication

from sweetspot.services.startup import start
from sweetspot.ui.header import PAGES
from sweetspot.ui.main_window import MainWindow

NOW = datetime(2026, 1, 10)


def make_window(tmp_path: Path) -> MainWindow:
    return MainWindow(start(tmp_path, NOW), tmp_path, NOW.date())


def test_five_tabs_and_three_menu_entries(application: QApplication, tmp_path: Path) -> None:
    window = make_window(tmp_path)
    shown = [PAGES[i] for i in range(len(PAGES)) if not window.buttons.button(i).isHidden()]
    assert shown == ["dashboard", "library", "bikes", "workouts", "profile"]
    for name, entry in window.sidebar.menu.items():
        entry.click()
        entry.click()
        assert PAGES[window.stack.currentIndex()] == name
        assert entry.isChecked()
        assert window.buttons.checkedButton().isHidden() or window.buttons.checkedId() < 0


def test_back_returns_to_where_the_ride_was_opened(
    application: QApplication, tmp_path: Path
) -> None:
    window = make_window(tmp_path)
    for origin in ("library", "notebook"):
        window.show_page(PAGES.index(origin))
        window.open_details(1)
        if origin == "library":
            assert window.buttons.checkedId() == PAGES.index("library")
        window.details_page.back.click()
        assert PAGES[window.stack.currentIndex()] == origin
