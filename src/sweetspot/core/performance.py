# SPDX-License-Identifier: GPL-3.0-only
"""Performance numbers from a power series: normalized power, load and best efforts.

The formulas are the public ones popularized by Coggan.
"""

from collections.abc import Sequence
from itertools import accumulate

from sweetspot.core.sample import Sample

MAX_GAP_S = 30.0
NORMALIZED_WINDOW_S = 30
BEST_DURATIONS_S = (5, 60, 300, 1200, 3600)


def one_second_series(segments: Sequence[Sequence[Sample]]) -> list[list[int]]:
    """Watts for every recorded second. A long gap or a new segment starts a new run."""
    runs: list[list[int]] = []
    for samples in segments:
        run: list[int] = []
        clock = 0.0
        for before, after in zip(samples, samples[1:], strict=False):
            span = after.offset_s - before.offset_s
            if after.power_w is None or not 0 < span <= MAX_GAP_S:
                if run:
                    runs.append(run)
                run, clock = [], 0.0
                continue
            # Carry fractions of a second over, so uneven recording adds up right.
            clock += span
            run.extend([after.power_w] * (int(clock) - len(run)))
        if run:
            runs.append(run)
    return runs


def _rolling_means(run: Sequence[int], window: int) -> list[float]:
    totals = [0, *accumulate(run)]
    return [(totals[i + window] - totals[i]) / window for i in range(len(run) - window + 1)]


def normalized_power(runs: Sequence[Sequence[int]]) -> float | None:
    """Fourth-power mean of the 30 second average; hard surges weigh more."""
    means = [m for run in runs for m in _rolling_means(run, NORMALIZED_WINDOW_S)]
    if not means:
        return None
    return float((sum(m**4 for m in means) / len(means)) ** 0.25)


def best_effort(runs: Sequence[Sequence[int]], seconds: int) -> float | None:
    """The highest average held for this long without a gap."""
    return max((max(_rolling_means(r, seconds)) for r in runs if len(r) >= seconds), default=None)


def training_load(seconds: float, normalized_w: float, ftp_w: int) -> float:
    """TSS: one hour at the FTP is 100."""
    intensity = normalized_w / ftp_w
    return seconds / 3600 * intensity**2 * 100
