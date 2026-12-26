# SPDX-License-Identifier: GPL-3.0-only
"""Offer a restore when the database cannot be opened."""

import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import QMessageBox

from sweetspot.core.errors import SweetspotError
from sweetspot.i18n.translator import tr
from sweetspot.services.recovery import restore_damaged_library
from sweetspot.ui import dialogs

logger = logging.getLogger(__name__)


def offer_restore(data_folder: Path, now: datetime) -> bool:
    """True when a backup was restored and the app can try to start again."""
    if not dialogs.confirm(None, tr("recovery.question"), tr("settings.restore")):
        return False
    source = dialogs.ask_backup_to_open(None, data_folder / "backups")
    if source is None:
        return False
    try:
        restore_damaged_library(data_folder, source, now).close()
    except (SweetspotError, OSError):
        logger.exception("Recovery failed")
        QMessageBox.critical(None, tr("app.name"), tr("recovery.failed"))
        return False
    return True
