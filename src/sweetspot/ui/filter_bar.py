# SPDX-License-Identifier: GPL-3.0-only
"""Search field, modality and date range above the library."""

from datetime import date

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QHBoxLayout, QLineEdit, QWidget

from sweetspot.core.activity import Modality
from sweetspot.core.filters import Filters
from sweetspot.i18n.translator import tr


class OptionalDate(QWidget):
    """A date that only counts when its box is checked."""

    changed = Signal()

    def __init__(self, text: str, initial: date) -> None:
        super().__init__()
        self.enabled = QCheckBox(text)
        self.edit = QDateEdit(QDate(initial.year, initial.month, initial.day))
        self.edit.setCalendarPopup(True)
        self.edit.setDisplayFormat("dd/MM/yyyy" if tr("date.order") == "dmy" else "yyyy-MM-dd")
        self.edit.setAccessibleName(text)
        self.edit.setEnabled(False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.enabled)
        layout.addWidget(self.edit)
        self.enabled.toggled.connect(self.edit.setEnabled)
        self.enabled.toggled.connect(self.changed)
        self.edit.dateChanged.connect(self.changed)

    def value(self) -> date | None:
        if not self.enabled.isChecked():
            return None
        chosen = self.edit.date()
        return date(chosen.year(), chosen.month(), chosen.day())


class FilterBar(QWidget):
    """Announces every change, so the list updates while the user types."""

    changed = Signal()

    def __init__(self, today: date) -> None:
        super().__init__()
        self.text = QLineEdit()
        self.text.setPlaceholderText(tr("library.search"))
        self.text.setClearButtonEnabled(True)
        self.modality = QComboBox()
        self.modality.addItem(tr("library.all_modalities"), None)
        for modality in Modality:
            self.modality.addItem(tr(f"modality.{modality}"), modality)
        self.first_day = OptionalDate(tr("library.from"), date(today.year, 1, 1))
        self.last_day = OptionalDate(tr("library.to"), today)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.text, 1)
        for widget in (self.modality, self.first_day, self.last_day):
            layout.addWidget(widget)
        self.text.textChanged.connect(self.changed)
        self.modality.currentIndexChanged.connect(self.changed)
        self.first_day.changed.connect(self.changed)
        self.last_day.changed.connect(self.changed)

    def filters(self) -> Filters:
        chosen = self.modality.currentData()
        return Filters(
            text=self.text.text(),
            modality=None if chosen is None else Modality(chosen),
            first_day=self.first_day.value(),
            last_day=self.last_day.value(),
        )
