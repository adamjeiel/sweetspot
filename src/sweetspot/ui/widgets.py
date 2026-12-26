# SPDX-License-Identifier: GPL-3.0-only
"""Small widgets shared by the pages."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QProgressBar, QVBoxLayout, QWidget

BAR_STEPS = 1000


def label(text: str = "", name: str = "") -> QLabel:
    """A label with a style name. Text is never read as HTML."""
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


class Card(QFrame):
    """A title, one big value and a short note."""

    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("card")
        self.title = label(title, "cardTitle")
        self.value = label(name="cardValue")
        self.note = label(name="muted")
        layout = QVBoxLayout(self)
        for widget in (self.title, self.value, self.note):
            layout.addWidget(widget)

    def show_value(self, value: str, note: str = "") -> None:
        self.value.setText(value)
        self.note.setText(note)


class ShareBar(QWidget):
    """One modality: name, numbers and a proportional bar."""

    def __init__(self, name: str, color: str) -> None:
        super().__init__()
        self.value = label(name="muted")
        self.bar = QProgressBar()
        self.bar.setRange(0, BAR_STEPS)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(12)
        self.bar.setAccessibleName(name)
        self.bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; }}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        for widget in (label(name), self.value, self.bar):
            layout.addWidget(widget)

    def show_share(self, text: str, share: float) -> None:
        self.value.setText(text)
        self.bar.setValue(round(share * BAR_STEPS))
