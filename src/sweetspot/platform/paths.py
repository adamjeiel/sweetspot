# SPDX-License-Identifier: GPL-3.0-only
"""Where the app keeps its own data on each system."""

import os
import sys
from collections.abc import Mapping
from pathlib import Path


def data_dir(
    system: str = sys.platform,
    environment: Mapping[str, str] = os.environ,
    home: Path | None = None,
) -> Path:
    """Folder for database, settings and backups. Arguments exist for tests."""
    home = home or Path.home()
    if system == "win32":
        base = environment.get("LOCALAPPDATA")
        return (Path(base) if base else home / "AppData" / "Local") / "Sweetspot"
    base = environment.get("XDG_DATA_HOME")
    return (Path(base) if base else home / ".local" / "share") / "sweetspot"
