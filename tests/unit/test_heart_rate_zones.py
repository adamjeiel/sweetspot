# SPDX-License-Identifier: GPL-3.0-only
"""Zones are shares of the maximum heart rate and ignore short sensor spikes."""

from sweetspot.core.zones import estimate_max_hr, main_zone, zone_floors, zone_seconds


def test_limits_for_a_maximum_of_194() -> None:
    assert zone_floors(194) == [117, 136, 156, 175]


def test_round_limits_stay_in_the_lower_zone() -> None:
    assert zone_floors(190) == [115, 134, 153, 172]


def test_time_is_split_at_the_limits() -> None:
    times = {116: 1.0, 117: 2.0, 155: 4.0, 156: 8.0, 175: 16.0}
    assert zone_seconds(times, 194) == [1.0, 2.0, 4.0, 8.0, 16.0]
    assert main_zone(times, 194) == 5


def test_no_heart_rate_gives_no_zone() -> None:
    assert main_zone({}, 194) is None
    assert estimate_max_hr({}) is None


def test_a_spike_is_not_the_maximum() -> None:
    assert estimate_max_hr({230: 1.0, 190: 10.0}) == 190
