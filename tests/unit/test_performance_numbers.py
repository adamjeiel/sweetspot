# SPDX-License-Identifier: GPL-3.0-only
"""One hour at the FTP is a load of 100, and pauses split best efforts."""

from sweetspot.core.performance import (
    best_effort,
    normalized_power,
    one_second_series,
    training_load,
)
from sweetspot.core.sample import Sample


def test_one_hour_at_ftp() -> None:
    runs = one_second_series([[Sample(float(t), power_w=200) for t in range(3601)]])
    normalized = normalized_power(runs)
    assert normalized == 200
    assert training_load(len(runs[0]), normalized, 200) == 100


def test_pause_splits_and_uneven_recording_adds_up() -> None:
    times = (0, 2.5, 5, 7.5, 10, 100, 110)
    samples = [Sample(float(t), power_w=300) for t in times]
    runs = one_second_series([samples])
    assert [len(run) for run in runs] == [10, 10]
    assert best_effort(runs, 10) == 300
    assert best_effort(runs, 20) is None
