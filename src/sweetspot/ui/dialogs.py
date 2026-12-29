# SPDX-License-Identifier: GPL-3.0-only
"""Questions and file choosers, with translated buttons."""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from sweetspot.i18n.translator import tr
from sweetspot.ui.photo import FILE_FILTER

BACKUP_FILTER = "ZIP (*.zip)"


def confirm(parent: QWidget | None, text: str, yes_text: str) -> bool:
    """Cancel is the default, so a stray Enter changes nothing."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(tr("app.name"))
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(text)
    yes = box.addButton(yes_text, QMessageBox.ButtonRole.AcceptRole)
    no = box.addButton(tr("common.cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(no)
    box.exec()
    return box.clickedButton() is yes


def ask_backup_to_open(parent: QWidget | None, folder: Path) -> Path | None:
    name, _ = QFileDialog.getOpenFileName(
        parent, tr("settings.restore"), str(folder), BACKUP_FILTER
    )
    return Path(name) if name else None


def ask_backup_to_save(parent: QWidget | None, now: datetime) -> Path | None:
    suggested = Path.home() / f"sweetspot-backup-{now:%Y-%m-%d_%H%M%S}.zip"
    name, _ = QFileDialog.getSaveFileName(
        parent, tr("settings.backup"), str(suggested), BACKUP_FILTER
    )
    return Path(name) if name else None


def ask_photo(parent: QWidget | None) -> Path | None:
    name, _ = QFileDialog.getOpenFileName(
        parent, tr("settings.choose_photo"), str(Path.home()), FILE_FILTER
    )
    return Path(name) if name else None


def ask_pictures(parent: QWidget | None) -> list[Path]:
    names, _ = QFileDialog.getOpenFileNames(parent, tr("images.add"), str(Path.home()), FILE_FILTER)
    return [Path(name) for name in names]


def ask_folder(parent: QWidget | None, current: str) -> Path | None:
    name = QFileDialog.getExistingDirectory(parent, tr("setup.folder"), current)
    return Path(name) if name else None


def ask_workout_to_save(parent: QWidget | None, suggested: str) -> Path | None:
    name, _ = QFileDialog.getSaveFileName(
        parent, tr("workouts.export"), str(Path.home() / suggested), "ZWO (*.zwo)"
    )
    return Path(name) if name else None
