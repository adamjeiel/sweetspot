# SPDX-License-Identifier: GPL-3.0-only
"""The window: navigation on top, one page below, status at the bottom."""

from datetime import date
from pathlib import Path

from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from sweetspot.i18n.translator import tr
from sweetspot.services.backup import last_backup
from sweetspot.services.dashboard import count_activities, load_dashboard
from sweetspot.services.settings import Settings
from sweetspot.services.startup import Session
from sweetspot.ui.dashboard_page import DashboardPage
from sweetspot.ui.details_page import DetailsPage
from sweetspot.ui.formatting import short_date
from sweetspot.ui.import_page import ImportPage
from sweetspot.ui.library_page import LibraryPage
from sweetspot.ui.settings_page import SettingsPage
from sweetspot.ui.widgets import label

PAGES = ("dashboard", "library", "details", "import", "settings")


class MainWindow(QMainWindow):
    """Holds the pages and keeps the numbers up to date."""

    def __init__(self, session: Session, data_folder: Path, today: date) -> None:
        super().__init__()
        self.session = session
        self.data_folder = data_folder
        self.today = today
        self.setWindowTitle(tr("app.name"))
        self.setMinimumSize(860, 560)
        self.resize(1100, 760)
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
        ready = {
            "library": self.library_page,
            "details": self.details_page,
            "import": self.import_page,
            "settings": SettingsPage(session, data_folder, self.apply_settings),
        }
        self.settings_page = ready["settings"]
        for name in PAGES[1:]:
            self.stack.addWidget(ready[name])
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_navigation())
        layout.addWidget(self.stack)
        self.setCentralWidget(central)
        self.backup_label = label(name="muted")
        self.backup_label.setWordWrap(False)
        self.count_label = label(name="muted")
        self.count_label.setWordWrap(False)
        bar = self.statusBar()
        bar.addWidget(label(tr("status.local"), "muted"), 1)
        bar.addPermanentWidget(self.backup_label)
        bar.addPermanentWidget(self.count_label)
        self.refresh()

    def _build_navigation(self) -> QFrame:
        navigation = QFrame()
        navigation.setObjectName("navigation")
        layout = QHBoxLayout(navigation)
        layout.setContentsMargins(16, 0, 16, 0)
        brand = label(tr("app.name"), "brand")
        brand.setWordWrap(False)
        layout.addWidget(brand)
        layout.addStretch()
        self.buttons = QButtonGroup(self)
        for index, name in enumerate(PAGES):
            button = QPushButton(tr(f"nav.{name}"))
            button.setCheckable(True)
            button.setChecked(index == 0)
            self.buttons.addButton(button, index)
            layout.addWidget(button)
        self.buttons.idClicked.connect(self.show_page)
        return navigation

    def show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.buttons.button(index).setChecked(True)

    def apply_settings(self, settings: Settings) -> None:
        """Use a new folder at once. A new language waits for the next start."""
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
        count = count_activities(connection)
        dashboard = load_dashboard(connection, self.today)
        self.dashboard.refresh(dashboard, self.today, count > 0)
        self.library_page.refresh()
        self.details_page.refresh()
        self.count_label.setText(tr("status.count", count=count))
        made = last_backup(self.data_folder)
        language = self.session.settings.language
        if made is None:
            self.backup_label.setText(tr("status.no_backup"))
        else:
            self.backup_label.setText(tr("status.backup", when=short_date(made.date(), language)))
