# SPDX-License-Identifier: GPL-3.0-only
"""Numbers, dates and durations as each language writes them. No Qt here."""

from datetime import date

MISSING = "—"


def number(value: float | None, language: str, decimals: int = 0) -> str:
    """3840.5 is '3.840,5' in pt-BR and '3,840.5' in English."""
    if value is None:
        return MISSING
    text = f"{value:,.{decimals}f}"
    if language == "pt-BR":
        return text.translate(str.maketrans(",.", ".,"))
    return text


def kilometers(meters: float | None, language: str) -> str:
    return number(None if meters is None else meters / 1000, language, 1)


def duration(seconds: float | None) -> str:
    """Hours and minutes, as in '164h 20m'."""
    if seconds is None:
        return MISSING
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours}h {minutes:02d}m"


def short_date(day: date, language: str) -> str:
    return f"{day:%d/%m}" if language == "pt-BR" else f"{day:%b %d}"


def full_date(day: date, language: str) -> str:
    return f"{day:%d/%m/%Y}" if language == "pt-BR" else day.isoformat()
