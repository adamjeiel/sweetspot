# SPDX-License-Identifier: GPL-3.0-only
"""The window: navigation on top, one page below, status at the bottom."""

from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from sweetspot.i18n.translator import tr
from sweetspot.services.backup import last_backup
from sweetspot.services.dashboard import (
    count_activities,
    estimated_max_heart_rate,
    latest_activity,
    load_dashboard,
)
from sweetspot.services.settings import Settings
from sweetspot.services.startup import Session
from sweetspot.ui.dashboard_page import DashboardPage
from sweetspot.ui.details_page import DetailsPage
from sweetspot.ui.formatting import short_date
from sweetspot.ui.header import PAGES, Header
from sweetspot.ui.import_page import ImportPage
from sweetspot.ui.library_page import LibraryPage
from sweetspot.ui.settings_page import SettingsPage
from sweetspot.ui.sidebar import LOGO, Sidebar
from sweetspot.ui.widgets import label
from sweetspot.ui.year_page import YearPage


class MainWindow(QMainWindow):
    """Holds the pages and keeps the numbers up to date."""

    def __init__(self, session: Session, data_folder: Path, today: date) -> None:
        super().__init__()
        self.session = session
        self.settings = session.settings
        self.data_folder = data_folder
        self.today = today
        self.setWindowTitle(tr("app.window_title"))
        self.setWindowIcon(QIcon(str(LOGO)))
        self.setMinimumSize(1060, 600)
        self.resize(1260, 860)
        self.dashboard = DashboardPage(session.settings.language)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.dashboard)
        self.import_page = ImportPage(
            session.connection,
            Path(session.settings.library_folder),
            session.settings.language,
            self.refresh,
        )
        self.library_page = LibraryPage(
            session.connection,
            Path(session.settings.library_folder),
            session.settings.language,
            today,
            self.refresh,
            self.open_details,
        )
        self.details_page = DetailsPage(
            session.connection,
            Path(session.settings.library_folder),
            session.settings.language,
        )
        self.year_page = YearPage(session.settings.language)
        self.settings_page = SettingsPage(session, data_folder, self.apply_settings)
        ready = {
            "year": self.year_page,
            "library": self.library_page,
            "details": self.details_page,
            "import": self.import_page,
            "settings": self.settings_page,
        }
        for name in PAGES[1:]:
            self.stack.addWidget(ready[name])
        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.sidebar = Sidebar(session.settings.language)
        self.sidebar.open_requested.connect(self.open_details)
        self.sidebar.backup_requested.connect(self.quick_backup)
        row.addWidget(self.sidebar)
        layout = QVBoxLayout()
        layout.setSpacing(0)
        row.addLayout(layout, 1)
        self.header = Header()
        self.header.chosen.connect(self.show_page)
        self.header.photo_clicked.connect(lambda: self.show_page(PAGES.index("settings")))
        self.buttons = self.header.buttons
        layout.addWidget(self.header)
        layout.addWidget(self.stack)
        self.setCentralWidget(central)
        # Start with the focus on the page, so no navigation button looks selected.
        central.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        central.setFocus()
        self.backup_label = label(name="muted")
        self.backup_label.setWordWrap(False)
        self.count_label = label(name="muted")
        self.count_label.setWordWrap(False)
        bar = self.statusBar()
        local = label(tr("status.local"), "muted")
        local.setWordWrap(False)
        bar.addWidget(local, 1)
        bar.addPermanentWidget(self.backup_label)
        bar.addPermanentWidget(self.count_label)
        self.refresh()

    def show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.header.select(index)

    def apply_settings(self, settings: Settings) -> None:
        """Use a new folder at once. A new language waits for the next start."""
        self.settings = settings
        library = Path(settings.library_folder)
        for page in (self.library_page, self.details_page, self.import_page):
            page.library = library
        self.refresh()

    def open_details(self, activity_id: int) -> None:
        self.details_page.show_activity(activity_id)
        self.show_page(PAGES.index("details"))

    def quick_backup(self) -> None:
        """Go to the settings, where the result is shown, and ask where to save."""
        self.show_page(PAGES.index("settings"))
        self.settings_page.make_backup()

    def refresh(self) -> None:
        """Read the library again and update the screen."""
        connection = self.session.connection
        count = count_activities(connection)
        dashboard = load_dashboard(connection, self.today)
        estimate = estimated_max_heart_rate(connection)
        max_hr = self.settings.max_heart_rate_bpm or estimate
        self.dashboard.refresh(dashboard, self.today, count > 0, max_hr)
        self.year_page.refresh(dashboard.year, self.today, max_hr)
        self.settings_page.show_heart_rate(estimate)
        self.details_page.max_hr = max_hr
        self.library_page.refresh()
        self.details_page.refresh()
        self.count_label.setText(tr("status.count", count=count))
        self.header.badge.setText(str(count))
        self.header.show_athlete(self.settings.athlete_photo, self.settings.athlete_name)
        made = last_backup(self.data_folder)
        language = self.session.settings.language
        when = None
        if made is not None:
            day = made.date()
            when = tr("status.today") if day == self.today else short_date(day, language)
        status = tr("status.no_backup") if when is None else "● " + tr("status.backup", when=when)
        self.backup_label.setText(status)
        self.sidebar.show_backup(when)
        self.sidebar.show_athlete(self.settings.athlete_name, max_hr)
        self.sidebar.show_last_ride(latest_activity(connection))
