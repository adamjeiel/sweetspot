# SPDX-License-Identifier: GPL-3.0-only
"""Choose the data, ask a question, read the answer."""

import sqlite3
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.activity import Activity
from sweetspot.core.errors import SweetspotError
from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.services.assistant import (
    FIELDS,
    MODELS,
    Config,
    data_text,
    load_config,
    remove_config,
    save_config,
    selected_activities,
)
from sweetspot.services.dashboard import all_activities
from sweetspot.ui import dialogs
from sweetspot.ui.chat import Chat
from sweetspot.ui.formatting import full_date
from sweetspot.ui.kit import Panel, button, field, line_label
from sweetspot.ui.widgets import label

PERIODS = (None, 30, 90, 365)


def answer_html(text: str) -> str:
    """Show the AI's markdown, without raw HTML and without loading any picture."""
    document = QTextDocument()
    features = (
        QTextDocument.MarkdownFeature.MarkdownDialectGitHub
        | QTextDocument.MarkdownFeature.MarkdownNoHTML
    )
    document.setMarkdown(text.replace("![", "["), features)
    return document.toHtml()


class AssistantPage(QWidget):
    """Data on the left, conversation on the right."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        data_folder: Path,
        language: str,
        today: date,
        chat: Chat,
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.connection = connection
        self.data_folder = data_folder
        self.language = language
        self.today = today
        self.chat = chat
        self.on_changed = on_changed
        self.config: Config | None = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        layout.addWidget(self._left_column())
        layout.addLayout(self._conversation(), 1)
        chat.changed.connect(self.show_chat)
        self.refresh()
        self.show_chat()

    def _left_column(self) -> QScrollArea:
        holder = QWidget()
        holder.setObjectName("page")
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        column.addWidget(self._connection_panel())
        column.addWidget(self._data_panel())
        column.addStretch()
        area = QScrollArea()
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidgetResizable(True)
        area.setWidget(holder)
        area.setFixedWidth(330)
        return area

    def _connection_panel(self) -> Panel:
        panel = Panel("Google Gemini")
        self.setup = QWidget()
        inside = QVBoxLayout(self.setup)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.addWidget(label(tr("assistant.key_help"), "muted"))
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        inside.addWidget(field(tr("assistant.key"), self.key))
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.addItems(list(MODELS))
        inside.addWidget(field(tr("assistant.model"), self.model))
        inside.addWidget(label(tr("assistant.terms"), "muted"))
        inside.addWidget(button("common.save", self.save_key, "primary"))
        panel.body.addWidget(self.setup)
        self.ready = QWidget()
        row = QHBoxLayout(self.ready)
        row.setContentsMargins(0, 0, 0, 0)
        self.ready_text = label()
        row.addWidget(self.ready_text, 1)
        row.addWidget(button("assistant.remove_key", self.remove_key))
        panel.body.addWidget(self.ready)
        return panel

    def _data_panel(self) -> Panel:
        panel = Panel(tr("assistant.data"))
        self.ride = QComboBox()
        self.period = QComboBox()
        for days in PERIODS:
            text = tr("assistant.any_time") if days is None else tr("assistant.days", days=days)
            self.period.addItem(text, days)
        self.period.setCurrentIndex(PERIODS.index(self.chat.selection.days))
        panel.body.addWidget(field(tr("assistant.about"), self.ride))
        self.period_field = field(tr("assistant.period"), self.period)
        panel.body.addWidget(self.period_field)
        grid = QGridLayout()
        self.boxes: dict[str, QCheckBox] = {}
        for index, name in enumerate(FIELDS):
            box = QCheckBox(tr(f"assistant.field.{name}"))
            box.setChecked(name in self.chat.selection.fields)
            box.toggled.connect(lambda _: self._selection_changed())
            grid.addWidget(box, index // 2, index % 2)
            self.boxes[name] = box
        panel.body.addLayout(grid)
        self.summary = label(name="muted")
        panel.body.addWidget(self.summary)
        panel.body.addWidget(button("assistant.preview", self.preview))
        self.ride.currentIndexChanged.connect(lambda _: self._selection_changed())
        self.period.currentIndexChanged.connect(lambda _: self._selection_changed())
        return panel

    def _conversation(self) -> QVBoxLayout:
        column = QVBoxLayout()
        column.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(line_label(tr("assistant.title"), "title"))
        top.addStretch()
        top.addWidget(button("assistant.new", self.chat.clear))
        column.addLayout(top)
        holder = QWidget()
        holder.setObjectName("page")
        self.messages = QVBoxLayout(holder)
        self.messages.setContentsMargins(0, 0, 0, 0)
        self.messages.setSpacing(10)
        self.messages.addStretch()
        self.history = QScrollArea()
        self.history.setFrameShape(QFrame.Shape.NoFrame)
        self.history.setWidgetResizable(True)
        self.history.setWidget(holder)
        column.addWidget(self.history, 1)
        self.bubbles: list[QLabel] = []
        self.status = label(name="muted")
        column.addWidget(self.status)
        self.question = QPlainTextEdit(self.chat.draft)
        self.question.setPlaceholderText(tr("assistant.placeholder"))
        self.question.setFixedHeight(72)
        self.question.setTabChangesFocus(True)
        self.question.textChanged.connect(self._keep_draft)
        self.send_button = button("assistant.send", self.send, "primary")
        row = QHBoxLayout()
        row.addWidget(self.question, 1)
        row.addWidget(self.send_button, 0, Qt.AlignmentFlag.AlignBottom)
        column.addLayout(row)
        return column

    def _keep_draft(self) -> None:
        self.chat.draft = self.question.toPlainText()

    def refresh(self) -> None:
        """Follow the library and the key file."""
        self.config = load_config(self.data_folder)
        self.setup.setVisible(self.config is None)
        self.ready.setVisible(self.config is not None)
        if self.config is not None:
            self.ready_text.setText(tr("assistant.ready", model=self.config.model))
        wanted = self.chat.selection.activity_id
        self.ride.blockSignals(True)
        self.ride.clear()
        self.ride.addItem(tr("assistant.all_rides"), None)
        for ride in sorted(all_activities(self.connection), key=lambda a: a.start_time_utc)[::-1]:
            day = full_date(local_date(ride), self.language)
            self.ride.addItem(f"{day} · {ride.title}", ride.id)
        self.ride.setCurrentIndex(max(self.ride.findData(wanted), 0))
        self.ride.blockSignals(False)
        self._selection_changed()

    def choose_ride(self, activity_id: int) -> None:
        self.ride.setCurrentIndex(max(self.ride.findData(activity_id), 0))

    def _selection_changed(self) -> None:
        self.chat.selection = replace(
            self.chat.selection,
            activity_id=self.ride.currentData(),
            days=self.period.currentData(),
            fields=tuple(name for name, box in self.boxes.items() if box.isChecked()),
        )
        self.period_field.setVisible(self.chat.selection.activity_id is None)
        count = len(self._activities())
        self.summary.setText(tr("assistant.summary", rides=count, chars=len(self.data())))
        self._show_send()

    def _activities(self) -> list[Activity]:
        return selected_activities(self.connection, self.chat.selection, self.today)

    def data(self) -> str:
        return data_text(self._activities(), self.chat.selection.fields)

    def preview(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("assistant.preview"))
        dialog.resize(640, 440)
        text = QPlainTextEdit(self.data())
        text.setReadOnly(True)
        layout = QVBoxLayout(dialog)
        layout.addWidget(text)
        layout.addWidget(button("common.close", dialog.reject, "primary"))
        dialog.exec()

    def save_key(self) -> None:
        try:
            save_config(self.data_folder, self.key.text(), self.model.currentText())
        except SweetspotError as error:
            self.status.setText(tr(error.message_key))
            return
        self.key.clear()
        self.status.setText("")
        self.refresh()
        self.on_changed()

    def remove_key(self) -> None:
        try:
            remove_config(self.data_folder)
        except SweetspotError as error:
            self.status.setText(tr(error.message_key))
            return
        self.chat.clear()
        self.refresh()
        self.on_changed()

    def _confirmed(self, data: str) -> bool:
        """Ask once per set of data, before it leaves the computer."""
        if data == self.chat.accepted_data:
            return True
        rides = len(self._activities())
        fields = ", ".join(tr(f"assistant.field.{name}") for name in self.chat.selection.fields)
        text = tr("assistant.confirm", rides=rides, fields=fields or "—")
        if not dialogs.confirm(self, text, tr("assistant.send")):
            return False
        self.chat.accepted_data = data
        return True

    def send(self) -> None:
        question = self.question.toPlainText().strip()
        if not question or self.chat.waiting or self.config is None:
            return
        data = self.data()
        if self._confirmed(data):
            self.question.clear()
            self.chat.ask(self.config, data, question, self.language)

    def _show_send(self) -> None:
        self.send_button.setEnabled(self.config is not None and not self.chat.waiting)

    def show_chat(self) -> None:
        for bubble in self.bubbles:
            self.messages.removeWidget(bubble)
            bubble.hide()
            bubble.deleteLater()
        self.bubbles = [self._bubble(role, text) for role, text in self.chat.turns]
        for bubble in self.bubbles:
            self.messages.insertWidget(self.messages.count() - 1, bubble)
        if self.chat.waiting:
            self.status.setText(tr("assistant.waiting"))
        else:
            self.status.setText(tr(self.chat.error) if self.chat.error else "")
        if self.chat.unanswered and not self.question.toPlainText():
            self.question.setPlainText(self.chat.unanswered)
        self._show_send()
        bar = self.history.verticalScrollBar()
        QTimer.singleShot(0, self, lambda: bar.setValue(bar.maximum()))

    def _bubble(self, role: str, text: str) -> QLabel:
        bubble = QLabel()
        bubble.setObjectName("bubbleUser" if role == "user" else "bubbleAi")
        bubble.setWordWrap(True)
        bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if role == "user":
            bubble.setTextFormat(Qt.TextFormat.PlainText)
            bubble.setText(text)
        else:
            bubble.setTextFormat(Qt.TextFormat.RichText)
            bubble.setText(answer_html(text))
        return bubble
