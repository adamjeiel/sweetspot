# SPDX-License-Identifier: GPL-3.0-only
"""Every theme stays readable, and choosing one redraws the window at once."""

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from sweetspot.services.settings import THEMES, load_settings
from sweetspot.services.startup import start
from sweetspot.ui import theme
from sweetspot.ui.main_window import MainWindow


@pytest.fixture(autouse=True)
def usual_theme() -> Iterator[None]:
    yield
    theme.use("default", False)


def contrast(first: str, second: str) -> float:
    """The WCAG ratio between two colors, from 1 to 21."""

    def light(color: str) -> float:
        channels = QColor(color).getRgbF()[:3]
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    high, low = sorted((light(first), light(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("dark", (False, True))
@pytest.mark.parametrize("name", THEMES)
def test_text_is_readable(name: str, dark: bool) -> None:
    theme.use(name, dark)
    p = theme.now
    assert p.dark == dark
    for background in (p.page, p.surface, p.alt):
        assert contrast(p.text, background) >= 4.5
        assert contrast(p.title, background) >= 4  # titles are large and bold
        assert contrast(p.muted, background) >= 3
    assert contrast(p.on_primary, p.primary) >= 3
    assert contrast(p.on_accent, p.accent) >= 2.8
    assert contrast("white", p.brand) >= 4.5


def test_themes_match_the_settings() -> None:
    assert tuple(theme.THEMES) == THEMES


def test_choice_is_kept_and_applied(application: QApplication, tmp_path: Path) -> None:
    session = start(tmp_path, datetime(2026, 12, 28))
    window = MainWindow(session, tmp_path, date(2026, 12, 28))
    old = window.dashboard
    page = window.settings_page
    page.theme.setCurrentIndex(THEMES.index("gruvbox"))
    page.dark.setChecked(True)
    page.save_appearance()
    application.processEvents()
    saved = load_settings(tmp_path)
    assert (saved.theme, saved.dark_mode) == ("gruvbox", True)
    assert window.dashboard is not old
    assert window.settings_page.theme.currentData() == "gruvbox"
    assert theme.now is theme.THEMES["gruvbox"][1]
    assert theme.now.page in application.styleSheet()
