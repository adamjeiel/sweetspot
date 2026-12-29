# SPDX-License-Identifier: GPL-3.0-only
"""Ready-made and personal workouts, edited as a list of blocks."""

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)

from sweetspot.core.errors import InvalidWorkoutError
from sweetspot.core.workout import (
    PERCENT_RANGE,
    REPEAT_RANGE,
    SECONDS_RANGE,
    TEMPLATES,
    Block,
    Workout,
    duration_s,
    intervals,
    planned_load,
)
from sweetspot.i18n.translator import tr
from sweetspot.services import workouts
from sweetspot.services.settings import FTP_W_RANGE
from sweetspot.ui import dialogs, theme
from sweetspot.ui.formatting import duration, number
from sweetspot.ui.icons import pixmap
from sweetspot.ui.kit import NumberBox, Panel, Pill, Tile, button, field, line_label, separator
from sweetspot.ui.periods import Page
from sweetspot.ui.widgets import label
from sweetspot.ui.workout_chart import (
    HARD_PCT,
    ProfileChart,
    easy_color,
    tempo_color,
)

HEADERS = ("repeat", "work_min", "work_pct", "rest_min", "rest_pct")
NEW = "new"


def _minutes(seconds: int) -> NumberBox:
    box = NumberBox()
    box.setDecimals(2)
    box.setSingleStep(0.5)
    box.setRange(0, SECONDS_RANGE[1] / 60)
    box.setValue(seconds / 60)
    box.setFixedWidth(78)
    return box


def _whole(value: int, limits: tuple[int, int]) -> QSpinBox:
    box = QSpinBox()
    box.setRange(*limits)
    box.setValue(value)
    box.setFixedWidth(68)
    return box


def _beside(*widgets: QWidget) -> QWidget:
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    return holder


class BlockRow:
    """The five fields of one block."""

    def __init__(self, block: Block) -> None:
        self.repeat = _whole(block.repeat, REPEAT_RANGE)
        self.work = _minutes(block.work_s)
        self.work_pct = _whole(block.work_pct, PERCENT_RANGE)
        self.rest = _minutes(block.rest_s)
        self.rest_pct = _whole(block.rest_pct, PERCENT_RANGE)
        self.remove = QPushButton(tr("bikes.remove_task"))
        self.work_watts = line_label("", "watts")
        self.rest_watts = line_label("", "watts")
        self.fields: tuple[QSpinBox | QDoubleSpinBox, ...] = (
            self.repeat, self.work, self.work_pct, self.rest, self.rest_pct,
        )  # fmt: skip
        self.cells: tuple[QWidget, ...] = (
            _beside(self.repeat, line_label("×", "watts")),
            _beside(self.work),
            _beside(self.work_pct, self.work_watts),
            _beside(self.rest),
            _beside(self.rest_pct, self.rest_watts),
            self.remove,
        )
        self.rule = separator()

    def block(self) -> Block:
        return Block(
            self.repeat.value(),
            round(self.work.value() * 60),
            self.work_pct.value(),
            round(self.rest.value() * 60),
            self.rest_pct.value(),
        )

    def show_watts(self, ftp_w: int) -> None:
        for spin, watts in ((self.work_pct, self.work_watts), (self.rest_pct, self.rest_watts)):
            watts.setText(f"{round(ftp_w * spin.value() / 100)} W" if ftp_w else "")
            name = "wattsHard" if spin.value() >= HARD_PCT else "watts"
            if watts.objectName() != name:
                watts.setObjectName(name)
                watts.style().unpolish(watts)
                watts.style().polish(watts)


class WorkoutsPage(Page):
    """A template is only a starting point: saving it creates a personal copy."""

    def __init__(self, connection: sqlite3.Connection, language: str) -> None:
        super().__init__()
        self.connection = connection
        self.language = language
        self.current: int | None = None  # id of the saved workout on screen
        self.rows: list[BlockRow] = []
        self._add_title()
        self._add_tiles()
        self._add_profile()
        self._add_names()
        self._add_blocks()
        self._add_text()
        self.body.addStretch()
        self._list()
        self.choose("t:sweet_spot")

    def _add_title(self) -> None:
        self.message = Pill()
        self.picker = QComboBox()
        self.picker.setAccessibleName(tr("nav.workouts"))
        self.picker.setMinimumWidth(220)
        self.picker.activated.connect(lambda _: self.choose(self.picker.currentData()))
        row = QHBoxLayout()
        row.addWidget(line_label(tr("nav.workouts"), "title"))
        row.addWidget(self.picker)
        row.addWidget(self.message)
        row.addStretch()
        self.body.addLayout(row)
        export = button("workouts.export", self.export, "accent")
        export.setIcon(QIcon(pixmap("download", theme.now.on_accent)))
        self.delete_button = button("workouts.delete", self.delete, "danger")
        actions = QHBoxLayout()
        actions.addWidget(button("workouts.add_block", lambda: self._add_row(Block())))
        actions.addWidget(button("common.save", self.save, "primary"))
        actions.addWidget(export)
        actions.addStretch()
        actions.addWidget(self.delete_button)
        self.body.addLayout(actions)

    def _add_tiles(self) -> None:
        self.tiles = {
            "duration": Tile(tr("workouts.duration"), tr("workouts.tag_time")),
            "load": Tile(tr("workouts.load"), tr("workouts.tag_load")),
            "intensity": Tile(tr("workouts.intensity"), "IF"),
            "ftp": Tile(tr("workouts.reference_ftp"), tr("workouts.tag_preview")),
        }
        # Only tries other numbers on screen; the profile keeps the real FTP.
        self.ftp = QSpinBox()
        self.ftp.setObjectName("ftpBox")
        self.ftp.setRange(0, FTP_W_RANGE[1])
        self.ftp.setSpecialValueText("—")
        self.ftp.setSuffix(" W")
        self.ftp.setAccessibleName(tr("workouts.reference_ftp"))
        self.ftp.setToolTip(tr("workouts.ftp_preview"))
        self.ftp.valueChanged.connect(lambda _: self._show_summary())
        self.tiles["ftp"].value.hide()
        self.tiles["ftp"].unit.hide()
        self.tiles["ftp"].row.insertWidget(0, self.ftp)
        row = QHBoxLayout()
        row.setSpacing(8)
        for tile in self.tiles.values():
            row.addWidget(tile, 1)
        self.body.addLayout(row)

    def _add_profile(self) -> None:
        panel = Panel(tr("workouts.profile"), tr("workouts.profile_note"))
        for color, key in (
            (easy_color(), "base"),
            (tempo_color(), "tempo"),
            (theme.now.accent, "hard"),
        ):
            legend = line_label(f"■ {tr(f'workouts.legend_{key}')}", "note")
            legend.setStyleSheet(f"color: {color if key != 'base' else theme.now.primary};")
            panel.head.addWidget(legend)
        self.chart = ProfileChart()
        panel.body.addWidget(self.chart)
        self.body.addWidget(panel)

    def _add_names(self) -> None:
        box = QFrame()
        box.setObjectName("panel")
        row = QHBoxLayout(box)
        row.setContentsMargins(15, 12, 15, 14)
        row.setSpacing(12)
        self.name = QLineEdit()
        self.notes = QLineEdit()
        self.notes.setPlaceholderText(tr("workouts.notes_hint"))
        row.addWidget(field(tr("workouts.name"), self.name, caps=True), 1)
        row.addWidget(field(tr("workouts.notes"), self.notes, caps=True), 1)
        self.body.addWidget(box)

    def _add_blocks(self) -> None:
        panel = Panel(tr("workouts.blocks"))
        self.count = panel.note
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(8)
        for column, key in enumerate((*HEADERS, "action")):
            self.grid.addWidget(line_label(tr(f"workouts.{key}").upper(), "metricTitle"), 0, column)
            self.grid.setColumnStretch(column, 0 if key == "action" else 1)
        panel.body.addLayout(self.grid)
        self.body.addWidget(panel)

    def _add_text(self) -> None:
        """The same workout as plain text, ready to paste somewhere."""
        box = QFrame()
        box.setObjectName("panel")
        row = QHBoxLayout(box)
        row.setContentsMargins(15, 12, 15, 12)
        self.summary = label(name="figure")
        row.addWidget(self.summary, 1)
        row.addWidget(button("workouts.copy", self.copy), 0, Qt.AlignmentFlag.AlignTop)
        self.body.addWidget(box)

    def copy(self) -> None:
        QApplication.clipboard().setText(f"{self.name.text()}\n{self.summary.text()}")
        self.message.setText(tr("workouts.copied"))

    def _list(self) -> None:
        self.picker.clear()
        for workout in workouts.list_workouts(self.connection):
            self.picker.addItem(workout.name, f"w:{workout.id}")
        for key in TEMPLATES:
            self.picker.addItem(tr("workouts.template", name=tr(f"workout.{key}")), f"t:{key}")
        self.picker.addItem(tr("workouts.new"), NEW)

    def refresh(self) -> None:
        """Read the list again, as after restoring a backup."""
        shown = self.picker.currentData()
        self._list()
        index = self.picker.findData(shown)
        if index < 0:
            self.choose("t:sweet_spot")
        else:
            self.picker.setCurrentIndex(index)

    def choose(self, choice: str) -> None:
        self.picker.setCurrentIndex(self.picker.findData(choice))
        self.message.setText("")
        kind, _, key = choice.partition(":")
        workout = Workout(None, "", (Block(),))
        if kind == "t":
            workout = Workout(None, tr(f"workout.{key}"), TEMPLATES[key])
        elif kind == "w":
            saved = workouts.list_workouts(self.connection)
            workout = next((w for w in saved if w.id == int(key)), workout)
        self.current = workout.id
        self.name.setText(workout.name)
        self.notes.setText(workout.notes)
        self.delete_button.setVisible(workout.id is not None)
        while self.rows:
            self._remove_row(self.rows[0])
        for block in workout.blocks:
            self._add_row(block)

    def _add_row(self, block: Block) -> None:
        row = BlockRow(block)
        self.rows.append(row)
        for spin, key in zip(row.fields, HEADERS, strict=True):
            spin.setAccessibleName(tr(f"workouts.{key}"))
            spin.valueChanged.connect(lambda _: self._show_summary())
        row.remove.clicked.connect(lambda: self._remove_row(row))
        self._place_rows()

    def _remove_row(self, row: BlockRow) -> None:
        self.rows.remove(row)
        for widget in (*row.cells, row.rule):
            self.grid.removeWidget(widget)
            widget.hide()
            widget.deleteLater()
        self._place_rows()

    def _place_rows(self) -> None:
        for index, row in enumerate(self.rows):
            line = 2 * index + 1
            self.grid.addWidget(row.rule, line, 0, 1, len(row.cells))
            for column, widget in enumerate(row.cells):
                self.grid.addWidget(widget, line + 1, column)
        self._show_summary()

    def workout(self) -> Workout:
        blocks = tuple(row.block() for row in self.rows)
        return Workout(self.current, self.name.text(), blocks, self.notes.text().strip())

    def show_ftp(self, ftp_w: int) -> None:
        self.ftp.setValue(ftp_w)
        self._show_summary()

    def _show_summary(self) -> None:
        """Totals, the drawing and, with an FTP, the watts of each block."""
        workout = self.workout()
        ftp = self.ftp.value()
        seconds = duration_s(workout)
        load = planned_load(workout)
        intensity = (load / (seconds / 36)) ** 0.5 if seconds else 0.0
        texts = {
            "duration": duration(seconds),
            "load": number(load, self.language),
            "intensity": number(intensity, self.language, 2),
        }
        for key, text in texts.items():
            self.tiles[key].show_value(text)
        for row in self.rows:
            row.show_watts(ftp)
        self.count.setText(tr("workouts.block_count", count=len(self.rows)))
        self.chart.show_intervals(list(intervals(workout)))
        lines = [tr("workouts.summary", **texts)]
        if not ftp:
            lines.append(tr("workouts.no_ftp"))
        for block in workout.blocks if ftp else ():
            text = self._target(block.repeat, block.work_s, block.work_pct)
            if block.rest_s:
                text += " + " + self._target(1, block.rest_s, block.rest_pct)
            lines.append(text)
        self.summary.setText("\n".join(lines))

    def _target(self, repeat: int, seconds: int, percent: int) -> str:
        minutes, rest = divmod(seconds, 60)
        length = f"{minutes}:{rest:02d}"
        times = f"{repeat} x " if repeat > 1 else ""
        return f"{times}{length} @ {round(self.ftp.value() * percent / 100)} W"

    def save(self) -> None:
        try:
            saved = workouts.save_workout(self.connection, self.workout())
        except InvalidWorkoutError as error:
            self.message.setText(tr(error.message_key))
            return
        self._list()
        self.choose(f"w:{saved.id}")
        self.message.setText(tr("settings.saved"))

    def delete(self) -> None:
        if self.current is None:
            return
        question = tr("workouts.confirm_delete", name=self.name.text())
        if not dialogs.confirm(self, question, tr("workouts.delete")):
            return
        workouts.delete_workout(self.connection, self.current)
        self._list()
        self.choose("t:sweet_spot")

    def export(self) -> None:
        """Save what is on screen as a file to take to another program or device."""
        workout = self.workout()
        if not workout.blocks:
            self.message.setText(tr("workouts.error_blocks"))
            return
        exporter = workouts.ZwoExporter()
        safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in workout.name).strip()
        destination = dialogs.ask_workout_to_save(self, (safe or "workout") + exporter.extension)
        if destination is None:
            return
        try:
            written = workouts.export_workout(workout, destination, exporter)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            return
        self.message.setText(tr("workouts.exported", path=written))
