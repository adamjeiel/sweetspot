# SPDX-License-Identifier: GPL-3.0-only
"""First use, later starts and a backup that fails."""

from datetime import datetime
from pathlib import Path

import pytest

from sweetspot.core.errors import BackupError
from sweetspot.services import startup
from sweetspot.services.settings import save_settings

NOW = datetime(2026, 1, 10, 8, 0)


def test_first_use_then_normal_start(tmp_path: Path) -> None:
    first = startup.start(tmp_path, NOW)
    assert first.first_use and not first.backup_failed
    save_settings(tmp_path, first.settings)
    assert not startup.start(tmp_path, NOW).first_use
    assert (tmp_path / "logs" / "sweetspot.log").exists()


def test_failed_backup_is_logged_and_does_not_block(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise BackupError("backup.error_create")

    monkeypatch.setattr(startup, "automatic_backup", fail)
    assert startup.start(tmp_path, NOW).backup_failed
    log = (tmp_path / "logs" / "sweetspot.log").read_text(encoding="utf-8")
    assert "Automatic backup failed" in log
