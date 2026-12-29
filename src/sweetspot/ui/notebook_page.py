# SPDX-License-Identifier: GPL-3.0-only
"""The training notebook: every ride with something written or a picture."""

import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from sweetspot.core.totals import local_date
from sweetspot.i18n.translator import tr
from sweetspot.services.diary import EFFORTS, Entry, diary_entries
from sweetspot.ui.formatting import duration, full_date, kilometers
from sweetspot.ui.kit import Panel, button, line_label
from sweetspot.ui.periods import Page
from sweetspot.ui.pictures import PictureDialog, Thumbnail, strip
from sweetspot.ui.widgets import label

BATCH = 30  # entries drawn at a time; the rest wait for "show more"
PICTURES_PER_ROW = 4


class NotebookPage(Page):
    """Newest first. Writing happens on the details page of the ride."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        library: Path,
        language: str,
        open_details: Callable[[int], None],
    ) -> None:
        super().__init__()
        self.connection = connection
        self.library = library
        self.language = language
        self.open_details = open_details
        self.shown = BATCH
        self.drawn: tuple[object, ...] | None = None
        self.entries: list[Panel] = []
        row = QHBoxLayout()
        row.addWidget(line_label(tr("nav.notebook"), "title"))
        row.addStretch()
        self.body.addLayout(row)
        self.list = QVBoxLayout()
        self.list.setSpacing(12)
        self.body.addLayout(self.list)
        self.empty = label(tr("notebook.empty"), "muted")
        self.body.addWidget(self.empty)
        self.more = button("notebook.more", self.show_more)
        self.body.addWidget(self.more)
        self.body.addStretch()

    def refresh(self) -> None:
        """Draw again only when something changed."""
        entries = diary_entries(self.connection)
        state = (tuple(entries[: self.shown]), len(entries), self.library)
        if state == self.drawn:
            return
        self.drawn = state
        for panel in self.entries:
            self.list.removeWidget(panel)
            panel.hide()
            panel.deleteLater()
        self.entries = [self._panel(entry) for entry in entries[: self.shown]]
        for panel in self.entries:
            self.list.addWidget(panel)
        self.empty.setVisible(not entries)
        self.more.setVisible(len(entries) > self.shown)

    def show_more(self) -> None:
        self.shown += BATCH
        self.refresh()

    def _panel(self, entry: Entry) -> Panel:
        ride = entry.activity
        day = full_date(local_date(ride), self.language)
        facts = [
            tr(f"modality.{ride.modality}"),
            duration(ride.moving_time_s or ride.elapsed_time_s),
        ]
        if ride.distance_m is not None:
            facts.insert(1, f"{kilometers(ride.distance_m, self.language)} km")
        panel = Panel(f"{day} · {ride.title}", " · ".join(facts))
        marks = []
        if ride.feeling:
            marks.append(f"{tr('diary.feeling')}: {tr(f'diary.feeling_level.{ride.feeling}')}")
        if ride.effort:
            marks.append(f"{tr('diary.effort')}: {ride.effort} / {EFFORTS[-1]}")
        if marks:
            panel.body.addWidget(label(" · ".join(marks), "figure"))
        if ride.notes:
            panel.body.addWidget(label(ride.notes))
        if entry.images:
            paths = [self.library / image.file_path for image in entry.images]
            thumbnails = [Thumbnail(path, partial(self.view, path)) for path in paths]
            panel.body.addWidget(strip(thumbnails, PICTURES_PER_ROW))
        footer = QHBoxLayout()
        footer.addStretch()
        open_ride = button("notebook.open", partial(self.open_details, ride.id or 0))
        footer.addWidget(open_ride)
        panel.body.addLayout(footer)
        return panel

    def view(self, path: Path) -> None:
        PictureDialog(self, path, can_remove=False).exec()
