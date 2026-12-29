# SPDX-License-Identifier: GPL-3.0-only
"""Small widgets shared by the pages."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

BAR_STEPS = 1000


def label(text: str = "", name: str = "") -> QLabel:
    """A label with a style name. Text is never read as HTML."""
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


class Card(QFrame):
    """A title, one big value with its unit, and a short note."""

    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("card")
        self.title = label(title.upper(), "cardTitle")
        self.value = label(name="cardValue")
        self.value.setWordWrap(False)
        self.unit = label(name="unit")
        self.note = label(name="muted")
        row = QHBoxLayout()
        row.addWidget(self.value)
        row.addWidget(self.unit, 0, Qt.AlignmentFlag.AlignBottom)
        row.addStretch()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.addWidget(self.title)
        layout.addLayout(row)
        layout.addWidget(self.note)

    def show_value(self, value: str, unit: str = "", note: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)
        self.note.setText(note)


class ShareBar(QWidget):
    """One modality: name and numbers on a line, a proportional bar below."""

    def __init__(self, name: str, color: str, figure_color: str = "") -> None:
        super().__init__()
        self.value = label(name="figure")
        if figure_color:
            self.value.setStyleSheet(f"color: {figure_color};")
        self.value.setWordWrap(False)
        self.bar = QProgressBar()
        self.bar.setRange(0, BAR_STEPS)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(12)
        self.bar.setAccessibleName(name)
        self.set_color(color)
        row = QHBoxLayout()
        row.addWidget(label(name), 1)
        row.addWidget(self.value)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.addLayout(row)
        layout.addWidget(self.bar)

    def set_color(self, color: str) -> None:
        self.bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; }}")

    def show_share(self, text: str, share: float) -> None:
        self.value.setText(text)
        self.bar.setValue(round(share * BAR_STEPS))
