# SPDX-License-Identifier: GPL-3.0-only
"""Metric cards with a trend line, and the volume bars."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen, QPolygonF
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from sweetspot.ui import advanced, theme
from sweetspot.ui.theme import MONO_FAMILIES
from sweetspot.ui.widgets import label


class Sparkline(QWidget):
    """A tiny line with the last periods, oldest on the left."""

    def __init__(self) -> None:
        super().__init__()
        self.values: list[float] = []
        self.hue = "primary"
        self.setFixedSize(QSize(74, 26))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        if len(self.values) < 2:
            return
        top = max(self.values) or 1.0
        step = (self.width() - 4) / (len(self.values) - 1)
        points = QPolygonF(
            [
                QPointF(2 + i * step, self.height() - 3 - value / top * (self.height() - 6))
                for i, value in enumerate(self.values)
            ]
        )
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(advanced.color(self.hue)), 1.6))
        painter.drawPolyline(points)
        painter.end()


class MetricCard(QFrame):
    """Title and badge on top; the big number and its trend below."""

    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        top = QHBoxLayout()
        top.addWidget(label(title.upper(), "metricTitle"), 1)
        self.badge = label(name="chip")
        self.badge.setWordWrap(False)
        top.addWidget(self.badge)
        layout.addLayout(top)
        bottom = QHBoxLayout()
        self.value = label(name="cardValue")
        self.value.setWordWrap(False)
        bottom.addWidget(self.value, 1)
        self.spark = Sparkline()
        bottom.addWidget(self.spark, 0, Qt.AlignmentFlag.AlignBottom)
        layout.addLayout(bottom)

    def show_metric(self, value: str, badge: str, history: list[float]) -> None:
        self.value.setText(value)
        self.badge.setText(badge)
        self.badge.setVisible(bool(badge))
        self.spark.values = history
        self.spark.update()


class BarChart(QWidget):
    """Bars with their number on top; the tallest one is gold."""

    def __init__(self) -> None:
        super().__init__()
        self.bars: list[tuple[str, float | None, str]] = []  # name, height, text
        self.setMinimumHeight(190)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        if not self.bars:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = QFont(MONO_FAMILIES)
        font.setPixelSize(11)
        painter.setFont(font)
        highest = max((height or 0.0 for _, height, _ in self.bars), default=0.0)
        slot = self.width() / len(self.bars)
        width = min(slot * 0.62, 54.0)
        base, room = self.height() - 20.0, self.height() - 44.0
        painter.setPen(QPen(QColor(theme.now.line), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(0, base - room), QPointF(self.width(), base - room))
        for index, (name, value, text) in enumerate(self.bars):
            left = index * slot + (slot - width) / 2
            column = QRectF(index * slot, base + 3, slot, 16)
            painter.setPen(QColor(theme.now.muted))
            painter.drawText(column, Qt.AlignmentFlag.AlignCenter, name)
            if not value or not highest:
                continue
            height = max(value / highest * room, 3.0)
            best = value == highest
            color = QColor(theme.now.accent if best else theme.now.primary)
            if not best:
                color.setAlpha(110 + int(130 * value / highest))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(left, base - height, width, height), 4, 4)
            painter.setPen(QColor(theme.now.accent_text if best else theme.now.text))
            above = QRectF(index * slot, base - height - 18, slot, 16)
            painter.drawText(above, Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
