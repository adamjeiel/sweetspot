# SPDX-License-Identifier: GPL-3.0-only
"""Search by words, modality and local date."""

from dataclasses import replace
from datetime import UTC, date, datetime

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.filters import Filters, filter_activities

TRAIL = Activity(
    None, "abc", "a.gpx", "gpx", datetime(2026, 3, 10, 2, tzinfo=UTC), -10800, Modality.XC,
    "Trilha São João", "muita lama", 60.0, 60.0, 100.0, None, 6.0, 8.0, None, None, None, 1,
)  # fmt: skip
ROAD = replace(
    TRAIL, modality=Modality.ROAD, title="Treino", notes="",
    start_time_utc=datetime(2026, 4, 1, 12, tzinfo=UTC),
)  # fmt: skip


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        (Filters(), [ROAD, TRAIL]),
        (Filters(text="sao LAMA"), [TRAIL]),
        (Filters(text="sao asfalto"), []),
        (Filters(modality=Modality.ROAD), [ROAD]),
        # 02:00 UTC on March 10 is still March 9 at UTC-3.
        (Filters(first_day=date(2026, 3, 9), last_day=date(2026, 3, 9)), [TRAIL]),
        (Filters(first_day=date(2026, 3, 10)), [ROAD]),
        (Filters(text="trilha", modality=Modality.ROAD), []),
    ],
)
def test_filters(filters: Filters, expected: list[Activity]) -> None:
    assert filter_activities([ROAD, TRAIL], filters) == expected
