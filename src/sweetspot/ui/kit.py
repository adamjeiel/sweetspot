# SPDX-License-Identifier: GPL-3.0-only
"""Building blocks of the screens, following the author's mockups."""

from collections.abc import Callable

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from sweetspot.i18n.translator import tr
from sweetspot.ui import theme
from sweetspot.ui.widgets import label


def line_label(text: str, name: str) -> QLabel:
    """A label that never wraps."""
    widget = label(text, name)
    widget.setWordWrap(False)
    return widget


def button(key: str, action: Callable[[], None], style: str = "") -> QPushButton:
    widget = QPushButton(tr(key))
    widget.setObjectName(style)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(lambda _=False: action())
    return widget


def separator(name: str = "line") -> QFrame:
    rule = QFrame()
    rule.setObjectName(name)
    return rule


class Pill(QLabel):
    """A short message beside a title; it takes no room while empty."""

    def __init__(self) -> None:
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setObjectName("chip")
        self.hide()

    def setText(self, text: str) -> None:  # noqa: N802 (Qt name)
        super().setText(text)
        self.setVisible(bool(text))


class Panel(QFrame):
    """A white box with a title bar; content goes in `body`."""

    def __init__(self, title: str, note: str = "") -> None:
        super().__init__()
        self.setObjectName("panel")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        head = QFrame()
        head.setObjectName("panelHead")
        self.head = QHBoxLayout(head)
        self.head.setContentsMargins(15, 10, 15, 10)
        self.head.addWidget(line_label(title, "panelTitle"))
        self.head.addStretch()
        self.note = line_label(note, "note")
        self.head.addWidget(self.note)
        outer.addWidget(head)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(15, 14, 15, 14)
        self.body.setSpacing(10)
        outer.addLayout(self.body)


class Tile(QFrame):
    """A small caption, one value and, at the side, a tag."""

    def __init__(self, title: str, tag: str = "", gold: bool = False, small: bool = False) -> None:
        super().__init__()
        self.setObjectName("tileGold" if gold else "tile")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(13, 9, 11, 10)
        text = QVBoxLayout()
        text.setSpacing(3)
        text.addWidget(label(title.upper(), "metricTitle"))
        self.row = QHBoxLayout()
        self.row.setSpacing(4)
        self.value = line_label("—", "tileSmall" if small else "tileValue")
        self.unit = line_label("", "unit")
        self.row.addWidget(self.value)
        self.row.addWidget(self.unit, 0, Qt.AlignmentFlag.AlignBottom)
        self.row.addStretch()
        text.addLayout(self.row)
        layout.addLayout(text, 1)
        if tag:
            chip = line_label(tag, "chipGold" if gold else "chip")
            layout.addWidget(chip, 0, Qt.AlignmentFlag.AlignVCenter)

    def show_value(self, value: str, unit: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)


def field(name: str, widget: QWidget, caps: bool = False) -> QWidget:
    """An input with its name above it."""
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    layout.addWidget(label(name.upper() if caps else name, "capsName" if caps else "fieldName"))
    layout.addWidget(widget)
    widget.setAccessibleName(name)
    return holder


def section(text: str) -> QWidget:
    """A small heading followed by a line."""
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(0, 4, 0, 0)
    layout.addWidget(line_label(text.upper(), "section2"))
    layout.addWidget(separator(), 1)
    return holder


class NumberBox(QDoubleSpinBox):
    """Shows 15, not 15.00, but still accepts 0.5."""

    def textFromValue(self, value: float) -> str:  # noqa: N802 (Qt name)
        text = super().textFromValue(value)
        point = self.locale().decimalPoint()
        if point in text:
            text = text.rstrip("0").rstrip(point)
        return text


class Switch(QCheckBox):
    """A checkbox drawn as an on/off switch."""

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt name)
        return QSize(38, 22)

    def hitButton(self, pos: object) -> bool:  # noqa: N802 (Qt name)
        return True

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.now.primary if self.isChecked() else theme.now.strong))
        painter.drawRoundedRect(QRectF(1, 2, 36, 18), 9, 9)
        painter.setBrush(QColor(theme.now.surface))
        painter.drawEllipse(QRectF(21 if self.isChecked() else 3, 4, 14, 14))
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor(theme.now.primary))
            painter.drawRoundedRect(QRectF(0.5, 1, 37, 20), 10, 10)
