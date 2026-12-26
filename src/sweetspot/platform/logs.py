# SPDX-License-Identifier: GPL-3.0-only
"""Write the app's messages to a small rotating file."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_BYTES = 1_000_000
OLD_FILES = 3


def stop_logging() -> None:
    """Close the log file."""
    logger = logging.getLogger("sweetspot")
    for handler in [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]:
        logger.removeHandler(handler)
        handler.close()


def start_logging(folder: Path) -> None:
    """Send messages to folder/sweetspot.log. Calling again replaces the file."""
    stop_logging()
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        folder / "sweetspot.log", maxBytes=MAX_BYTES, backupCount=OLD_FILES, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger = logging.getLogger("sweetspot")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
