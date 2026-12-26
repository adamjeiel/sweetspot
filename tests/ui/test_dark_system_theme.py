# SPDX-License-Identifier: GPL-3.0-only
"""A dark system theme must not leave dark text on a dark background."""

from collections.abc import Iterator

import pytest
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout

from sweetspot.ui.theme import apply_theme


@pytest.fixture
def dark(application: QApplication) -> Iterator[QApplication]:
    original = QPalette(application.palette())
    application.setPalette(QPalette(QColor("#202020"), QColor("#202020")))
    yield application
    application.setStyleSheet("")
    application.setPalette(original)


def test_dialog_stays_light(dark: QApplication) -> None:
    apply_theme(dark)
    dialog = QDialog()
    QVBoxLayout(dialog).addWidget(QLabel("text"))
    dialog.resize(200, 100)
    assert dialog.grab().toImage().pixelColor(3, 3).lightness() > 200
    assert dialog.palette().color(QPalette.ColorRole.WindowText).lightness() < 100
