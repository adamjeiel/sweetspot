# SPDX-License-Identifier: GPL-3.0-only
"""The overview screen: this week beside this month."""

from datetime import date

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from sweetspot.core.totals import Dashboard, week_start
from sweetspot.i18n.translator import tr
from sweetspot.ui.formatting import short_date
from sweetspot.ui.periods import ModalityCard, Page, PeriodStats
from sweetspot.ui.widgets import label

PERIODS = ("week", "month")


class DashboardPage(Page):
    """Six numbers for each period and the split by modality of the month."""

    def __init__(self, language: str) -> None:
        super().__init__(tr("dashboard.kicker"), tr("dashboard.title"))
        self.language = language
        self.empty = label(tr("dashboard.empty"), "muted")
        self.body.addWidget(self.empty)
        row = QHBoxLayout()
        row.setSpacing(24)
        self.periods: dict[str, PeriodStats] = {}
        self.subtitles = {}
        for key in PERIODS:
            column = QVBoxLayout()
            column.addWidget(label(tr(f"dashboard.{key}"), "section"))
            self.subtitles[key] = label(name="good")
            column.addWidget(self.subtitles[key])
            self.periods[key] = PeriodStats(language, columns=2)
            column.addWidget(self.periods[key])
            row.addLayout(column, 1)
        self.body.addLayout(row)
        self.modalities = ModalityCard(tr("dashboard.modalities"), language)
        self.body.addWidget(self.modalities)
        self.body.addStretch()

    def refresh(
        self, dashboard: Dashboard, day: date, has_activities: bool, max_hr: int | None
    ) -> None:
        """Show the week and the month around the day."""
        self.empty.setVisible(not has_activities)
        since = tr("dashboard.since", day=short_date(week_start(day), self.language))
        month = f"{tr(f'month.{day.month}')} {day.year}"
        for key, totals, when in (
            ("week", dashboard.week, since),
            ("month", dashboard.month, month),
        ):
            rides = tr("dashboard.rides", count=totals.count)
            self.subtitles[key].setText(f"{when} · {rides}")
            self.periods[key].show_totals(totals, max_hr)
        self.modalities.show_totals(dashboard.month)
