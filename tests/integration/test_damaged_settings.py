# SPDX-License-Identifier: GPL-3.0-only
"""Damaged settings come back from a backup, and the bad file is kept."""

from datetime import datetime
from pathlib import Path

from sweetspot.services.backup import create_backup
from sweetspot.services.settings import Settings, load_settings, save_settings
from sweetspot.services.settings_recovery import replace_settings, settings_from_backups
from sweetspot.services.startup import start

NOW = datetime(2026, 12, 27, 10, 0)


def test_recovers_from_the_newest_backup(tmp_path: Path) -> None:
    session = start(tmp_path, NOW)
    rides = str(tmp_path / "rides")
    save_settings(tmp_path, Settings(library_folder=rides, athlete_name="Ana"))
    create_backup(session.connection, tmp_path, tmp_path / "backups" / "manual.zip")
    session.connection.close()
    (tmp_path / "settings.json").write_text("{broken", encoding="utf-8")
    found = settings_from_backups(tmp_path)
    assert found is not None
    replace_settings(tmp_path, found, NOW)
    assert load_settings(tmp_path).library_folder == rides
    kept = tmp_path / "settings-damaged-2026-12-27_100000.json"
    assert kept.read_text(encoding="utf-8") == "{broken"


def test_without_backup_starts_over(tmp_path: Path) -> None:
    (tmp_path / "settings.json").write_text("{broken", encoding="utf-8")
    assert settings_from_backups(tmp_path) is None
    replace_settings(tmp_path, None, NOW)
    assert load_settings(tmp_path).athlete_name == ""
    assert len(list(tmp_path.glob("settings-damaged-*.json"))) == 1
