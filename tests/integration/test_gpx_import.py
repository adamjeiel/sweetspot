# SPDX-License-Identifier: GPL-3.0-only
"""Accepting and rejecting GPX files written to a temporary folder."""

from pathlib import Path

import pytest

from sweetspot.core.errors import ImportRejectedError
from sweetspot.importers.gpx import parse_gpx, read_gpx

POINT = '<trkpt lat="0" lon="{lon}"><time>2026-01-01T10:00:{second:02d}Z</time>{extra}</trkpt>'


def write(tmp_path: Path, points: str, kind: str = "cycling", head: str = "") -> Path:
    path = tmp_path / "ride.gpx"
    path.write_text(
        f'{head}<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><name>Test</name>'
        f"<type>{kind}</type><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    return path


def points(*seconds: int, extra: str = "") -> str:
    return "".join(POINT.format(lon=s / 10000, second=s, extra=extra) for s in seconds)


def test_reads_a_valid_ride(tmp_path: Path) -> None:
    extra = "<extensions><hr>140</hr></extensions>"
    track = read_gpx(write(tmp_path, points(0, 1, 2, extra=extra)))
    assert track.title == "Test"
    assert [s.offset_s for s in track.segments[0]] == [0, 1, 2]
    assert track.segments[0][0].heart_rate_bpm == 140
    assert track.segments[0][0].power_w is None


@pytest.mark.parametrize(
    ("content", "kind", "head", "key"),
    [
        (points(0, 1), "running", "", "import.error_not_cycling"),
        (points(1, 0), "cycling", "", "import.error_time_order"),
        (points(0), "cycling", "", "import.error_no_points"),
        ('<trkpt lat="0" lon="0"/>', "cycling", "", "import.error_missing_time"),
        (points(0, 1), "cycling", "<!DOCTYPE gpx>", "import.error_unsafe_xml"),
        ("<trkpt>", "cycling", "", "import.error_corrupted"),
    ],
)
def test_rejects_bad_files(tmp_path: Path, content: str, kind: str, head: str, key: str) -> None:
    with pytest.raises(ImportRejectedError) as error:
        read_gpx(write(tmp_path, content, kind, head))
    assert error.value.message_key == key


def test_impossible_sensor_values_are_dropped(tmp_path: Path) -> None:
    extra = "<extensions><hr>0</hr><cad>999</cad><power>abc</power></extensions>"
    sample = read_gpx(write(tmp_path, points(0, 1, extra=extra))).segments[0][0]
    assert (sample.heart_rate_bpm, sample.cadence_rpm, sample.power_w) == (None, None, None)


def test_rejects_position_outside_the_planet(tmp_path: Path) -> None:
    bad = points(0, 1).replace('lat="0"', 'lat="91"')
    with pytest.raises(ImportRejectedError) as error:
        read_gpx(write(tmp_path, bad))
    assert error.value.message_key == "import.error_bad_position"


def test_rejects_time_without_time_zone(tmp_path: Path) -> None:
    with pytest.raises(ImportRejectedError):
        read_gpx(write(tmp_path, points(0, 1).replace("Z<", "<")))


@pytest.mark.parametrize("content", [b"<kml/>", b"<gpx/>"])
def test_rejects_file_without_a_single_track(content: bytes) -> None:
    with pytest.raises(ImportRejectedError):
        parse_gpx(content)


def test_rejects_unreadable_file(tmp_path: Path) -> None:
    with pytest.raises(ImportRejectedError):
        read_gpx(tmp_path / "missing.gpx")
