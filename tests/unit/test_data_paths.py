# SPDX-License-Identifier: GPL-3.0-only
"""Data folder on Windows and Linux."""

from pathlib import Path

from sweetspot.platform.paths import data_dir


def test_windows_and_linux_folders() -> None:
    home = Path("home")
    assert data_dir("win32", {"LOCALAPPDATA": "local"}, home) == Path("local/Sweetspot")
    assert data_dir("win32", {}, home) == home / "AppData/Local/Sweetspot"
    assert data_dir("linux", {"XDG_DATA_HOME": "xdg"}, home) == Path("xdg/sweetspot")
    assert data_dir("linux", {}, home) == home / ".local/share/sweetspot"
