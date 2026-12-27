# Changelog

## Unreleased

- New interface: tabs on top, favorite rides, and one dashboard for week, month or year with
  trends, comparison and volume bars. The Year screen was merged into it.
- Optional simplified map under the route, in the app colors, off by default (OpenFreeMap).
- Heat map of your routes in the sidebar, offline.
- Daily consistency grid for the last 14 weeks. The athlete card left the sidebar.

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