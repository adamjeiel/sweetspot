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

from sweetspot.core.consistency import recent_days
from sweetspot.i18n.translator import tr
from sweetspot.services.backup import last_backup
from sweetspot.services.dashboard import (
    all_activities,
    estimated_max_heart_rate,
)
from sweetspot.services.settings import Settings
from sweetspot.services.startup import Session
from sweetspot.ui.bikes_page import BikesPage
from sweetspot.ui.dashboard_page import DashboardPage
from sweetspot.ui.details_page import DetailsPage
from sweetspot.ui.formatting import full_date
from sweetspot.ui.header import LOGO, PAGES, Header
from sweetspot.ui.import_page import ImportPage
from sweetspot.ui.library_page import LibraryPage
from sweetspot.ui.performance_page import PerformancePage
from sweetspot.ui.profile_page import ProfilePage
from sweetspot.ui.settings_page import SettingsPage
from sweetspot.ui.sidebar import Sidebar
from sweetspot.ui.widgets import label
from sweetspot.ui.workouts_page import WorkoutsPage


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
            data_folder,
            session.settings.language,
            self.refresh,
        )
        self.bikes_page = BikesPage(
            session.connection, session.settings.language, today, self.refresh
        )
        self.workouts_page = WorkoutsPage(session.connection, session.settings.language)
        self.profile_page = ProfilePage(session.settings, data_folder, self.apply_settings)
        self.settings_page = SettingsPage(session, data_folder, self.apply_settings)
        ready = {
            "library": self.library_page,
            "details": self.details_page,
            "import": self.import_page,
            "bikes": self.bikes_page,
            "workouts": self.workouts_page,
            "profile": self.profile_page,
            "settings": self.settings_page,
        }
        for name in PAGES[1:]:
            self.stack.addWidget(ready[name])
        # Not a tab: it is reached from the Dashboard.
        self.performance_page = PerformancePage(
            session.connection,
            session.settings.language,
            today,
            lambda: self.show_page(0),
            self.open_details,
        )
        self.stack.addWidget(self.performance_page)
        self.dashboard.advanced_requested.connect(self.show_performance)
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.header = Header()
        self.header.chosen.connect(self.show_page)
        self.header.photo_clicked.connect(lambda: self.show_page(PAGES.index("profile")))
        self.buttons = self.header.buttons
        outer.addWidget(self.header)
        row = QHBoxLayout()
        row.setSpacing(0)
        self.sidebar = Sidebar(session.settings.language)
        self.sidebar.open_requested.connect(self.open_details)
        self.header.sidebar_toggled.connect(self._toggle_sidebar)
        row.addWidget(self.sidebar)
        row.addWidget(self.stack, 1)
        outer.addLayout(row, 1)
        self.setCentralWidget(central)
        # Start with the focus on the page, so no navigation button looks selected.
        central.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        central.setFocus()
        self.state_label = label(name="muted")
        self.state_label.setWordWrap(False)
        self.backup_label = label(name="muted")
        self.backup_label.setWordWrap(False)
        bar = self.statusBar()
        bar.addWidget(self.state_label, 1)
        bar.addPermanentWidget(self.backup_label)
        self.refresh()

    def _toggle_sidebar(self) -> None:
        self.sidebar.setVisible(not self.sidebar.isVisibleTo(self))

    def show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.header.select(index)

    def show_performance(self) -> None:
        self._load_performance()
        self.stack.setCurrentWidget(self.performance_page)
        self.header.select(0)

    def _load_performance(self) -> None:
        self.performance_page.load(Path(self.settings.library_folder), self.settings)

    def apply_settings(self, settings: Settings) -> None:
        """Use a new folder at once. A new language waits for the next start."""
        self.settings = settings
        # Both pages save the whole file, so neither may keep an old copy.
        self.settings_page.settings = settings
        self.profile_page.show_settings(settings)
        library = Path(settings.library_folder)
        for page in (self.library_page, self.details_page, self.import_page):
            page.library = library
        self.refresh()

    def open_details(self, activity_id: int) -> None:
        self.details_page.show_activity(activity_id)
        self.show_page(PAGES.index("details"))

    def refresh(self) -> None:
        """Read the library again and update the screen."""
        connection = self.session.connection
        activities = all_activities(connection)
        estimate = estimated_max_heart_rate(connection)
        max_hr = self.settings.max_heart_rate_bpm or estimate
        self.dashboard.customize(self.settings.hr_zone_limits, self.settings.hidden_metrics)
        self.dashboard.refresh(activities, self.today, self.settings.athlete_name, max_hr)
        self.profile_page.show_heart_rate(estimate)
        self.details_page.max_hr = max_hr
        self.details_page.hr_limits = self.settings.hr_zone_limits
        self.details_page.athlete = self.settings
        self.details_page.map_url = self.settings.tile_url if self.settings.show_map else None
        self.library_page.refresh()
        self.details_page.refresh()
        self.bikes_page.refresh()
        self.workouts_page.refresh()
        self.workouts_page.show_ftp(self.settings.ftp_w)
        if self.stack.currentWidget() is self.performance_page:
            self._load_performance()
        self.header.show_athlete(self.settings.athlete_photo, self.settings.athlete_name)
        self.header.show_online(self.settings.show_map)
        self._show_status()
        self.sidebar.consistency.show_days(recent_days(activities, self.today))
        self.sidebar.show_favorites(activities)
        self.sidebar.heat.refresh(self.data_folder, Path(self.settings.library_folder), activities)

    def _show_status(self) -> None:
        network = tr("status.map_online" if self.settings.show_map else "status.offline")
        self.state_label.setText(
            f"●  {tr('status.local')}  •  {tr('status.database')}  •  {network}"
        )
        made = last_backup(self.data_folder)
        language = self.session.settings.language
        backup = tr("status.no_backup")
        if made is not None:
            when = f"{full_date(made.date(), language)} {made:%H:%M}"
            backup = tr("status.backup", when=when)
        self.backup_label.setText(f"{backup}  •  GNU GPL-3.0")
