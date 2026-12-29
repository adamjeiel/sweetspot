# SPDX-License-Identifier: GPL-3.0-only
"""The first screen ever shown: who the athlete is, the look and where files go."""

import sqlite3
from dataclasses import replace
from pathlib import Path
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from sweetspot.core.errors import SweetspotError
from sweetspot.i18n.translator import set_language, tr
from sweetspot.services.first_use import complete_setup
from sweetspot.services.settings import (
    FTP_W_RANGE,
    LANGUAGES,
    MAX_HEART_RATE_RANGE,
    THEMES,
    WEIGHT_KG_RANGE,
    Settings,
)
from sweetspot.ui import advanced, dialogs, theme
from sweetspot.ui.header import app_mark
from sweetspot.ui.kit import NumberBox, Panel, Switch, button, field, line_label
from sweetspot.ui.photo import avatar, encode_photo
from sweetspot.ui.widgets import label

# Each language is written in itself, so anyone can find their own.
LANGUAGE_NAMES = {"pt-BR": "Português (Brasil)", "en": "English", "es": "Español"}
PHOTO_SIZE = 64


def _optional_box(low: int, high: int, value: int) -> QSpinBox:
    """The lowest position, one below the range, means not informed."""
    box = QSpinBox()
    box.setRange(low - 1, high)
    box.setSpecialValueText(tr("profile.unknown"))
    box.setValue(value or box.minimum())
    return box


class SetupDialog(QDialog):
    """Only the folder is required; everything else can wait."""

    def __init__(
        self, connection: sqlite3.Connection, data_folder: Path, settings: Settings
    ) -> None:
        super().__init__()
        self.connection = connection
        self.data_folder = data_folder
        self.settings = settings
        self.photo_data = settings.athlete_photo
        self.setMinimumSize(880, 560)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.Shape.NoFrame)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.area)
        self._build(settings.athlete_name, settings.library_folder, {})

    def _build(self, name: str, folder: str, numbers: dict[str, float]) -> None:
        """Create the content; called again when the language or the theme changes."""
        set_language(self.settings.language)
        self.setWindowTitle(tr("setup.title"))
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(14)
        outer.addLayout(self._header())
        columns = QHBoxLayout()
        columns.setSpacing(14)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.addWidget(self._athlete(name))
        left.addWidget(self._numbers(numbers))
        left.addStretch()
        right.addWidget(self._look())
        right.addWidget(self._data(folder))
        right.addStretch()
        columns.addLayout(left, 3)
        columns.addLayout(right, 2)
        outer.addLayout(columns)
        outer.addStretch()
        footer = QHBoxLayout()
        footer.addWidget(label(tr("setup.later"), "muted"), 1)
        self.start = button("setup.start", self.save, "primary")
        self.start.setDefault(True)
        footer.addWidget(self.start)
        outer.addLayout(footer)
        old = self.area.takeWidget()
        self.area.setWidget(page)
        if old is not None:
            # Later: the box that asked for the change is inside it.
            old.hide()
            old.deleteLater()

    def _header(self) -> QHBoxLayout:
        mark = QLabel()
        mark.setPixmap(app_mark(self.devicePixelRatioF()))
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(line_label(tr("setup.title"), "title"))
        text.addWidget(label(tr("setup.intro"), "muted"))
        self.language = QComboBox()
        for code in LANGUAGES:
            self.language.addItem(LANGUAGE_NAMES[code], code)
        self.language.setCurrentIndex(LANGUAGES.index(self.settings.language))
        self.language.setAccessibleName(tr("setup.language"))
        self.language.currentIndexChanged.connect(lambda _: self._restyle())
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        row.addLayout(text, 1)
        row.addWidget(self.language, 0, Qt.AlignmentFlag.AlignTop)
        return row

    def _athlete(self, name: str) -> Panel:
        panel = Panel(tr("profile.athlete"))
        self.photo = QLabel()
        self.photo.setPixmap(self._avatar(name))
        self.name = QLineEdit(name)
        self.name.textChanged.connect(lambda text: self.photo.setPixmap(self._avatar(text)))
        buttons = QHBoxLayout()
        buttons.addWidget(button("settings.choose_photo", self.choose_photo))
        buttons.addStretch()
        side = QVBoxLayout()
        side.addWidget(field(tr("setup.name"), self.name))
        side.addLayout(buttons)
        row = QHBoxLayout()
        row.setSpacing(14)
        row.addWidget(self.photo)
        row.addLayout(side, 1)
        panel.body.addLayout(row)
        return panel

    def _avatar(self, name: str) -> QPixmap:
        return avatar(self.photo_data, PHOTO_SIZE, self.devicePixelRatioF(), name)

    def _numbers(self, numbers: dict[str, float]) -> Panel:
        panel = Panel(tr("setup.numbers"), tr("setup.optional"))
        settings = self.settings
        self.weight = NumberBox()
        self.weight.setDecimals(1)
        self.weight.setRange(WEIGHT_KG_RANGE[0] - 1, WEIGHT_KG_RANGE[1])
        self.weight.setSpecialValueText(tr("profile.unknown"))
        self.weight.setValue(numbers.get("weight") or settings.weight_kg or self.weight.minimum())
        heart = MAX_HEART_RATE_RANGE
        self.ftp = _optional_box(*FTP_W_RANGE, int(numbers.get("ftp") or settings.ftp_w))
        self.max_hr = _optional_box(
            heart.start,
            heart.stop - 1,
            int(numbers.get("max_hr") or settings.max_heart_rate_bpm),
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(field(f"{tr('profile.weight')} (kg)", self.weight))
        row.addWidget(field(f"{tr('profile.ftp')} (W)", self.ftp))
        row.addWidget(field(f"{tr('settings.max_hr')} (bpm)", self.max_hr))
        panel.body.addLayout(row)
        panel.body.addWidget(label(tr("setup.numbers_help"), "muted"))
        return panel

    def _look(self) -> Panel:
        panel = Panel(tr("appearance.title"))
        self.theme = QComboBox()
        for name in THEMES:
            self.theme.addItem(tr(f"appearance.theme_{name}"), name)
        self.theme.setCurrentIndex(THEMES.index(self.settings.theme))
        self.dark = Switch()
        self.dark.setChecked(self.settings.dark_mode)
        self.dark.setAccessibleName(tr("appearance.dark"))
        self.theme.currentIndexChanged.connect(lambda _: self._restyle())
        self.dark.toggled.connect(lambda _: self._restyle())
        panel.body.addWidget(field(tr("appearance.theme"), self.theme))
        row = QHBoxLayout()
        row.addWidget(label(tr("appearance.dark")), 1)
        row.addWidget(self.dark)
        panel.body.addLayout(row)
        return panel

    def _data(self, folder: str) -> Panel:
        panel = Panel(tr("setup.data"))
        self.folder = QLineEdit(folder)
        self.folder.setCursorPosition(0)
        panel.body.addWidget(field(tr("setup.folder"), self.folder))
        row = QHBoxLayout()
        row.addWidget(button("setup.browse", self._choose_folder))
        row.addStretch()
        panel.body.addLayout(row)
        panel.body.addWidget(label(tr("setup.folder_help"), "muted"))
        return panel

    def _typed_numbers(self) -> dict[str, float]:
        """What was filled in; zero stands for not informed."""
        boxes: dict[str, QSpinBox | NumberBox] = {
            "weight": self.weight,
            "ftp": self.ftp,
            "max_hr": self.max_hr,
        }
        return {
            key: 0 if box.value() == box.minimum() else box.value() for key, box in boxes.items()
        }

    def _restyle(self) -> None:
        """Preview the language and the look, keeping what was already typed."""
        name, folder, numbers = self.name.text(), self.folder.text(), self._typed_numbers()
        look = (self.theme.currentData(), self.dark.isChecked())
        self.settings = replace(
            self.settings,
            language=self.language.currentData(),
            theme=look[0],
            dark_mode=look[1],
        )
        theme.use(*look)
        advanced.set_active(cast(QApplication, QApplication.instance()), False)
        self._build(name, folder, numbers)

    def choose_photo(self) -> None:
        path = dialogs.ask_photo(self)
        if path is not None:
            self.use_photo(path)

    def use_photo(self, path: Path) -> None:
        data = encode_photo(path)
        if data is None:
            QMessageBox.warning(self, tr("app.name"), tr("settings.error_photo"))
            return
        self.photo_data = data
        self.photo.setPixmap(self._avatar(self.name.text()))

    def _choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, tr("setup.folder"), self.folder.text())
        if chosen:
            self.folder.setText(chosen)

    def save(self) -> None:
        """Keep the dialog open if the folder cannot be used."""
        numbers = self._typed_numbers()
        try:
            self.settings = complete_setup(
                self.connection,
                self.data_folder,
                self.name.text(),
                self.language.currentData(),
                Path(self.folder.text().strip()),
                athlete_photo=self.photo_data,
                weight_kg=round(float(numbers["weight"]), 1),
                ftp_w=int(numbers["ftp"]),
                max_heart_rate_bpm=int(numbers["max_hr"]),
                theme=self.theme.currentData(),
                dark_mode=self.dark.isChecked(),
            )
        except SweetspotError as error:
            QMessageBox.warning(self, tr("app.name"), tr(error.message_key, **error.params))
            return
        self.accept()
