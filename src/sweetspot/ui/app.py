# SPDX-License-Identifier: GPL-3.0-only
"""Start the desktop application."""

import logging
import sys
from dataclasses import replace
from datetime import datetime

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from sweetspot.core.errors import DatabaseDamagedError, SettingsError, SweetspotError
from sweetspot.i18n.translator import set_language, tr
from sweetspot.services.startup import default_data_folder, start
from sweetspot.ui.main_window import MainWindow
from sweetspot.ui.recovery_prompt import offer_restore, offer_settings_recovery
from sweetspot.ui.setup_dialog import SetupDialog
from sweetspot.ui.smoke import run_smoke_test
from sweetspot.ui.theme import apply_theme

logger = logging.getLogger(__name__)


def main() -> int:
    """Open the library and show the window."""
    application = QApplication(sys.argv)
    apply_theme(application)
    if "--smoke-test" in sys.argv:
        return run_smoke_test(application)
    data_folder = default_data_folder()
    now = datetime.now()
    try:
        try:
            try:
                session = start(data_folder, now)
            except SettingsError:
                logger.exception("Damaged settings")
                if not offer_settings_recovery(data_folder, now):
                    return 1
                session = start(data_folder, now)
        except DatabaseDamagedError:
            logger.exception("Damaged database")
            if not offer_restore(data_folder, now):
                return 1
            session = start(data_folder, now)
    except SweetspotError as error:
        logger.exception("Could not start")
        QMessageBox.critical(None, tr("app.name"), tr(error.message_key, **error.params))
        return 1
    except Exception:
        logger.exception("Could not start")
        QMessageBox.critical(None, tr("app.name"), tr("startup.error"))
        return 1
    set_language(session.settings.language)
    if session.first_use:
        dialog = SetupDialog(session.connection, data_folder, session.settings)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            session.connection.close()
            return 0
        session = replace(session, settings=dialog.settings)
    window = MainWindow(session, data_folder, now.date())
    window.show()
    if session.backup_failed:
        QMessageBox.warning(window, tr("app.name"), tr("startup.backup_failed"))
    try:
        return application.exec()
    finally:
        session.connection.close()


if __name__ == "__main__":
    sys.exit(main())
