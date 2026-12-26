# SPDX-License-Identifier: GPL-3.0-only
"""Change the title, modality and notes of an activity."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from sweetspot.core.activity import Activity, Modality
from sweetspot.i18n.translator import tr
from sweetspot.ui.widgets import label


class EditDialog(QDialog):
    """Measured values are not editable, so they are not here."""

    def __init__(self, activity: Activity) -> None:
        super().__init__()
        self.setWindowTitle(tr("edit.title"))
        self.setMinimumWidth(460)
        self.title_field = QLineEdit(activity.title)
        self.modality = QComboBox()
        for modality in Modality:
            self.modality.addItem(tr(f"modality.{modality}"), modality)
        self.modality.setCurrentIndex(list(Modality).index(activity.modality))
        self.notes = QPlainTextEdit(activity.notes)
        form = QFormLayout()
        for key, field in (
            ("name", self.title_field),
            ("modality", self.modality),
            ("notes", self.notes),
        ):
            text = label(tr(f"edit.{key}"))
            text.setWordWrap(False)
            form.addRow(text, field)
        buttons = QDialogButtonBox()
        buttons.addButton(tr("common.save"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("common.cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str, Modality]:
        """Title, notes and modality as typed."""
        modality = Modality(self.modality.currentData())
        return self.title_field.text(), self.notes.toPlainText(), modality
