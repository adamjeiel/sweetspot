# SPDX-License-Identifier: GPL-3.0-only
"""The overview screen: one period at a time, week, month or year."""

from collections.abc import Callable, Collection, Sequence
from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
)

from sweetspot.core.activity import Activity
from sweetspot.core.totals import Totals
from sweetspot.core.trends import KINDS, Overview, overview
from sweetspot.core.zones import ZONE_LIMITS
from sweetspot.i18n.translator import tr
from sweetspot.ui.dashboard_widgets import BarChart, MetricCard
from sweetspot.ui.fab import Fab
from sweetspot.ui.formatting import duration, full_date, kilometers, number, short_date
from sweetspot.ui.periods import STATS, ModalityCard, Page, PeriodStats, arrange
from sweetspot.ui.widgets import label

METRICS = ("distance", "time", "elevation", "activities")


def _change(now: float | None, before: float | None, language: str) -> str:
    """'+8,4%', or nothing when there is nothing to compare with."""
    if not before:
        return ""
    percent = ((now or 0.0) / before - 1) * 100
    return f"{'+' if percent >= 0 else '-'}{number(abs(percent), language, 1)}%"


class DashboardPage(Page):
    """Four numbers with their trend, the volume bars and the rest of the period."""

    advanced_toggled = Signal(bool)
    analysis_requested = Signal()
    add_requested = Signal()

    def __init__(self, language: str) -> None:
        super().__init__()
        self.language = language
        self.kind = "month"
        self.activities: Sequence[Activity] = []
        self.today = date.min
        self.max_hr: int | None = None
        self.hr_limits: Sequence[int] = ZONE_LIMITS
        self._add_heading()
        self.empty = label(tr("dashboard.empty"), "muted")
        self.body.addWidget(self.empty)
        self.metrics = {key: MetricCard(tr(f"metric.{key}")) for key in METRICS}
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        arrange(self.grid, self.metrics, (), 2)
        self.body.addLayout(self.grid)
        self._add_volume()
        self.stats = PeriodStats(language, columns=3)
        self.body.addWidget(self.stats)
        self.modalities = ModalityCard(tr("dashboard.modalities"), language)
        self.body.addWidget(self.modalities)
        self.body.addStretch()
        self.body.setContentsMargins(28, 22, 28, 90)  # the last card stays clear of "+"
        for key, hue in zip(METRICS, ("primary", "accent", "accent", "primary"), strict=True):
            self.metrics[key].setProperty("hue", hue)
            self.metrics[key].spark.hue = hue
        for key, hue in zip(STATS, ("accent", "primary", "accent"), strict=True):
            self.stats.cards[key].setProperty("hue", hue)
        self.add = Fab(tr("dashboard.add"), self)
        self.add.clicked.connect(lambda _=False: self.add_requested.emit())

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 (Qt name)
        super().resizeEvent(event)
        area = self.viewport().geometry()
        self.add.move(area.right() - self.add.width() - 20, area.bottom() - self.add.height() - 18)
        self.add.raise_()

    def show_mode(self, on: bool) -> None:
        self.advanced.setChecked(on)
        self.analysis.setVisible(on)
        self.add.update()

    def _add_heading(self) -> None:
        row = QHBoxLayout()
        titles = QVBoxLayout()
        self.kicker = label(name="kicker")
        self.greeting = label(name="heading")
        titles.addWidget(self.kicker)
        titles.addWidget(self.greeting)
        row.addLayout(titles, 1)
        box = QFrame()
        box.setObjectName("segmented")
        inside = QHBoxLayout(box)
        inside.setContentsMargins(3, 3, 3, 3)
        inside.setSpacing(2)
        self.periods = QButtonGroup(self)
        for index, kind in enumerate(KINDS):
            button = QPushButton(tr(f"dashboard.{kind}"))
            button.setCheckable(True)
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.setChecked(kind == "month")
            self.periods.addButton(button, index)
            inside.addWidget(button)
        self.periods.idClicked.connect(lambda index: self.choose(KINDS[index]))
        self.advanced = QPushButton(tr("performance.title"))
        self.advanced.setObjectName("mode")
        self.advanced.setCheckable(True)
        self.advanced.clicked.connect(self.advanced_toggled)
        self.analysis = QPushButton(tr("performance.open"))
        self.analysis.clicked.connect(lambda _=False: self.analysis_requested.emit())
        self.analysis.hide()
        row.addWidget(self.analysis, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self.advanced, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(box, 0, Qt.AlignmentFlag.AlignVCenter)
        self.body.addLayout(row)
        rule = QFrame()
        rule.setObjectName("rule")
        self.body.addWidget(rule)

    def _add_volume(self) -> None:
        box = QFrame()
        box.setObjectName("card")
        inside = QVBoxLayout(box)
        inside.setContentsMargins(16, 14, 16, 14)
        row = QHBoxLayout()
        titles = QVBoxLayout()
        titles.addWidget(label(tr("volume.title"), "section"))
        self.volume_note = label(name="muted")
        titles.addWidget(self.volume_note)
        row.addLayout(titles, 1)
        gold = label(tr("volume.peak"), "chipGold")
        gold.setWordWrap(False)
        row.addWidget(gold, 0, Qt.AlignmentFlag.AlignTop)
        inside.addLayout(row)
        self.volume = BarChart()
        inside.addWidget(self.volume)
        self.body.addWidget(box)

    def customize(self, hr_limits: Sequence[int], hidden: Collection[str]) -> None:
        """Apply the profile: zone limits and which cards to show."""
        self.hr_limits = hr_limits
        arrange(self.grid, self.metrics, hidden, 2)
        self.stats.hide_cards(hidden)

    def refresh(
        self, activities: Sequence[Activity], today: date, name: str, max_hr: int | None
    ) -> None:
        """Take in the library and draw the chosen period."""
        self.activities, self.today, self.max_hr = activities, today, max_hr
        first = name.split()[0] if name.split() else ""
        self.greeting.setText(
            tr("dashboard.greeting_name", name=first) if first else tr("dashboard.greeting")
        )
        day = full_date(today, self.language)
        self.kicker.setText(f"{day} • {tr('dashboard.kicker')}")
        self.empty.setVisible(not activities)
        self.choose(self.kind)

    def choose(self, kind: str) -> None:
        self.kind = kind
        self.periods.button(KINDS.index(kind)).setChecked(True)
        data = overview(self.activities, self.today, kind)
        self._show_metrics(data)
        self._show_volume(data)
        self.stats.show_totals(data.totals, self.max_hr, self.hr_limits)
        self.modalities.show_totals(data.totals)

    def _show_metrics(self, data: Overview) -> None:
        """Fill the four cards. An empty period is a real zero."""
        language = self.language
        now, before = data.totals, data.previous

        def amount(totals: Totals, value: float | None) -> float | None:
            return 0.0 if totals.count == 0 else value

        meters = amount(now, now.distance_m)
        climbed = amount(now, now.elevation_gain_m)
        average = tr(
            "metric.average", distance=kilometers((meters or 0) / max(now.count, 1), language)
        )
        values = {
            "distance": (
                f"{kilometers(meters, language)} km",
                _change(meters, before.distance_m, language),
                [t.distance_m or 0.0 for t in data.history],
            ),
            "time": (
                duration(amount(now, now.moving_time_s)),
                tr("metric.rides", count=now.count),
                [t.moving_time_s or 0.0 for t in data.history],
            ),
            "elevation": (
                f"{number(climbed, language)} m",
                _change(climbed, before.elevation_gain_m, language),
                [t.elevation_gain_m or 0.0 for t in data.history],
            ),
            "activities": (
                str(now.count),
                average if now.count else "",
                [float(t.count) for t in data.history],
            ),
        }  # fmt: skip
        for key, (value, badge, history) in values.items():
            self.metrics[key].show_metric(value, badge, history)

    def _show_volume(self, data: Overview) -> None:
        names: Callable[[date], str] = {
            "week": lambda d: tr(f"weekday.{d.weekday()}"),
            "month": lambda d: short_date(d, self.language),
            "year": lambda d: tr(f"month.{d.month}")[:3],
        }[data.kind]
        self.volume.bars = [
            (
                names(bar.start),
                bar.distance_m,
                "" if bar.distance_m is None else number(bar.distance_m / 1000, self.language),
            )
            for bar in data.bars
        ]
        self.volume.update()
        when = f"{tr(f'month.{self.today.month}')} {self.today.year}"
        if data.kind == "year":
            when = str(self.today.year)
        self.volume_note.setText(f"{tr(f'volume.{data.kind}')} • {when}")
