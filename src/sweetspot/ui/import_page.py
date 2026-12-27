# SPDX-License-Identifier: GPL-3.0-only
"""Choose files, review them, then import the ones the user marked."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.activity import Modality
from sweetspot.i18n.translator import tr
from sweetspot.services.import_batch import BatchItem, Choice, prepare_batch, save_batch
from sweetspot.ui.drop_zone import DropZone
from sweetspot.ui.formatting import MISSING, full_date, kilometers
from sweetspot.ui.periods import GridBackground
from sweetspot.ui.widgets import label

COLUMNS = ("file", "date", "distance", "modality", "status")
FILE, DATE, DISTANCE, MODALITY, STATUS = range(len(COLUMNS))


def warnings_of(item: BatchItem) -> list[str]:
    """Reasons to look twice before importing a valid file."""
    checks = (
        (item.suspected_indoor, "import.warning_indoor"),
        (item.needs_cycling_confirmation, "import.warning_no_type"),
        (bool(item.similar_saved or item.similar_in_batch), "import.warning_similar"),
    )
    return [tr(key) for applies, key in checks if applies]


def modality_box() -> QComboBox:
    """Starts empty, so a modality is never guessed."""
    box = QComboBox()
    box.addItem(tr("import.choose_modality"), None)
    for modality in Modality:
        box.addItem(tr(f"modality.{modality}"), modality)
    return box


class ImportPage(GridBackground):
    """A review table between choosing and saving."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        language: str,
        on_imported: Callable[[], None],
    ) -> None:
        super().__init__()
        self.setObjectName("page")
        self.connection = connection
        self.library = library
        self.language = language
        self.on_imported = on_imported
        self.items: list[BatchItem] = []
        self.choose = QPushButton(tr("import.choose_files"))
        self.choose.clicked.connect(self._choose_files)
        self.for_all = modality_box()
        self.for_all.currentIndexChanged.connect(self._apply_to_all)
        self.save_button = QPushButton(tr("import.save"))
        self.save_button.setObjectName("primary")
        self.save_button.clicked.connect(self.save)
        self.table = self._build_table()
        self.message = label(name="good")
        self.zone = DropZone(self.choose)
        self.zone.dropped.connect(self.load)
        self._build_layout()
        self._update_button()

    def _build_table(self) -> QTableWidget:
        table = QTableWidget(0, len(COLUMNS))
        table.setHorizontalHeaderLabels([tr(f"import.column_{name}") for name in COLUMNS])
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(40)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(STATUS, QHeaderView.ResizeMode.Stretch)
        table.itemChanged.connect(self._update_button)
        return table

    def _build_layout(self) -> None:
        # Shown only after files are chosen, so the first view stays clean.
        self.review = QWidget()
        for_all = label(tr("import.for_all"))
        for_all.setWordWrap(False)
        top = QHBoxLayout()
        top.addWidget(self.message, 1)
        top.addWidget(for_all)
        top.addWidget(self.for_all)
        review = QVBoxLayout(self.review)
        review.setContentsMargins(0, 0, 0, 0)
        review.addLayout(top)
        review.addWidget(self.table)
        review.addWidget(self.save_button, alignment=Qt.AlignmentFlag.AlignRight)
        self.review.hide()
        rule = QFrame()
        rule.setObjectName("rule")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addWidget(label(tr("import.kicker"), "kicker"))
        layout.addWidget(label(tr("nav.import"), "title"))
        layout.addWidget(rule)
        layout.addWidget(self.zone)
        layout.addWidget(self.review, 1)
        layout.addStretch()

    def _choose_files(self) -> None:
        names, _ = QFileDialog.getOpenFileNames(
            self, tr("import.choose_files"), "", "GPX (*.gpx *.GPX)"
        )
        if names:
            self.load([Path(name) for name in names])

    def load(self, paths: list[Path]) -> None:
        """Check the files and list them. Nothing is saved yet."""
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            self.items = prepare_batch(self.connection, paths)
        finally:
            QApplication.restoreOverrideCursor()
        self.table.setRowCount(0)
        self.for_all.setCurrentIndex(0)
        for row, item in enumerate(self.items):
            self.table.insertRow(row)
            self._fill_row(row, item)
        self.message.setText(tr("import.review"))
        self.review.setVisible(bool(self.items))
        self._update_button()

    def _fill_row(self, row: int, item: BatchItem) -> None:
        name = QTableWidgetItem(item.title or item.path.name)
        name.setToolTip(str(item.path))
        date_text = full_date(item.day, self.language) if item.day else MISSING
        distance = MISSING if item.error else f"{kilometers(item.distance_m, self.language)} km"
        if item.error:
            status = tr(item.error.message_key, **item.error.params)
        else:
            warnings = warnings_of(item)
            status = " ".join(warnings) or tr("import.ready")
            # A file with a warning is only imported if the user marks it.
            name.setFlags(name.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            name.setCheckState(Qt.CheckState.Unchecked if warnings else Qt.CheckState.Checked)
            box = modality_box()
            box.currentIndexChanged.connect(self._update_button)
            self.table.setCellWidget(row, MODALITY, box)
        for column, cell in (
            (FILE, name),
            (DATE, QTableWidgetItem(date_text)),
            (DISTANCE, QTableWidgetItem(distance)),
            (STATUS, QTableWidgetItem(status)),
        ):
            cell.setToolTip(cell.toolTip() or cell.text())
            self.table.setItem(row, column, cell)

    def _apply_to_all(self) -> None:
        if self.for_all.currentData() is None:
            return
        for row in range(self.table.rowCount()):
            box = self.table.cellWidget(row, MODALITY)
            if isinstance(box, QComboBox):
                box.setCurrentIndex(self.for_all.currentIndex())

    def _marked(self) -> list[tuple[BatchItem, Modality | None]]:
        marked = []
        for row, item in enumerate(self.items):
            cell = self.table.item(row, FILE)
            box = self.table.cellWidget(row, MODALITY)
            if cell and isinstance(box, QComboBox) and cell.checkState() == Qt.CheckState.Checked:
                data = box.currentData()
                marked.append((item, None if data is None else Modality(data)))
        return marked

    def _update_button(self) -> None:
        marked = self._marked()
        self.save_button.setEnabled(bool(marked) and all(m for _, m in marked))

    def save(self) -> None:
        """Import the marked files and show what happened to each."""
        choices = [Choice(i.path, i.file_hash, m) for i, m in self._marked() if m]
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            results = save_batch(self.connection, self.library, choices)
        finally:
            QApplication.restoreOverrideCursor()
        rows = {item.path: row for row, item in enumerate(self.items) if not item.error}
        for result in results:
            row = rows[result.path]
            error = result.error
            text = tr(error.message_key, **error.params) if error else tr("import.saved")
            cell = self.table.item(row, STATUS)
            if cell:
                cell.setText(text)
                cell.setToolTip(text)
            # A finished row cannot be sent twice.
            self.table.removeCellWidget(row, MODALITY)
        saved = sum(result.activity is not None for result in results)
        self.message.setText(tr("import.summary", saved=saved, total=len(results)))
        self._update_button()
        self.on_imported()
