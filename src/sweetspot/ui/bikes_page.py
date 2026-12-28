# SPDX-License-Identifier: GPL-3.0-only
"""Bikes, their specs and what maintenance is coming."""

import sqlite3
from collections.abc import Callable
from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.activity import Modality
from sweetspot.core.equipment import (
    BIKE_WEIGHT_KG_RANGE,
    TYRE_PRESSURE_PSI_RANGE,
    TYRE_WIDTH_MM_RANGE,
    Bike,
    Handlebar,
    Task,
    TaskState,
    Tread,
    TyreType,
)
from sweetspot.core.errors import InvalidEquipmentError
from sweetspot.i18n.translator import tr
from sweetspot.services import equipment
from sweetspot.ui import dialogs
from sweetspot.ui.formatting import kilometers, number
from sweetspot.ui.icons import pixmap
from sweetspot.ui.kit import NumberBox, Panel, Pill, button, field, line_label, section, separator
from sweetspot.ui.periods import Page
from sweetspot.ui.theme import TEAL_DARK
from sweetspot.ui.widgets import label

TEXTS = ("name", "model", "frame", "size", "tyre_model", "notes")
CHOICES = {"kind": Modality, "handlebar": Handlebar, "tyre_type": TyreType, "tread": Tread}
NUMBERS = {
    "weight_kg": (BIKE_WEIGHT_KG_RANGE, "kg"),
    "tyre_width_mm": (TYRE_WIDTH_MM_RANGE, "mm"),
    "tyre_pressure_psi": (TYRE_PRESSURE_PSI_RANGE, "psi"),
}
ORDER = (
    "name", "kind", "model", "frame", "size", "handlebar", "weight_kg",
    "tyre_model", "tyre_type", "tread", "tyre_width_mm", "tyre_pressure_psi", "notes",
)  # fmt: skip


def _choice_key(field: str, value: str) -> str:
    return f"modality.{value}" if field == "kind" else f"bikes.{field}.{value}"


def _row(*widgets: QWidget) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    return row


class BikesPage(Page):
    """Pick a bike to edit it, or add one."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        language: str,
        today: date,
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.connection = connection
        self.language = language
        self.today = today
        self.on_changed = on_changed
        self.shown = Bike(None, "")  # what the form was filled from
        self.states: list[TaskState] = []
        self._add_title()
        self._add_summary()
        self._add_form()
        self._add_maintenance()
        self.body.addStretch()
        self.refresh()

    def _add_title(self) -> None:
        self.message = Pill()
        self.picker = QComboBox()
        self.picker.setAccessibleName(tr("nav.bikes"))
        self.picker.setMinimumWidth(210)
        self.picker.setPlaceholderText(tr("bikes.new"))
        self.picker.activated.connect(lambda _: self.choose(self.picker.currentData()))
        row = QHBoxLayout()
        row.addWidget(line_label(tr("nav.bikes"), "title"))
        row.addWidget(self.message)
        row.addStretch()
        row.addWidget(self.picker)
        row.addWidget(button("bikes.add", lambda: self.choose(None)))
        self.body.addLayout(row)

    def _add_summary(self) -> None:
        """The chosen bike at a glance."""
        self.summary = QFrame()
        self.summary.setObjectName("panel")
        layout = QVBoxLayout(self.summary)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)
        top = QHBoxLayout()
        top.setSpacing(12)
        picture = QLabel()
        picture.setObjectName("chip")
        picture.setPixmap(pixmap("bike", TEAL_DARK).scaled(
            26, 26, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))  # fmt: skip
        picture.setFixedSize(42, 42)
        picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(picture)
        text = QVBoxLayout()
        text.setSpacing(2)
        name_row = QHBoxLayout()
        self.summary_name = line_label("", "section")
        self.default_tag = line_label(tr("bikes.default_tag"), "chipGold")
        name_row.addWidget(self.summary_name)
        name_row.addWidget(self.default_tag)
        name_row.addStretch()
        text.addLayout(name_row)
        self.summary_detail = label(name="muted")
        text.addWidget(self.summary_detail)
        top.addLayout(text, 1)
        layout.addLayout(top)
        stats = QHBoxLayout()
        stats.setSpacing(18)
        self.stats: dict[str, QLabel] = {}
        for key in ("distance", "weight", "tyres", "frame"):
            column = QVBoxLayout()
            column.setSpacing(2)
            column.addWidget(line_label(tr(f"bikes.stat_{key}").upper(), "metricTitle"))
            self.stats[key] = line_label("—", "tileSmall")
            column.addWidget(self.stats[key])
            if self.stats.__len__() > 1:
                stats.addWidget(separator("vline"))
            stats.addLayout(column)
        stats.addStretch()
        layout.addLayout(stats)
        self.body.addWidget(self.summary)

    def _inputs(self) -> dict[str, QWidget]:
        self.texts = {name: QLineEdit() for name in TEXTS}
        self.texts["notes"].setPlaceholderText(tr("bikes.notes_hint"))
        self.choices: dict[str, QComboBox] = {}
        for name, values in CHOICES.items():
            combo = QComboBox()
            for value in values:
                combo.addItem(tr(_choice_key(name, value)), value)
            self.choices[name] = combo
        self.numbers: dict[str, QDoubleSpinBox] = {}
        for name, ((low, high), _) in NUMBERS.items():
            spin = NumberBox()
            spin.setDecimals(1 if name == "weight_kg" else 0)
            spin.setRange(low - 1, high)  # the value below the range is "not informed"
            spin.setSpecialValueText("—")
            self.numbers[name] = spin
        return {**self.texts, **self.choices, **self.numbers}

    def _add_form(self) -> None:
        panel = Panel(tr("bikes.specs"), tr("bikes.local_record"))
        widgets = self._inputs()

        def add_grid(places: tuple[tuple[str, int, int, int], ...]) -> None:
            grid = QGridLayout()
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(10)
            for name, row, column, span in places:
                grid.addWidget(field(tr(f"bikes.{name}"), widgets[name]), row, column, 1, span)
            for column in range(12):
                grid.setColumnStretch(column, 1)
            panel.body.addLayout(grid)

        panel.body.addWidget(section(tr("bikes.group_frame")))
        add_grid(
            (
                ("name", 0, 0, 6),
                ("kind", 0, 6, 6),
                ("model", 1, 0, 6),
                ("frame", 1, 6, 6),
                ("size", 2, 0, 6),
                ("handlebar", 2, 6, 6),
            )  # fmt: skip
        )
        panel.body.addWidget(section(tr("bikes.group_wheels")))
        add_grid(
            (
                ("weight_kg", 0, 0, 4),
                ("tyre_model", 0, 4, 8),
                ("tyre_type", 1, 0, 4),
                ("tread", 1, 4, 4),
                ("tyre_width_mm", 1, 8, 2),
                ("tyre_pressure_psi", 1, 10, 2),
                ("notes", 2, 0, 12),
            )  # fmt: skip
        )
        self.is_default = QCheckBox(tr("bikes.is_default"))
        panel.body.addWidget(self.is_default)
        panel.body.addWidget(separator())
        self.delete_button = button("bikes.delete", self.delete, "danger")
        self.assign_button = button("bikes.assign", self.assign)
        actions = QHBoxLayout()
        actions.addWidget(button("common.save", self.save, "primary"))
        actions.addWidget(self.assign_button)
        actions.addStretch()
        actions.addWidget(self.delete_button)
        panel.body.addLayout(actions)
        self.body.addWidget(panel)

    def _add_maintenance(self) -> None:
        self.maintenance = Panel(tr("bikes.maintenance"))
        layout = self.maintenance.body
        self.task_list = QVBoxLayout()
        layout.addLayout(self.task_list)
        self.task_title = QLineEdit()
        self.task_title.setPlaceholderText(tr("bikes.task_title"))
        self.task_title.setMinimumWidth(220)
        self.task_km = QSpinBox()
        self.task_km.setRange(0, 100_000)
        self.task_km.setSingleStep(100)
        self.task_km.setSuffix(" km")
        self.task_days = QSpinBox()
        self.task_days.setRange(0, 3650)
        self.task_days.setSingleStep(30)
        self.task_days.setSuffix(f" {tr('bikes.days')}")
        self.task_done_on = QDateEdit(QDate(self.today.year, self.today.month, self.today.day))
        self.task_done_on.setCalendarPopup(True)
        self.task_done_on.setDisplayFormat("yyyy-MM-dd" if self.language == "en" else "dd/MM/yyyy")
        layout.addWidget(label(tr("bikes.task_help"), "muted"))
        layout.addWidget(_row(self.task_title, self.task_km, self.task_days))
        layout.addWidget(
            _row(
                label(tr("bikes.last_done")),
                self.task_done_on,
                button("bikes.add_task", self.add_task),
            )
        )
        self.body.addWidget(self.maintenance)

    def _show_summary(self, meters: float) -> None:
        bike, language = self.shown, self.language
        self.summary_name.setText(bike.name)
        self.default_tag.setVisible(bike.is_default)
        parts = [bike.model, tr(f"modality.{bike.kind}")]
        if bike.size:
            parts.append(tr("bikes.size_value", size=bike.size))
        self.summary_detail.setText("  •  ".join(p for p in parts if p))
        weight = f"{number(bike.weight_kg, language, 1)} kg" if bike.weight_kg else "—"
        width = f"{bike.tyre_width_mm} mm" if bike.tyre_width_mm else "—"
        pressure = f"{bike.tyre_pressure_psi} psi" if bike.tyre_pressure_psi else "—"
        handlebar = tr(f"bikes.handlebar.{bike.handlebar}")
        self.stats["distance"].setText(f"{kilometers(meters, language)} km")
        self.stats["weight"].setText(weight)
        self.stats["tyres"].setText(f"{width} / {pressure}")
        self.stats["frame"].setText(f"{bike.frame or '—'} / {handlebar}")

    def refresh(self) -> None:
        """Read the bikes again; keep what is being typed if the bike did not change."""
        bikes = equipment.list_bikes(self.connection)
        current = next((b for b in bikes if b.id == self.shown.id), None)
        if current is None:
            current = bikes[0] if bikes else Bike(None, "")
        self.picker.clear()
        for bike in bikes:
            meters = equipment.bike_distance_m(self.connection, bike.id or 0)
            self.picker.addItem(f"{bike.name} — {kilometers(meters, self.language)} km", bike.id)
        self.picker.setCurrentIndex(self.picker.findData(current.id))
        if current != self.shown or current.id is None and not self.texts["name"].text():
            self._fill(current)
        self._show_usage()

    def choose(self, bike_id: int | None) -> None:
        bikes = equipment.list_bikes(self.connection)
        self.message.setText("")
        self._fill(next((b for b in bikes if b.id == bike_id), Bike(None, "")))
        self.picker.setCurrentIndex(self.picker.findData(bike_id))
        self._show_usage()

    def _fill(self, bike: Bike) -> None:
        self.shown = bike
        for name, edit in self.texts.items():
            edit.setText(getattr(bike, name))
        for name, combo in self.choices.items():
            combo.setCurrentIndex(combo.findData(getattr(bike, name)))
        for name, spin in self.numbers.items():
            spin.setValue(getattr(bike, name) or spin.minimum())
        self.is_default.setChecked(bike.is_default)

    def _number(self, name: str) -> float:
        spin = self.numbers[name]
        return 0.0 if spin.value() == spin.minimum() else round(spin.value(), 1)

    def _form_bike(self) -> Bike:
        return Bike(
            self.shown.id,
            name=self.texts["name"].text().strip(),
            kind=Modality(self.choices["kind"].currentData()),
            model=self.texts["model"].text().strip(),
            frame=self.texts["frame"].text().strip(),
            handlebar=Handlebar(self.choices["handlebar"].currentData()),
            size=self.texts["size"].text().strip(),
            weight_kg=self._number("weight_kg"),
            tyre_model=self.texts["tyre_model"].text().strip(),
            tyre_type=TyreType(self.choices["tyre_type"].currentData()),
            tread=Tread(self.choices["tread"].currentData()),
            tyre_width_mm=int(self._number("tyre_width_mm")),
            tyre_pressure_psi=int(self._number("tyre_pressure_psi")),
            notes=self.texts["notes"].text().strip(),
            is_default=self.is_default.isChecked(),
        )

    def save(self) -> None:
        try:
            saved = equipment.save_bike(self.connection, self._form_bike())
        except InvalidEquipmentError as error:
            self.message.setText(tr(error.message_key))
            return
        self._fill(saved)
        self.message.setText(tr("settings.saved"))
        self.on_changed()

    def delete(self) -> None:
        question = tr("bikes.confirm_delete", name=self.shown.name)
        if self.shown.id is None or not dialogs.confirm(self, question, tr("bikes.delete")):
            return
        equipment.delete_bike(self.connection, self.shown.id)
        self.shown = Bike(None, "")
        self.texts["name"].clear()
        self.message.setText("")
        self.on_changed()

    def assign(self) -> None:
        if self.shown.id is None:
            return
        question = tr("bikes.confirm_assign", name=self.shown.name)
        if not dialogs.confirm(self, question, tr("bikes.assign")):
            return
        count = equipment.assign_rides_without_bike(self.connection, self.shown.id)
        self.message.setText(tr("bikes.assigned", count=count))
        self.on_changed()

    def _show_usage(self) -> None:
        """The total distance and the tasks of the bike on screen."""
        bike_id = self.shown.id
        for widget in (self.delete_button, self.assign_button, self.maintenance, self.summary):
            widget.setVisible(bike_id is not None)
        while self.task_list.count():
            item = self.task_list.takeAt(0)
            row = item.widget() if item else None
            if row is not None:
                row.hide()
                row.deleteLater()
        self.task_rows: list[str] = []
        if bike_id is None:
            return
        self._show_summary(equipment.bike_distance_m(self.connection, bike_id))
        self.states = equipment.task_states(self.connection, bike_id, self.today)
        for state in self.states:
            self._add_task_row(state)

    def _state_text(self, state: TaskState) -> str:
        parts = []
        if state.km_left is not None:
            key = "bikes.km_over" if state.km_left <= 0 else "bikes.km_left"
            parts.append(tr(key, value=number(abs(state.km_left), self.language)))
        if state.days_left is not None:
            key = "bikes.days_over" if state.days_left <= 0 else "bikes.days_left"
            parts.append(tr(key, value=abs(state.days_left)))
        return " · ".join(parts)

    def _add_task_row(self, state: TaskState) -> None:
        task_id = state.task.id or 0
        mark = "⚠ " if state.is_due else ""
        text = f"{mark}{state.task.title}: {self._state_text(state)}"
        self.task_rows.append(text)
        line = label(text, "figure" if state.is_due else "")
        line.setTextFormat(Qt.TextFormat.PlainText)
        self.task_list.addWidget(
            _row(
                line,
                button("bikes.done_today", lambda: self.mark_done(task_id)),
                button("bikes.remove_task", lambda: self.remove_task(task_id)),
            )
        )
        line.setWordWrap(False)

    def add_task(self) -> None:
        if self.shown.id is None:
            return
        day = self.task_done_on.date()
        task = Task(
            None,
            self.shown.id,
            self.task_title.text(),
            self.task_km.value(),
            self.task_days.value(),
            date(day.year(), day.month(), day.day()),
        )
        try:
            equipment.add_task(self.connection, task)
        except InvalidEquipmentError as error:
            self.message.setText(tr(error.message_key))
            return
        self.task_title.clear()
        self.message.setText("")
        self._show_usage()

    def mark_done(self, task_id: int) -> None:
        equipment.set_task_done(self.connection, task_id, self.today)
        self._show_usage()

    def remove_task(self, task_id: int) -> None:
        if dialogs.confirm(self, tr("bikes.confirm_remove_task"), tr("bikes.remove_task")):
            equipment.delete_task(self.connection, task_id)
            self._show_usage()
