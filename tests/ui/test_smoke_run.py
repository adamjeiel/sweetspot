# SPDX-License-Identifier: GPL-3.0-only
"""The check used on packaged builds passes from source."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from sweetspot.ui.smoke import run_smoke_test


def test_smoke_run_succeeds(
    application: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert run_smoke_test(application) == 0
