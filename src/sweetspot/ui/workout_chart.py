# SPDX-License-Identifier: GPL-3.0-only
"""The workout drawn as blocks: width is time, height is the share of the FTP."""

from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from sweetspot.ui import theme
from sweetspot.ui.theme import MONO_FAMILIES

TEMPO_PCT = 76
HARD_PCT = 88  # sweet spot and above
LEFT = 40
BOTTOM = 20
TICK_MINUTES = (5, 10, 15, 30, 60, 120)


def easy_color() -> str:
    return theme.mix(theme.now.primary, theme.now.surface, 0.4)


def tempo_color() -> str:
    return theme.now.primary


def _color(percent: int) -> str:
    if percent >= HARD_PCT:
        return theme.now.accent
    if percent >= TEMPO_PCT:
        return tempo_color()
    return theme.mix(theme.now.primary, theme.now.surface, 0.6) if percent > 55 else easy_color()


class ProfileChart(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.intervals: list[tuple[int, int]] = []  # seconds and percent of FTP
        self.setMinimumHeight(140)

    def show_intervals(self, intervals: Sequence[tuple[int, int]]) -> None:
        self.intervals = list(intervals)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        total = sum(seconds for seconds, _ in self.intervals)
        if not total:
            return
        painter = QPainter(self)
        font = QFont()
        font.setFamilies(MONO_FAMILIES)
        font.setPixelSize(10)
        painter.setFont(font)
        width, height = self.width() - LEFT - 6, self.height() - BOTTOM - 8
        top = max(120, max(percent for _, percent in self.intervals) + 10)
        floor = 8 + height
        for percent in (50, 75, 100):
            y = floor - height * percent / top
            style = Qt.PenStyle.DashLine if percent == 100 else Qt.PenStyle.SolidLine
            painter.setPen(
                QPen(QColor(theme.now.primary if percent == 100 else theme.now.line), 1, style)
            )
            painter.drawLine(QPointF(LEFT, y), QPointF(LEFT + width, y))
            painter.setPen(QColor(theme.now.muted))
            painter.drawText(QPointF(2, y + 3), f"{percent}%")
        painter.setPen(QPen(QColor(theme.now.surface), 1))
        x = float(LEFT)
        for seconds, percent in self.intervals:
            span = width * seconds / total
            painter.setBrush(QColor(_color(percent)))
            tall = height * percent / top
            painter.drawRect(QRectF(x, floor - tall, span, tall))
            x += span
        step = next((m for m in TICK_MINUTES if total / 60 / m <= 6), TICK_MINUTES[-1])
        painter.setPen(QColor(theme.now.muted))
        for minute in range(0, total // 60 + 1, step):
            x = LEFT + width * minute * 60 / total
            painter.drawText(QPointF(min(x - 6, self.width() - 30), floor + 14), f"{minute}m")
