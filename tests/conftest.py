# SPDX-License-Identifier: GPL-3.0-only
"""Close every database a test opens, so Windows can delete the temporary folder."""

import sqlite3
from collections.abc import Iterator
from typing import Any

import pytest

from sweetspot.platform.logs import stop_logging


@pytest.fixture(autouse=True)
def close_databases(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    opened: list[sqlite3.Connection] = []
    connect = sqlite3.connect

    def tracked(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        connection = connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracked)
    yield
    for connection in opened:
        connection.close()


@pytest.fixture(autouse=True)
def close_log_file() -> Iterator[None]:
    """Windows cannot delete a temporary folder with an open log file."""
    yield
    stop_logging()
