# SPDX-License-Identifier: GPL-3.0-only
"""The overview screen."""

from datetime import date

from PySide6.QtWidgets import QFrame, QGridLayout, QScrollArea, QVBoxLayout, QWidget

from sweetspot.core.activity import Modality
from sweetspot.core.totals import Dashboard, Totals, week_start
from sweetspot.i18n.translator import tr
from sweetspot.ui.formatting import duration, kilometers, number, short_date
from sweetspot.ui.theme import MODALITY_COLORS
from sweetspot.ui.widgets import Card, ShareBar, label

CARDS = ("week", "month", "year", "time", "elevation", "count")


class DashboardPage(QScrollArea):
    """Six cards and the split by modality."""

    def __init__(self, language: str) -> None:
        super().__init__()
        self.language = language
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(label(tr("dashboard.title"), "title"))
        self.empty = label(tr("dashboard.empty"), "muted")
        layout.addWidget(self.empty)
        layout.addLayout(self._build_cards())
        layout.addWidget(self._build_modalities())
        layout.addStretch()
        self.setWidget(page)

    def _build_cards(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(16)
        self.cards = {key: Card(tr(f"dashboard.{key}")) for key in CARDS}
        for index, card in enumerate(self.cards.values()):
            grid.addWidget(card, index // 3, index % 3)
        return grid

    def _build_modalities(self) -> QFrame:
        box = QFrame()
        box.setObjectName("card")
        layout = QVBoxLayout(box)
        layout.addWidget(label(tr("dashboard.modalities"), "cardTitle"))
        self.bars = {m: ShareBar(tr(f"modality.{m}"), MODALITY_COLORS[m]) for m in Modality}
        for bar in self.bars.values():
            layout.addWidget(bar)
        return box

    def _distance(self, totals: Totals) -> str:
        # An empty period is a real zero; None with rides means no GPS distance.
        meters = 0.0 if totals.count == 0 else totals.distance_m
        return f"{kilometers(meters, self.language)} km"

    def refresh(self, dashboard: Dashboard, day: date, has_activities: bool) -> None:
        """Show the totals of the periods around the day."""
        week, month, year = dashboard.week, dashboard.month, dashboard.year
        self.empty.setVisible(not has_activities)
        since = tr("dashboard.since", day=short_date(week_start(day), self.language))
        rides = tr("dashboard.rides", count=week.count)
        self.cards["week"].show_value(self._distance(week), f"{since} · {rides}")
        month_name = tr(f"month.{day.month}")
        self.cards["month"].show_value(self._distance(month), f"{month_name} {day.year}")
        self.cards["year"].show_value(self._distance(year), str(day.year))
        self.cards["time"].show_value(duration(year.moving_time_s if year.count else 0))
        climbed = year.elevation_gain_m if year.count else 0
        self.cards["elevation"].show_value(f"{number(climbed, self.language)} m")
        self.cards["count"].show_value(number(year.count, self.language))
        self._refresh_modalities(year)

    def _refresh_modalities(self, year: Totals) -> None:
        total = sum(year.distance_by_modality_m.values())
        for modality, bar in self.bars.items():
            meters = year.distance_by_modality_m[modality]
            share = meters / total if total else 0.0
            text = tr(
                "dashboard.modality_value",
                distance=kilometers(meters, self.language),
                share=round(share * 100),
                count=year.count_by_modality[modality],
            )
            bar.show_share(text, share)
