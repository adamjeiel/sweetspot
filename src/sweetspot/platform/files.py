# SPDX-License-Identifier: GPL-3.0-only
"""File and clock details of the operating system."""

import os
import tempfile
from datetime import datetime
from pathlib import Path


def atomic_write(destination: Path, data: bytes) -> None:
    """Write the whole file or nothing.

    The data goes to a temporary file in the same folder, which then replaces
    the destination in a single step.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=destination.parent, suffix=".tmp")
    temporary = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def local_utc_offset_s(moment: datetime) -> int:
    """Seconds between this computer's time zone and UTC on that date."""
    offset = moment.astimezone().utcoffset()
    return int(offset.total_seconds()) if offset else 0
