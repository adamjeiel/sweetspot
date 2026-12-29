# SPDX-License-Identifier: GPL-3.0-only
"""The heat map card at the top of the sidebar."""

import logging
import threading
from pathlib import Path

from PySide6.QtCore import QLineF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from sweetspot.core.activity import Activity
from sweetspot.core.heatmap import HeatMap
from sweetspot.i18n.translator import tr
from sweetspot.services.heatmap import load_heatmap
from sweetspot.ui import theme
from sweetspot.ui.theme import MONO_FAMILIES
from sweetspot.ui.widgets import label

HEIGHT = 140
CHIP_ROOM = 24  # space kept below the lines for the two chips

logger = logging.getLogger(__name__)


def line_styles() -> tuple[tuple[str, int, float], ...]:
    """Color, opacity and thickness from "rode once" to "most repeated"."""
    p = theme.now
    return ((p.primary, 90, 1.0), (p.primary, 190, 1.6), (p.title, 255, 2.2), (p.accent, 255, 2.8))


class HeatPicture(QWidget):
    """Draws the lines, keeping the shape of the region."""

    def __init__(self) -> None:
        super().__init__()
        self.heat: HeatMap | None = None
        self.count_text = ""
        self.setFixedHeight(HEIGHT)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_paper(painter)
        if self.heat is None:
            painter.end()
            return
        margin = 10.0
        width = self.width() - 2 * margin
        height = self.height() - 2 * margin - CHIP_ROOM + margin
        scale = min(width, height / max(self.heat.height, 1e-9))
        left = margin + (width - scale) / 2
        top = margin + (height - self.heat.height * scale) / 2
        for level, (color, alpha, thickness) in enumerate(line_styles()):  # busiest on top
            shade = QColor(color)
            shade.setAlpha(alpha)
            pen = QPen(shade, thickness)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            for x1, y1, x2, y2, line_level in self.heat.lines:
                if line_level == level:
                    line = QLineF(x1 * scale, y1 * scale, x2 * scale, y2 * scale)
                    painter.drawLine(line.translated(left, top))
        self._paint_chip(painter, self.count_text, left_side=True)
        self._paint_chip(painter, "● " + tr("heatmap.peak"), left_side=False)
        painter.end()

    def _paint_paper(self, painter: QPainter) -> None:
        """A framed, faintly squared background."""
        frame = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        painter.setPen(QColor(theme.now.line))
        painter.setBrush(QColor(theme.now.alt))
        painter.drawRoundedRect(frame, 8, 8)
        painter.setPen(QColor(theme.now.track))
        for x in range(20, self.width() - 4, 20):
            painter.drawLine(x, 2, x, self.height() - 2)
        for y in range(20, self.height() - 4, 20):
            painter.drawLine(2, y, self.width() - 2, y)

    def _paint_chip(self, painter: QPainter, text: str, left_side: bool) -> None:
        font = QFont(MONO_FAMILIES)
        font.setPixelSize(10)
        painter.setFont(font)
        width = painter.fontMetrics().horizontalAdvance(text) + 12
        x = 6 if left_side else self.width() - width - 6
        box = QRectF(x, self.height() - 23, width, 17)
        painter.setPen(QColor(theme.now.line))
        painter.setBrush(QColor(theme.now.surface))
        painter.drawRoundedRect(box, 4, 4)
        painter.setPen(QColor(theme.now.text if left_side else theme.now.accent_text))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)


class HeatCard(QFrame):
    """Title, drawing and a note. Reads the files on another thread."""

    arrived = Signal(int, object)  # request number and HeatMap or None

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("card")
        self.key: tuple[Path, frozenset[str]] | None = None
        self.request = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        top = QHBoxLayout()
        top.addWidget(label(tr("heatmap.title").upper(), "metricTitle"), 1)
        chip = label(tr("header.offline"), "chip")
        chip.setWordWrap(False)
        top.addWidget(chip)
        layout.addLayout(top)
        self.picture = HeatPicture()
        layout.addWidget(self.picture)
        self.note = label(tr("heatmap.loading"), "muted")
        layout.addWidget(self.note)
        self.arrived.connect(self._show)

    def refresh(self, data_folder: Path, library: Path, activities: list[Activity]) -> None:
        """Recalculate only when the set of rides changes."""
        key = (library, frozenset(a.file_hash for a in activities))
        if key == self.key:
            return
        self.key = key
        self.request += 1
        number = self.request

        def run() -> None:
            try:
                heat = load_heatmap(data_folder, library, activities)
            except OSError:
                logger.warning("Could not build the heat map", exc_info=True)
                heat = None
            try:
                self.arrived.emit(number, heat)
            except RuntimeError:  # the window closed meanwhile
                logger.info("Heat map arrived after the window was gone")

        threading.Thread(target=run, daemon=True).start()

    def _show(self, number: int, heat: HeatMap | None) -> None:
        if number != self.request:
            return
        self.picture.heat = heat
        self.picture.update()
        self.note.setVisible(heat is None or heat.routes < heat.total)
        self.picture.count_text = ""
        if heat is None:
            self.note.setText(tr("heatmap.empty"))
            return
        self.picture.count_text = tr("heatmap.all", count=heat.routes)
        if heat.routes < heat.total:
            self.note.setText(tr("heatmap.some", count=heat.routes, total=heat.total))
