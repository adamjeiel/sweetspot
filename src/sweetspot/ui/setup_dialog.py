# SPDX-License-Identifier: GPL-3.0-only
"""The first screen ever shown: language, name and activity folder."""

import sqlite3
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.errors import SweetspotError
from sweetspot.i18n.translator import set_language, tr
from sweetspot.services.first_use import complete_setup
from sweetspot.services.settings import LANGUAGES, Settings
from sweetspot.ui.widgets import label

# Each language is written in itself, so anyone can find their own.
LANGUAGE_NAMES = {"pt-BR": "Português (Brasil)", "en": "English", "es": "Español"}


class SetupDialog(QDialog):
    """Asks the few things needed to begin."""

    def __init__(
        self, connection: sqlite3.Connection, data_folder: Path, settings: Settings
    ) -> None:
        super().__init__()
        self.connection = connection
        self.data_folder = data_folder
        self.settings = settings
        self.setMinimumWidth(560)
        self.intro = label()
        self.language = QComboBox()
        for code in LANGUAGES:
            self.language.addItem(LANGUAGE_NAMES[code], code)
        self.language.setCurrentIndex(LANGUAGES.index(settings.language))
        self.name = QLineEdit(settings.athlete_name)
        self.folder = QLineEdit(settings.library_folder)
        self.browse = QPushButton()
        self.browse.clicked.connect(self._choose_folder)
        self.buttons = QDialogButtonBox()
        self.start = self.buttons.addButton("", QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.accepted.connect(self.save)
        self._build_layout()
        self.language.currentIndexChanged.connect(self._translate)
        self._translate()

    def _build_layout(self) -> None:
        folder_row = QWidget()
        row = QHBoxLayout(folder_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.folder)
        row.addWidget(self.browse)
        self.field_labels = [label(), label(), label()]
        form = QFormLayout()
        for text, field in zip(
            self.field_labels, (self.language, self.name, folder_row), strict=True
        ):
            text.setWordWrap(False)
            form.addRow(text, field)
        layout = QVBoxLayout(self)
        layout.addWidget(self.intro)
        layout.addLayout(form)
        layout.addWidget(self.buttons)

    def _translate(self) -> None:
        set_language(self.language.currentData())
        self.setWindowTitle(tr("setup.title"))
        self.intro.setText(tr("setup.intro"))
        for text, key in zip(self.field_labels, ("language", "name", "folder"), strict=True):
            text.setText(tr(f"setup.{key}"))
        self.browse.setText(tr("setup.browse"))
        self.start.setText(tr("setup.start"))

    def _choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, tr("setup.folder"), self.folder.text())
        if chosen:
            self.folder.setText(chosen)

    def save(self) -> None:
        """Keep the dialog open if the folder cannot be used."""
        try:
            self.settings = complete_setup(
                self.connection,
                self.data_folder,
                self.name.text(),
                self.language.currentData(),
                Path(self.folder.text().strip()),
            )
        except SweetspotError as error:
            QMessageBox.warning(self, tr("app.name"), tr(error.message_key, **error.params))
            return
        self.accept()
