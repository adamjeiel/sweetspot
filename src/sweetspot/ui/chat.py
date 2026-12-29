# SPDX-License-Identifier: GPL-3.0-only
"""The conversation with the AI. It outlives the screens, which a new theme replaces."""

import logging
import threading

from PySide6.QtCore import QObject, Signal

from sweetspot.core.errors import SweetspotError
from sweetspot.services.assistant import Config, Selection, answer

logger = logging.getLogger(__name__)


class Chat(QObject):
    """Kept in memory only: closing the app forgets it."""

    changed = Signal()
    _arrived = Signal(int, str, str)  # conversation, answer, error key

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.turns: list[tuple[str, str]] = []
        self.selection = Selection()
        self.accepted_data = ""  # the data the user agreed to send
        self.waiting = False
        self.error = ""  # translation key
        self.unanswered = ""  # a question that failed, to be typed again
        self.draft = ""  # typed and not sent
        self._conversation = 0
        self._arrived.connect(self._receive)

    def clear(self) -> None:
        self._conversation += 1  # an answer still on the way is ignored
        self.turns = []
        self.accepted_data = self.error = self.unanswered = ""
        self.waiting = False
        self.changed.emit()

    def ask(self, config: Config, data: str, question: str, language: str) -> None:
        self.turns.append(("user", question))
        self.waiting = True
        self.error = self.unanswered = self.draft = ""
        turns, conversation = list(self.turns), self._conversation

        def run() -> None:
            text, error = "", ""
            try:
                text = answer(config, data, turns, language)
            except SweetspotError as failure:
                error = failure.message_key
            except Exception:  # without this the screen would wait forever
                logger.error("Unexpected failure while asking the AI")
                error = "assistant.error_server"
            try:
                self._arrived.emit(conversation, text, error)
            except RuntimeError:
                logger.info("Answer arrived after the window was gone")

        threading.Thread(target=run, daemon=True).start()
        self.changed.emit()

    def _receive(self, conversation: int, text: str, error: str) -> None:
        if conversation != self._conversation:
            return
        self.waiting = False
        if error:
            self.error = error
            self.unanswered = self.draft = self.turns.pop()[1]
        else:
            self.turns.append(("model", text))
        self.changed.emit()
