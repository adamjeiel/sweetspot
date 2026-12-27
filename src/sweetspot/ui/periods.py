# SPDX-License-Identifier: GPL-3.0-only
"""Widgets shared by the screens that add up a period."""

from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.activity import Modality
from sweetspot.core.totals import Totals
from sweetspot.core.zones import ZONE_COUNT, main_zone, zone_floors, zone_seconds
from sweetspot.i18n.translator import tr
from sweetspot.ui.formatting import duration, kilometers, number
from sweetspot.ui.theme import BACKGROUND, MODALITY_COLORS, ORANGE_TEXT
from sweetspot.ui.widgets import Card, ShareBar, label

GRID_STEP = 24
STATS = ("distance", "time", "elevation", "climbing", "power", "zone")


class GridBackground(QWidget):
    """The faint squared paper behind the cards."""

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(BACKGROUND))
        painter.setPen(QColor("#edf4f3"))
        for x in range(0, self.width(), GRID_STEP):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), GRID_STEP):
            painter.drawLine(0, y, self.width(), y)


class Page(QScrollArea):
    """A scrolling page with a heading, ready to receive content in `body`."""

    def __init__(self, kicker: str, title: str) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        page = GridBackground()
        page.setObjectName("page")
        self.body = QVBoxLayout(page)
        self.body.setContentsMargins(24, 24, 24, 24)
        self.body.setSpacing(16)
        self.heading = label(title, "title")
        self.body.addWidget(label(kicker, "kicker"))
        self.body.addWidget(self.heading)
        rule = QFrame()
        rule.setObjectName("rule")
        self.body.addWidget(rule)
        self.setWidget(page)


class PeriodStats(QWidget):
    """The six numbers of one period, in as many columns as asked."""

    def __init__(self, language: str, columns: int) -> None:
        super().__init__()
        self.language = language
        self.cards = {key: Card(tr(f"stats.{key}")) for key in STATS}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(12)
        for index, card in enumerate(self.cards.values()):
            grid.addWidget(card, index // columns, index % columns)

    def show_totals(self, totals: Totals, max_hr: int | None) -> None:
        language = self.language
        # An empty period is a real zero; None with rides means no GPS data.
        empty = totals.count == 0
        distance = 0.0 if empty else totals.distance_m
        self.cards["distance"].show_value(kilometers(distance, language), "km")
        self.cards["time"].show_value(duration(0 if empty else totals.moving_time_s))
        climbed = 0.0 if empty else totals.elevation_gain_m
        self.cards["elevation"].show_value(number(climbed, language), "m")
        self.cards["climbing"].show_value(duration(0 if empty else totals.climbing_time_s))
        power = totals.avg_power_w
        note = "" if power is not None else tr("stats.no_power")
        self.cards["power"].show_value(number(power, language), "W", note)
        self._show_zone(totals, max_hr)

    def _show_zone(self, totals: Totals, max_hr: int | None) -> None:
        zone = None if max_hr is None else main_zone(totals.hr_seconds, max_hr)
        if zone is None or max_hr is None:
            self.cards["zone"].show_value("—", "", tr("stats.no_heart_rate"))
            return
        spent = zone_seconds(totals.hr_seconds, max_hr)
        note = tr(
            "stats.zone_note",
            range=zone_range(zone, max_hr),
            share=round(spent[zone - 1] / sum(spent) * 100),
        )
        self.cards["zone"].show_value(f"Z{zone}", "", note)


def zone_range(zone: int, max_hr: int) -> str:
    """The heart rates of one zone, as in '117 a 136 bpm'."""
    floors = zone_floors(max_hr)
    if zone == 1:
        return tr("zone.up_to", high=floors[0] - 1)
    if zone == ZONE_COUNT:
        return tr("zone.from", low=floors[-1])
    return tr("zone.between", low=floors[zone - 2], high=floors[zone - 1] - 1)


class ModalityCard(QFrame):
    """How the distance of a period splits between the modalities."""

    def __init__(self, title: str, language: str) -> None:
        super().__init__()
        self.language = language
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        heading = QHBoxLayout()
        heading.addWidget(label(title, "cardTitle"), 1)
        badge = label(tr("dashboard.modality_count", count=len(Modality)), "badge")
        badge.setWordWrap(False)
        heading.addWidget(badge)
        layout.addLayout(heading)
        self.bars = {}
        for modality in Modality:
            # The mockup writes the orange row in orange too.
            figure = ORANGE_TEXT if modality == Modality.XC else ""
            name = tr(f"modality.{modality}")
            self.bars[modality] = ShareBar(name, MODALITY_COLORS[modality], figure)
            layout.addWidget(self.bars[modality])

    def show_totals(self, totals: Totals) -> None:
        total = sum(totals.distance_by_modality_m.values())
        for modality, bar in self.bars.items():
            meters = totals.distance_by_modality_m[modality]
            share = meters / total if total else 0.0
            text = tr(
                "dashboard.modality_value",
                distance=kilometers(meters, self.language),
                share=round(share * 100),
                count=totals.count_by_modality[modality],
            )
            bar.show_share(text, share)
