# SPDX-License-Identifier: GPL-3.0-only
"""The map is off by default, needs a yes and is only fetched when on screen."""

import time
from datetime import date, datetime
from pathlib import Path

import pytest
from matplotlib.patches import PathPatch
from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.core.basemap import MapData, Shape
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui import dialogs, map_layer
from sweetspot.ui.main_window import MainWindow


def window_with_ride(tmp_path: Path) -> tuple[MainWindow, int]:
    points = "".join(
        f'<trkpt lat="-23.5" lon="{-46.6 + i / 10000}">'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><trkseg>{points}</trkseg></trk></gpx>", encoding="utf-8")
    session = start(tmp_path / "data", datetime(2026, 1, 10))
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    saved = save_activity(session.connection, library, preview, Modality.XC)
    window = MainWindow(session, tmp_path / "data", date(2026, 1, 10))
    return window, saved.id or 0


def test_off_by_default_and_refusal_keeps_it_off(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(map_layer, "load_map", lambda *a: calls.append(a) or MapData())
    monkeypatch.setattr(dialogs, "confirm", lambda *_: False)
    window, ride = window_with_ride(tmp_path)
    window.settings_page.map_box.setChecked(True)
    assert not window.settings_page.map_box.isChecked()
    window.show()
    window.open_details(ride)
    application.processEvents()
    assert calls == []
    assert not load_settings(tmp_path / "data").show_map
    window.close()


def test_loads_only_on_screen_and_paints(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[tuple[int, int, int]]] = []

    def fake(folder: Path, url: str, tiles: list[tuple[int, int, int]]) -> MapData:
        calls.append(tiles)
        found = MapData(tiles=list(tiles))
        found.shapes.append(Shape("street", [[(0.3, 0.5), (0.4, 0.6)]]))
        return found

    monkeypatch.setattr(map_layer, "load_map", fake)
    monkeypatch.setattr(dialogs, "confirm", lambda *_: True)
    window, ride = window_with_ride(tmp_path)
    window.settings_page.map_box.setChecked(True)
    window.details_page.show_activity(ride)
    assert calls == []  # the page is not visible yet
    window.show()
    window.open_details(ride)

    def drawn() -> int:
        hover = window.details_page.hover
        if hover is None or hover.track is None:
            return 0
        return sum(isinstance(a, PathPatch) for a in hover.track.figure.axes[0].patches)

    deadline = time.monotonic() + 5
    while not drawn() and time.monotonic() < deadline:
        application.processEvents()
        time.sleep(0.01)
    assert drawn() == 2  # edge and fill of the one street
    assert calls
    window.close()
