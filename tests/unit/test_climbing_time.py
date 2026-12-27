# SPDX-License-Identifier: GPL-3.0-only
"""Only moving time on real climbs counts, and heart time ignores stops and gaps."""

from sweetspot.core.metrics import climbing_time, heart_rate_seconds
from sweetspot.core.sample import Sample

# About 11 m of latitude, so 5 s per step is a normal cycling speed.
STEP_DEG = 0.0001


def ride(heights: list[float], heart: int | None = None) -> list[Sample]:
    return [
        Sample(i * 5.0, i * STEP_DEG, 0.0, height, heart_rate_bpm=heart)
        for i, height in enumerate(heights)
    ]


def test_climb_counts_and_flat_does_not() -> None:
    climb = ride([100 + i for i in range(11)])  # about 9% for 111 m
    flat = ride([100.0] * 11)
    assert climbing_time([climb]) == 50.0
    assert climbing_time([flat]) == 0.0


def test_stop_and_long_gap_add_no_heart_time() -> None:
    first = Sample(0.0, 0.0, 0.0, heart_rate_bpm=140)
    moved = Sample(5.0, STEP_DEG, 0.0, heart_rate_bpm=141)
    stopped = Sample(10.0, STEP_DEG, 0.0, heart_rate_bpm=100)
    after_gap = Sample(100.0, STEP_DEG * 30, 0.0, heart_rate_bpm=150)
    assert heart_rate_seconds([[first, moved, stopped, after_gap]]) == {141: 5.0}
