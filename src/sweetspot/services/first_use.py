# SPDX-License-Identifier: GPL-3.0-only
"""Save the answers of the first start."""

import sqlite3
from dataclasses import replace
from pathlib import Path

from sweetspot.services.library_folder import change_library_folder
from sweetspot.services.settings import Settings, save_settings


def complete_setup(
    connection: sqlite3.Connection,
    data_folder: Path,
    athlete_name: str,
    language: str,
    library_folder: Path,
    **profile: object,
) -> Settings:
    """Prepare the activity folder first, so a bad choice saves nothing else.

    `profile` holds any other setting asked on the first screen.
    """
    settings = change_library_folder(connection, data_folder, library_folder)
    changes = {"athlete_name": athlete_name.strip(), "language": language, **profile}
    settings = replace(settings, **changes)  # type: ignore[arg-type]
    save_settings(data_folder, settings)
    return settings
