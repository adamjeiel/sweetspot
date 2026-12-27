# SPDX-License-Identifier: GPL-3.0-only
"""The current year on its own screen."""

from datetime import date

from sweetspot.core.totals import Totals
from sweetspot.i18n.translator import tr
from sweetspot.ui.periods import ModalityCard, Page, PeriodStats
from sweetspot.ui.widgets import label


class YearPage(Page):
    """Six numbers and the split by modality."""

    def __init__(self, language: str) -> None:
        super().__init__(tr("year.kicker"), tr("nav.year"))
        self.rides = label(name="good")
        self.body.addWidget(self.rides)
        self.stats = PeriodStats(language, columns=3)
        self.body.addWidget(self.stats)
        self.modalities = ModalityCard(tr("year.modalities"), language)
        self.body.addWidget(self.modalities)
        self.body.addStretch()

    def refresh(self, totals: Totals, day: date, max_hr: int | None) -> None:
        self.heading.setText(tr("year.title", year=day.year))
        self.rides.setText(tr("dashboard.rides", count=totals.count))
        self.stats.show_totals(totals, max_hr)
        self.modalities.show_totals(totals)
