# SPDX-License-Identifier: GPL-3.0-only
"""Pointing at a square tells which day it is."""

from datetime import date

from PySide6.QtWidgets import QApplication

from sweetspot.core.consistency import Day
from sweetspot.ui.consistency_card import ConsistencyCard


def test_square_describes_its_day(application: QApplication) -> None:
    card = ConsistencyCard("pt-BR")
    card.show_days([Day(date(2026, 12, 20), 1, 3600, 25_000), Day(date(2026, 12, 21), 0, 0, 0)])
    squares = card.squares
    first = squares.day_at(squares.square(0).center())
    assert first is not None
    assert squares.describe(first) == "20/12/2026 · 25,0 km · 1h 00m"
    second = squares.day_at(squares.square(1).center())
    assert second is not None and "sem pedal" in squares.describe(second)
    assert squares.day_at(squares.square(2).center()) is None
