# SPDX-License-Identifier: GPL-3.0-only
"""The floating "+" button: a squircle in the accent color."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget

from sweetspot.ui import theme

SIZE = 60


def squircle(box: QRectF) -> QPainterPath:
    """A square whose sides flow into the corners, between a circle and a rounded square."""
    path = QPainterPath()
    left, top, right, bottom = box.left(), box.top(), box.right(), box.bottom()
    middle_x, middle_y = box.center().x(), box.center().y()
    pull = box.width() * 0.04  # how close the curve goes to each corner
    path.moveTo(left, middle_y)
    path.cubicTo(left, top + pull, left + pull, top, middle_x, top)
    path.cubicTo(right - pull, top, right, top + pull, right, middle_y)
    path.cubicTo(right, bottom - pull, right - pull, bottom, middle_x, bottom)
    path.cubicTo(left + pull, bottom, left, bottom - pull, left, middle_y)
    path.closeSubpath()
    return path


class Fab(QAbstractButton):
    """A button that floats over a page."""

    def __init__(self, name: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(SIZE, SIZE)
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = squircle(QRectF(self.rect()).adjusted(2, 2, -2, -2))
        hover = self.underMouse() or self.isDown()
        p = theme.now
        painter.fillPath(shape, QColor(p.accent_text if hover else p.accent))
        if self.hasFocus():
            painter.setPen(QPen(QColor(theme.now.title), 2))
            painter.drawPath(shape)
        middle = SIZE / 2
        plus = QPen(QColor(theme.now.on_accent), 3.5)
        plus.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(plus)
        painter.drawLine(QPointF(middle - 10, middle), QPointF(middle + 10, middle))
        painter.drawLine(QPointF(middle, middle - 10), QPointF(middle, middle + 10))
