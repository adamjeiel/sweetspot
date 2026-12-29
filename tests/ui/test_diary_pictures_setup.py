# SPDX-License-Identifier: GPL-3.0-only
"""The notebook on screen, reduced pictures and the first screen."""

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from sweetspot.core.activity import Modality
from sweetspot.database.activities import get_activity
from sweetspot.i18n.translator import set_language
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.settings import load_settings
from sweetspot.services.startup import start
from sweetspot.ui import theme
from sweetspot.ui.main_window import MainWindow
from sweetspot.ui.photo import PICTURE_SIZE, encode_picture
from sweetspot.ui.setup_dialog import SetupDialog

NOW = datetime(2026, 1, 10)


@pytest.fixture(autouse=True)
def restore_look(application: QApplication) -> Iterator[None]:
    yield
    set_language("pt-BR")
    theme.use("default", False)
    application.setStyleSheet("")


def window_with_one_ride(tmp_path: Path) -> MainWindow:
    points = "".join(
        f'<trkpt lat="0" lon="{i / 10000}"><time>2026-01-01T10:00:{i:02d}Z</time></trkpt>'
        for i in range(30)
    )
    source = tmp_path / "a.gpx"
    source.write_text(f"<gpx><trk><name>Ride</name><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path / "data", NOW)
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    saved = save_activity(session.connection, library, preview, Modality.XC)
    window = MainWindow(session, tmp_path / "data", NOW.date())
    window.open_details(saved.id or 0)
    return window


def photo(tmp_path: Path, width: int, height: int) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.red)
    image.setText("Description", "home address")
    path = tmp_path / "camera.jpg"
    assert image.save(str(path))
    # A minimal EXIF block, as a camera would write before the picture data.
    data = path.read_bytes()
    exif = b"Exif\x00\x00MM\x00*\x00\x00\x00\x08\x00\x00\x00\x00\x00\x00"
    block = b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif
    path.write_bytes(data[:2] + block + data[2:])
    return path


def test_picture_copy_is_smaller_and_has_no_metadata(
    application: QApplication, tmp_path: Path
) -> None:
    source = photo(tmp_path, 3000, 1500)
    original = source.read_bytes()
    assert b"Exif" in original and b"home address" in original
    data = encode_picture(source)
    assert data is not None
    assert b"Exif" not in data and b"home address" not in data
    copy = QImage.fromData(data)
    assert (copy.width(), copy.height()) == (PICTURE_SIZE, PICTURE_SIZE // 2)
    assert source.read_bytes() == original
    (tmp_path / "text.jpg").write_text("not a picture")
    assert encode_picture(tmp_path / "text.jpg") is None


def test_writing_on_the_ride_shows_in_the_notebook(
    application: QApplication, tmp_path: Path
) -> None:
    window = window_with_one_ride(tmp_path)
    diary = window.details_page.diary
    assert not diary.save_button.isEnabled()
    diary.text.setPlainText("Strong wind")
    diary.feeling.setCurrentIndex(4)
    assert diary.save_button.isEnabled()
    diary.save_button.click()
    application.processEvents()
    ride = window.details_page.activity_id or 0
    stored = get_activity(window.session.connection, ride)
    assert (stored.notes, stored.feeling, stored.effort) == ("Strong wind", 4, None)
    assert len(window.notebook_page.entries) == 1


def test_unsaved_text_survives_a_redraw_and_is_saved_on_close(
    application: QApplication, tmp_path: Path
) -> None:
    window = window_with_one_ride(tmp_path)
    page = window.details_page
    page.diary.text.setPlainText("Half written")
    page.pictures.add([photo(tmp_path, 40, 30)])
    application.processEvents()
    assert len(page.pictures.thumbnails) == 1
    assert page.diary.text.toPlainText() == "Half written"
    window.close()
    stored = get_activity(window.session.connection, page.activity_id or 0)
    assert stored.notes == "Half written"


def test_setup_keeps_what_was_typed_and_saves_it_all(
    application: QApplication, tmp_path: Path
) -> None:
    session = start(tmp_path, NOW)
    dialog = SetupDialog(session.connection, tmp_path, session.settings)
    dialog.name.setText("Ana")
    dialog.weight.setValue(62.5)
    dialog.ftp.setValue(220)
    dialog.use_photo(photo(tmp_path, 40, 30))
    dialog.theme.setCurrentIndex(2)
    application.processEvents()
    dialog.dark.setChecked(True)
    application.processEvents()
    dialog.language.setCurrentIndex(1)
    application.processEvents()
    assert (dialog.name.text(), dialog.ftp.value()) == ("Ana", 220)
    dialog.save()
    saved = load_settings(tmp_path)
    assert (saved.athlete_name, saved.weight_kg, saved.ftp_w) == ("Ana", 62.5, 220)
    assert saved.max_heart_rate_bpm == 0  # not filled in
    assert (saved.theme, saved.dark_mode, saved.language) == ("gruvbox", True, "en")
    assert saved.athlete_photo
