# SPDX-License-Identifier: GPL-3.0-only
"""Widgets shared by the screens that add up a period."""

from collections.abc import Collection, Mapping, Sequence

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
from sweetspot.core.zones import ZONE_LIMITS, main_zone, zone_floors, zone_seconds
from sweetspot.i18n.translator import tr
from sweetspot.ui.formatting import duration, kilometers, number
from sweetspot.ui.theme import BACKGROUND, MODALITY_COLORS, ORANGE_TEXT
from sweetspot.ui.widgets import Card, ShareBar, label

STATS = ("climbing", "power", "zone")  # distance, time and climb have cards of their own


class GridBackground(QWidget):
    """The plain background behind the cards."""

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(BACKGROUND))


class Page(QScrollArea):
    """A scrolling page, ready to receive content in `body`."""

    def __init__(self) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        page = GridBackground()
        page.setObjectName("page")
        self.body = QVBoxLayout(page)
        self.body.setContentsMargins(28, 22, 28, 22)
        self.body.setSpacing(14)
        self.setWidget(page)


def arrange(
    grid: QGridLayout, cards: Mapping[str, QWidget], hidden: Collection[str], columns: int
) -> None:
    """Lay out the chosen cards with no holes where the others would be."""
    place = 0
    for key, card in cards.items():
        grid.removeWidget(card)
        card.setVisible(key not in hidden)
        if key not in hidden:
            grid.addWidget(card, place // columns, place % columns)
            place += 1


class PeriodStats(QWidget):
    """The other numbers of one period, in as many columns as asked."""

    def __init__(self, language: str, columns: int) -> None:
        super().__init__()
        self.language = language
        self.columns = columns
        self.cards = {key: Card(tr(f"stats.{key}")) for key in STATS}
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(12)
        self.hide_cards(())

    def hide_cards(self, hidden: Collection[str]) -> None:
        arrange(self.grid, self.cards, hidden, self.columns)

    def show_totals(
        self, totals: Totals, max_hr: int | None, limits: Sequence[int] = ZONE_LIMITS
    ) -> None:
        language = self.language
        empty = totals.count == 0  # an empty period is a real zero
        self.cards["climbing"].show_value(duration(0 if empty else totals.climbing_time_s))
        power = totals.avg_power_w
        note = "" if power is not None else tr("stats.no_power")
        self.cards["power"].show_value(number(power, language), "W", note)
        self._show_zone(totals, max_hr, limits)

    def _show_zone(self, totals: Totals, max_hr: int | None, limits: Sequence[int]) -> None:
        zone = None if max_hr is None else main_zone(totals.hr_seconds, max_hr, limits)
        if zone is None or max_hr is None:
            self.cards["zone"].show_value("—", "", tr("stats.no_heart_rate"))
            return
        spent = zone_seconds(totals.hr_seconds, max_hr, limits)
        note = tr(
            "stats.zone_note",
            range=zone_range(zone, max_hr, limits),
            share=round(spent[zone - 1] / sum(spent) * 100),
        )
        self.cards["zone"].show_value(f"Z{zone}", "", note)


def zone_range(
    zone: int, reference: int, limits: Sequence[int] = ZONE_LIMITS, key: str = "zone"
) -> str:
    """The values of one zone, as in '117 a 136 bpm'. `key` picks the unit."""
    floors = zone_floors(reference, limits)
    if zone == 1:
        return tr(f"{key}.up_to", high=floors[0] - 1)
    if zone == len(floors) + 1:
        return tr(f"{key}.from", low=floors[-1])
    return tr(f"{key}.between", low=floors[zone - 2], high=floors[zone - 1] - 1)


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
