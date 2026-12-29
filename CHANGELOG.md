# Changelog

## Unreleased

- Spanish added to the interface.
- New interface: tabs on top, favorite rides, and one dashboard for week, month or year with
  trends, comparison and volume bars. The Year screen was merged into it.
- Optional simplified map under the route, in the app colors, off by default (OpenFreeMap).
- Heat map of your routes in the sidebar, offline.
- Daily consistency grid for the last 14 weeks. The athlete card left the sidebar.
- Faster: pointing at the route or charts, and opening or updating a ride.
- Profile tab: weight, height, FTP, heart rate and power zones, and which dashboard cards to show.
- Bikes tab: specs, a default bike, the bike of each ride and maintenance due by km or days.
- Ride details: estimated power (when there is no meter), power chart and time in power zones.
- Advanced mode on the Dashboard: weekly training load, best efforts and normalized power.
- Workouts tab: ready-made and personal workouts, with `.zwo` export.
- Bikes, Workouts, Profile and Details have a new layout; the sidebar can be hidden.
- Advanced mode is now a switch that adds color to the whole app; importing moved to a "+"
  button on the Dashboard.
- Advanced mode shows normalized power, IF and TSS in the ride details.
- Four themes (default, e-ink, Gruvbox and Catppuccin), each light and dark; advanced mode
  now uses only the colors of the chosen theme.
- Pictures on each ride: a smaller copy without location data is kept with your files and backups.
- Training notebook: feeling, effort and text for each ride, and a Notebook tab listing them.
- New first screen: name, photo, weight, FTP, maximum heart rate, theme and dark mode, all optional.
- Optional AI chat with your own Google Gemini key: choose all rides or one, and which fields go.
- Fewer tabs on top: Notebook, AI and Settings moved to the sidebar, and a ride now opens inside
  the Library with a Back button.

## 0.1.0 (2026-12-27)

First pre-release. Imports GPX only.

- `.exe` packages for Windows and `.deb` packages for Linux.
- Recovery from a corrupted settings file.
- Initial project structure and documentation.
- First screen: navigation and dashboard.
- First-time setup and import with review.
- Week and month on the dashboard, plus a separate screen for the year.
- Climbing time, average power, and heart rate zones, with automatic or manual max HR.
- Database migration with backup and recalculation of previously imported rides.
- Athlete photo in settings, displayed in the top corner of all screens.
- Sidebar with logo, athlete, last ride, and quick backup.
- Library and details in the new look; charts highlight the same point on hover.
- Import screen in the new look, accepting drag-and-drop files.
- New look based on the mockup: header with icons and redesigned dashboard.
- Settings, backup, restore, and recovery via the UI.
- Activity details with metrics, track, and charts.
- Library with search, filters, editing, and deletion.
- Fix: unreadable text when the system is in dark mode.
- Scope: GPX is now supported alongside FIT.
- Headless core: GPX import (single and batch), deduplication, editing, move-to-trash deletion, search, changing the activities folder, dashboard totals, chart data, backup, restore, and recovery.