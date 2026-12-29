# SPDX-License-Identifier: GPL-3.0-only
"""The GitHub-like grid: one column per week, one square per day."""

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QHelpEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QToolTip, QVBoxLayout, QWidget

from sweetspot.core.consistency import WEEKS, Day
from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.formatting import duration, full_date, kilometers
from sweetspot.ui.widgets import label

LEVELS = 5  # rest, then more hours
SIDE = 11
STEP = 15


def level_colors() -> tuple[str, ...]:
    p = theme.now
    weak, strong = (theme.mix(p.primary, p.surface, share) for share in (0.35, 0.65))
    return (p.track, weak, strong, p.primary, p.accent)


class Squares(QWidget):
    """Weeks go left to right, Sunday on top."""

    def __init__(self, language: str, columns: int) -> None:
        super().__init__()
        self.language = language
        self.days: list[Day] = []
        self.setFixedSize(QSize(columns * STEP, 7 * STEP))

    def square(self, index: int) -> QRectF:
        """Where the day at this position is drawn. The first day is a Sunday."""
        week, weekday = divmod(index, 7)
        return QRectF(week * STEP, weekday * STEP, SIDE, SIDE)

    def day_at(self, position: QPointF) -> Day | None:
        for index, day in enumerate(self.days):
            if self.square(index).contains(position):
                return day
        return None

    def describe(self, day: Day) -> str:
        when = full_date(day.date, self.language)
        if not day.count:
            return f"{when} · {tr('consistency.rest')}"
        distance = kilometers(day.distance_m, self.language)
        return f"{when} · {distance} km · {duration(day.seconds)}"

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            day = self.day_at(QPointF(event.pos()))
            if day is None:
                QToolTip.hideText()
            else:
                QToolTip.showText(event.globalPos(), self.describe(day), self)
            return True
        return super().event(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        colors = level_colors()
        for index, day in enumerate(self.days):
            painter.setBrush(QColor(colors[day.level]))
            painter.drawRoundedRect(self.square(index), 2, 2)
        painter.end()


class Legend(QWidget):
    """The five colours in a row, between "less" and "more"."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(QSize(LEVELS * STEP, SIDE))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setPen(Qt.PenStyle.NoPen)
        for index, color in enumerate(level_colors()):
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRectF(index * STEP, 0, SIDE, SIDE), 2, 2)
        painter.end()


class ConsistencyCard(QFrame):
    """Title, grid and legend."""

    def __init__(self, language: str) -> None:
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        top = QHBoxLayout()
        top.addWidget(label(tr("consistency.title").upper(), "metricTitle"), 1)
        weeks = label(tr("consistency.weeks", weeks=WEEKS), "tagline")
        weeks.setWordWrap(False)
        top.addWidget(weeks)
        layout.addLayout(top)
        self.squares = Squares(language, WEEKS)
        layout.addWidget(self.squares, 0, Qt.AlignmentFlag.AlignHCenter)
        legend = QHBoxLayout()
        legend.addWidget(label(tr("consistency.less"), "muted"))
        legend.addStretch()
        legend.addWidget(Legend())
        legend.addStretch()
        legend.addWidget(label(tr("consistency.more"), "muted"))
        layout.addLayout(legend)

    def show_days(self, days: list[Day]) -> None:
        self.squares.days = days
        self.squares.update()
