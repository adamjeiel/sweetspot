# SPDX-License-Identifier: GPL-3.0-only
"""The list of activities, with search, edit and delete."""

import sqlite3
from collections.abc import Callable
from datetime import date
from pathlib import Path

from PySide6.QtCore import QFile, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from sweetspot.core.activity import Activity
from sweetspot.core.errors import SweetspotError
from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.services.delete_activity import delete_activity
from sweetspot.services.edit_activity import edit_activity
from sweetspot.services.search import search_activities
from sweetspot.ui import theme
from sweetspot.ui.dialogs import confirm
from sweetspot.ui.edit_dialog import EditDialog
from sweetspot.ui.filter_bar import FilterBar
from sweetspot.ui.formatting import duration, full_date, kilometers, number
from sweetspot.ui.periods import GridBackground
from sweetspot.ui.theme import MONO_FAMILIES
from sweetspot.ui.widgets import label

COLUMNS = ("date", "title", "modality", "distance", "time", "elevation")


def move_to_trash(path: Path) -> bool:
    return bool(QFile.moveToTrash(str(path)))


def dot(color: str) -> QIcon:
    """The small coloured circle that tells the modalities apart."""
    picture = QPixmap(20, 20)
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(4, 4, 12, 12)
    painter.end()
    result = QIcon(picture)
    # Without this, Qt tints the dot when the row is selected.
    result.addPixmap(picture, QIcon.Mode.Selected)
    return result


class LibraryPage(GridBackground):
    """Newest rides first."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        language: str,
        today: date,
        on_changed: Callable[[], None],
        on_open: Callable[[int], None],
    ) -> None:
        super().__init__()
        self.setObjectName("page")
        self.connection = connection
        self.library = library
        self.language = language
        self.on_changed = on_changed
        self.on_open = on_open
        self.move_to_trash = move_to_trash
        self.activities: list[Activity] = []
        self.bar = FilterBar(today)
        self.bar.changed.connect(self.refresh)
        self.table = self._build_table()
        self.message = label(name="muted")
        self.open_button = QPushButton(tr("library.open"))
        self.open_button.setObjectName("primary")
        self.open_button.clicked.connect(self.open_selected)
        self.edit_button = QPushButton(tr("library.edit"))
        self.edit_button.clicked.connect(self.edit_selected)
        self.delete_button = QPushButton(tr("library.delete"))
        self.delete_button.clicked.connect(self.delete_selected)
        self._build_layout()
        self.refresh()

    def _build_table(self) -> QTableWidget:
        table = QTableWidget(0, len(COLUMNS))
        table.setHorizontalHeaderLabels([tr(f"library.column_{name}") for name in COLUMNS])
        for column in range(len(COLUMNS)):
            side = Qt.AlignmentFlag.AlignLeft
            if column >= COLUMNS.index("distance"):
                side = Qt.AlignmentFlag.AlignRight
            item = table.horizontalHeaderItem(column)
            if item is not None:
                item.setTextAlignment(side | Qt.AlignmentFlag.AlignVCenter)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(36)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COLUMNS.index("title"), QHeaderView.ResizeMode.Stretch)
        table.itemSelectionChanged.connect(self._update_buttons)
        table.cellDoubleClicked.connect(self.open_selected)
        return table

    def _build_layout(self) -> None:
        buttons = QHBoxLayout()
        buttons.addWidget(self.message, 1)
        buttons.addWidget(self.open_button)
        buttons.addWidget(self.edit_button)
        buttons.addWidget(self.delete_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addWidget(label(tr("library.kicker"), "kicker"))
        layout.addWidget(label(tr("nav.library"), "title"))
        rule = QFrame()
        rule.setObjectName("rule")
        layout.addWidget(rule)
        layout.addWidget(self.bar)
        layout.addWidget(self.table)
        layout.addLayout(buttons)

    def _cells(self, activity: Activity) -> tuple[str, ...]:
        elevation = number(activity.elevation_gain_m, self.language)
        return (
            full_date(local_date(activity), self.language),
            activity.title,
            tr(f"modality.{activity.modality}"),
            f"{kilometers(activity.distance_m, self.language)} km",
            duration(activity.moving_time_s),
            f"{elevation} m",
        )

    def refresh(self) -> None:
        """Apply the filters to what is in the database now."""
        filters = self.bar.filters()
        self.activities = search_activities(self.connection, filters)
        self.table.clearSelection()
        self.table.setRowCount(len(self.activities))
        mono = QFont()
        mono.setFamilies(MONO_FAMILIES)
        for row, activity in enumerate(self.activities):
            for column, text in enumerate(self._cells(activity)):
                cell = QTableWidgetItem(text)
                cell.setToolTip(activity.notes if COLUMNS[column] == "title" else text)
                if COLUMNS[column] == "modality":
                    cell.setIcon(dot(theme.modality_color(activity.modality)))
                if column >= COLUMNS.index("distance"):
                    cell.setFont(mono)
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, cell)
        key = "library.found" if self.activities else "library.nothing"
        self.message.setText(tr(key, count=len(self.activities)))
        self._update_buttons()

    def selected(self) -> Activity | None:
        rows = self.table.selectionModel().selectedRows()
        return self.activities[rows[0].row()] if rows else None

    def _update_buttons(self) -> None:
        for button in (self.open_button, self.edit_button, self.delete_button):
            button.setEnabled(self.selected() is not None)

    def _warn(self, error: SweetspotError) -> None:
        QMessageBox.warning(self, tr("app.name"), tr(error.message_key, **error.params))

    def open_selected(self) -> None:
        activity = self.selected()
        if activity is not None and activity.id is not None:
            self.on_open(activity.id)

    def edit_selected(self) -> None:
        activity = self.selected()
        if activity is None or activity.id is None:
            return
        dialog = EditDialog(activity)
        # A rejected title reopens the dialog, so typed notes are not lost.
        while dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                edit_activity(self.connection, activity.id, *dialog.values())
            except SweetspotError as error:
                self._warn(error)
                continue
            self.on_changed()
            return

    def confirm_delete(self, activity: Activity) -> bool:
        question = tr("library.confirm_delete", title=activity.title)
        return confirm(self, question, tr("library.delete"))

    def delete_selected(self) -> None:
        activity = self.selected()
        if activity is None or activity.id is None or not self.confirm_delete(activity):
            return
        try:
            delete_activity(self.connection, self.library, activity.id, self.move_to_trash)
        except SweetspotError as error:
            self._warn(error)
        self.on_changed()
