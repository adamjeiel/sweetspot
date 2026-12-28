# SPDX-License-Identifier: GPL-3.0-only
"""Numbers in both languages."""

from datetime import date

from sweetspot.ui.formatting import duration, full_date, kilometers, number, short_date


def test_separators_follow_the_language() -> None:
    assert number(3840.5, "pt-BR", 1) == "3.840,5"
    assert number(3840.5, "en", 1) == "3,840.5"


def test_missing_values_are_not_zero() -> None:
    assert kilometers(None, "en") == duration(None) == "—"


def test_duration_and_date() -> None:
    assert duration(591_600) == "164h 20m"
    assert short_date(date(2026, 12, 20), "pt-BR") == "20/12"


def test_spanish_writes_numbers_and_dates_like_portuguese() -> None:
    assert number(3840.5, "es", 1) == "3.840,5"
    assert full_date(date(2026, 12, 27), "es") == "27/12/2026"
    assert short_date(date(2026, 12, 27), "es") == "27/12"
