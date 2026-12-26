# SPDX-License-Identifier: GPL-3.0-only
"""Limits of the 'probably the same ride' rule."""

from datetime import UTC, datetime, timedelta

import pytest

from sweetspot.core.duplicates import looks_like_same_ride

START = datetime(2026, 1, 1, 10, tzinfo=UTC)


@pytest.mark.parametrize(
    ("delay_s", "elapsed", "distance", "expected"),
    [
        (120, 1000, 10_000, True),
        (121, 1000, 10_000, False),
        (0, 1020, 10_000, True),
        (0, 1030, 10_000, False),
        (0, 1000, 10_300, False),
        (0, 1000, None, True),
    ],
)
def test_limits(delay_s: int, elapsed: float, distance: float | None, expected: bool) -> None:
    other = START + timedelta(seconds=delay_s)
    assert looks_like_same_ride(START, 1000, 10_000, other, elapsed, distance) is expected
