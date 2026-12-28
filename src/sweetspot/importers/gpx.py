# SPDX-License-Identifier: GPL-3.0-only
"""Read and validate a GPX file. The file is never modified."""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from xml.parsers import expat

from sweetspot.core.errors import ImportRejectedError
from sweetspot.core.sample import Sample


@dataclass(frozen=True)
class GpxTrack:
    """What a valid GPX file contains."""

    title: str | None
    activity_type: str | None  # None means the user must confirm it is cycling
    start_time_utc: datetime
    segments: list[list[Sample]]


def _refuse_doctype(*_: object) -> None:
    raise ImportRejectedError("import.error_unsafe_xml")


def _parse_xml(data: bytes) -> ET.Element:
    """Parse the XML, refusing DOCTYPE, which can be abused to exhaust memory."""
    checker = expat.ParserCreate()
    checker.StartDoctypeDeclHandler = _refuse_doctype
    try:
        checker.Parse(data, True)
        return ET.fromstring(data)
    except (expat.ExpatError, ET.ParseError) as exc:
        raise ImportRejectedError("import.error_corrupted") from exc


def _number(text: str | None, low: float, high: float) -> float | None:
    """Return the value only if it is a finite number inside the range."""
    try:
        value = float(text or "")
    except ValueError:
        return None
    return value if math.isfinite(value) and low <= value <= high else None


def _texts(point: ET.Element) -> tuple[dict[str, str], dict[str, str]]:
    """Text of the direct children and of everything inside, by name without namespace.

    One pass per point: searching once for each field made opening a long ride slow.
    """
    direct: dict[str, str] = {}
    for child in point:
        direct.setdefault(child.tag.rpartition("}")[2], child.text or "")
    anywhere: dict[str, str] = {}
    for node in point.iter():
        anywhere.setdefault(node.tag.rpartition("}")[2], node.text or "")
    return direct, anywhere


def _sensor(text: str | None, high: int, low: int = 0) -> int | None:
    value = _number(text, low, high)
    return None if value is None else round(value)


def _time(text: str | None) -> datetime:
    try:
        moment = datetime.fromisoformat(text or "")
    except ValueError as exc:
        raise ImportRejectedError("import.error_missing_time") from exc
    if moment.tzinfo is None:
        raise ImportRejectedError("import.error_missing_time")
    return moment.astimezone(UTC)


def _sample(
    point: ET.Element, offset_s: float, direct: dict[str, str], anywhere: dict[str, str]
) -> Sample:
    """Build one sample. A bad position rejects the file; a bad sensor value is dropped."""
    latitude = _number(point.get("lat"), -90, 90)
    longitude = _number(point.get("lon"), -180, 180)
    if latitude is None or longitude is None:
        raise ImportRejectedError("import.error_bad_position")
    return Sample(
        offset_s=offset_s,
        latitude_deg=latitude,
        longitude_deg=longitude,
        altitude_m=_number(direct.get("ele"), -500, 9000),
        heart_rate_bpm=_sensor(anywhere.get("hr"), 250, low=1),  # 0 is a lost signal
        power_w=_sensor(anywhere.get("power"), 3000),
        cadence_rpm=_sensor(anywhere.get("cad"), 250),
    )


def _segments(track: ET.Element) -> tuple[datetime, list[list[Sample]]]:
    """Read every segment, checking that time never goes backwards."""
    start: datetime | None = None
    previous = 0.0
    segments: list[list[Sample]] = []
    for segment in track.findall("{*}trkseg"):
        samples = []
        for point in segment.findall("{*}trkpt"):
            direct, anywhere = _texts(point)
            moment = _time(direct.get("time"))
            start = start or moment
            offset = (moment - start).total_seconds()
            if offset < previous:
                raise ImportRejectedError("import.error_time_order")
            previous = offset
            samples.append(_sample(point, offset, direct, anywhere))
        if samples:
            segments.append(samples)
    if start is None or sum(map(len, segments)) < 2:
        raise ImportRejectedError("import.error_no_points")
    return start, segments


def read_gpx(path: Path) -> GpxTrack:
    """Read a cycling GPX file or raise ImportRejectedError."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ImportRejectedError("import.error_unreadable") from exc
    return parse_gpx(data)


def parse_gpx(data: bytes) -> GpxTrack:
    """Validate the contents of a GPX file."""
    root = _parse_xml(data)
    tracks = root.findall("{*}trk")
    if not root.tag.endswith("gpx") or len(tracks) != 1:
        raise ImportRejectedError("import.error_no_single_track")
    activity_type = (tracks[0].findtext("{*}type") or "").strip().lower() or None
    if activity_type not in (None, "cycling"):
        raise ImportRejectedError("import.error_not_cycling", type=activity_type)
    start, segments = _segments(tracks[0])
    title = (tracks[0].findtext("{*}name") or "").strip() or None
    return GpxTrack(title, activity_type, start, segments)
