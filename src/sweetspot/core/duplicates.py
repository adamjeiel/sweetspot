# SPDX-License-Identifier: GPL-3.0-only
"""Spot two records of what is probably the same ride."""

from datetime import datetime

MAX_START_DIFFERENCE_S = 120
MAX_RELATIVE_DIFFERENCE = 0.02


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= MAX_RELATIVE_DIFFERENCE * max(a, b)


def looks_like_same_ride(
    start_a: datetime,
    elapsed_a: float,
    distance_a: float | None,
    start_b: datetime,
    elapsed_b: float,
    distance_b: float | None,
) -> bool:
    """Compare start, duration and, when both have it, distance."""
    if abs((start_a - start_b).total_seconds()) > MAX_START_DIFFERENCE_S:
        return False
    if not _close(elapsed_a, elapsed_b):
        return False
    return distance_a is None or distance_b is None or _close(distance_a, distance_b)
