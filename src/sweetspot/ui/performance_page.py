# SPDX-License-Identifier: GPL-3.0-only
"""The advanced mode: weekly load, best efforts and the numbers of each ride."""

import sqlite3
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from sweetspot.core.performance import BEST_DURATIONS_S
from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.services.performance import Report, performance_report
from sweetspot.services.settings import Settings
from sweetspot.ui import advanced
from sweetspot.ui.dashboard_widgets import BarChart
from sweetspot.ui.formatting import number, short_date
from sweetspot.ui.periods import Page
from sweetspot.ui.widgets import label

BEST_NAMES = ("5 s", "1 min", "5 min", "20 min", "60 min")


def _table(headers: Sequence[str], stretch: int) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels([tr(key) for key in headers])
    table.verticalHeader().hide()
    table.setShowGrid(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    header = table.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(stretch, QHeaderView.ResizeMode.Stretch)
    # The page scrolls, not the table.
    table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return table


def _fill(table: QTableWidget, rows: Sequence[Sequence[str]]) -> None:
    table.setRowCount(len(rows))
    for row, cells in enumerate(rows):
        for column, text in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(text))
    table.resizeRowsToContents()
    height = table.horizontalHeader().sizeHint().height() + table.verticalHeader().length()
    table.setFixedHeight(height + 2 * table.frameWidth())


class PerformancePage(Page):
    """Reads the ride files, so it only works when opened."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        language: str,
        today: date,
        on_back: Callable[[], None],
        on_open: Callable[[int], None],
    ) -> None:
        super().__init__()
        self.connection = connection
        self.language = language
        self.today = today
        self.ride_ids: list[int] = []
        back = QPushButton(tr("performance.back"))
        back.clicked.connect(on_back)
        row = QHBoxLayout()
        row.addWidget(label(tr("performance.title"), "title"), 1)
        row.addWidget(back)
        self.body.addLayout(row)
        self.note = label(name="muted")
        self.body.addWidget(self.note)
        self.chart = BarChart()
        self._add_card("performance.weekly", self.chart, "primary")
        self.bests = _table(
            ("performance.duration", "performance.power", "performance.ride"), stretch=2
        )
        self._add_card("performance.bests", self.bests, "accent")
        self.rides = _table(
            ("library.column_date", "library.column_title", "performance.np",
             "performance.if", "performance.tss"), stretch=1,
        )  # fmt: skip
        self.rides.cellDoubleClicked.connect(lambda row, _: on_open(self.ride_ids[row]))
        self._add_card("performance.rides", self.rides, "primary")
        self.body.addStretch()

    def _add_card(self, title: str, widget: BarChart | QTableWidget, hue: str) -> None:
        box = QFrame()
        box.setObjectName("card")
        box.setProperty("hue", hue)
        inside = QVBoxLayout(box)
        inside.addWidget(label(tr(title), "cardTitle"))
        inside.addWidget(widget)
        self.body.addWidget(box)

    def load(self, library: Path, settings: Settings) -> None:
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            report = performance_report(self.connection, library, settings, self.today)
        finally:
            QApplication.restoreOverrideCursor()
        self._show_note(report, settings)
        self.chart.bars = [
            (short_date(start, self.language), load, number(load, self.language) if load else "")
            for start, load in report.weeks
        ]
        self.chart.update()
        self._show_bests(report)
        self._show_rides(report)

    def _show_note(self, report: Report, settings: Settings) -> None:
        lines = [tr("performance.period")]
        if any(ride.effort.estimated for ride in report.rides):
            lines.append(tr("performance.estimated"))
        if not settings.ftp_w:
            lines.append(tr("performance.no_ftp"))
        if not settings.weight_kg and settings.estimate_power:
            lines.append(tr("power.no_weight"))
        if report.without_power:
            lines.append(tr("performance.without", count=report.without_power))
        self.note.setText("\n".join(lines))

    def _show_bests(self, report: Report) -> None:
        rows = []
        for index, name in enumerate(BEST_NAMES[: len(BEST_DURATIONS_S)]):
            ride = report.best(index)
            if ride is None:
                rows.append((name, "—", ""))
                continue
            mark = "~" if ride.effort.estimated else ""
            watts = number(ride.effort.bests[index], self.language)
            day = short_date(local_date(ride.activity), self.language)
            rows.append((name, f"{mark}{watts} W", f"{day} · {ride.activity.title}"))
        _fill(self.bests, rows)

    def _show_rides(self, report: Report) -> None:
        language = self.language
        self.ride_ids = [ride.activity.id or 0 for ride in report.rides]
        rows = []
        for ride in report.rides:
            mark = "~" if ride.effort.estimated else ""
            normalized = ride.effort.normalized_w
            rows.append(
                (
                    short_date(local_date(ride.activity), language),
                    ride.activity.title,
                    "—" if normalized is None else f"{mark}{number(normalized, language)} W",
                    number(ride.intensity, language, 2),
                    number(ride.load, language),
                )
            )
        _fill(self.rides, rows)
        for row, ride in enumerate(report.rides):
            item = self.rides.item(row, 3)
            if item is not None and ride.intensity is not None:
                item.setForeground(QColor(advanced.intensity_color(ride.intensity)))
