# SPDX-License-Identifier: GPL-3.0-only
"""Read the few things we draw from a Mapbox Vector Tile (OpenMapTiles layers).

The format is protocol buffers. Only the fields we use are decoded:
https://github.com/mapbox/vector-tile-spec/tree/master/2.1
"""

import zlib
from collections.abc import Iterator

from sweetspot.core.basemap import MapData, Place, Point, Shape
from sweetspot.core.errors import MapDataError

MAX_BYTES = 8 * 1024 * 1024  # a real tile is far smaller, even unpacked
LINE, POLYGON = 2, 3
PLACE_RANKS = {"city": 0, "town": 1, "village": 2, "suburb": 3, "neighbourhood": 4}
ROADS = {
    "motorway": "major", "trunk": "major", "primary": "major",
    "secondary": "road", "tertiary": "road",
    "minor": "street", "service": "street",
    "track": "path", "path": "path",
}  # fmt: skip

Field = int | bytes


def _varint(data: bytes, at: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = data[at]
        value |= (byte & 0x7F) << shift
        at += 1
        if byte < 0x80:
            return value, at
        shift += 7


def _fields(data: bytes) -> Iterator[tuple[int, Field]]:
    """Yield (field number, value) of one protocol buffers message."""
    at = 0
    while at < len(data):
        key, at = _varint(data, at)
        kind = key & 7
        value: Field
        if kind == 0:
            value, at = _varint(data, at)
        else:
            if kind == 2:
                size, at = _varint(data, at)
            elif kind in (1, 5):
                size = 8 if kind == 1 else 4
            else:
                raise MapDataError("map.unavailable")
            if at + size > len(data):
                raise MapDataError("map.unavailable")
            value, at = data[at : at + size], at + size
        yield key >> 3, value


def _packed(data: bytes) -> list[int]:
    values, at = [], 0
    while at < len(data):
        value, at = _varint(data, at)
        values.append(value)
    return values


def _value(data: bytes) -> str:
    """Only text values matter to us (class and name)."""
    for number, value in _fields(data):
        if number == 1 and isinstance(value, bytes):
            return value.decode("utf-8", "replace")
    return ""


def _geometry(commands: list[int]) -> list[list[tuple[int, int]]]:
    """Turn move, line and close commands into lists of tile positions."""
    parts: list[list[tuple[int, int]]] = []
    x = y = at = 0
    while at < len(commands):
        command, count = commands[at] & 7, commands[at] >> 3
        at += 1
        if command == 7:  # close the ring
            if parts:
                parts[-1].append(parts[-1][0])
            continue
        for _ in range(count):
            dx, dy = commands[at], commands[at + 1]
            at += 2
            x += (dx >> 1) ^ -(dx & 1)
            y += (dy >> 1) ^ -(dy & 1)
            if command == 1:
                parts.append([(x, y)])
            elif parts:
                parts[-1].append((x, y))
    return parts


def _style(layer: str, kind: int, group: str) -> str | None:
    if layer == "transportation" and kind == LINE:
        return ROADS.get(group)
    if layer == "water" and kind == POLYGON:
        return "water"
    if layer == "waterway" and kind == LINE:
        return "stream"
    if layer == "park" and kind == POLYGON:
        return "park"
    if layer == "landcover" and kind == POLYGON:
        return {"wood": "wood", "grass": "park"}.get(group)
    if layer == "landuse" and kind == POLYGON and group == "residential":
        return "built"
    return None


def _read_layer(data: bytes, tile: tuple[int, int, int], found: MapData) -> None:
    """Add the shapes and place names of one layer to `found`."""
    name, extent = "", 4096
    features: list[bytes] = []
    keys: list[str] = []
    values: list[str] = []
    for number, value in _fields(data):
        if isinstance(value, int):
            extent = value if number == 5 else extent
        elif number == 1:
            name = value.decode("utf-8", "replace")
        elif number == 2:
            features.append(value)
        elif number == 3:
            keys.append(value.decode("utf-8", "replace"))
        elif number == 4:
            values.append(_value(value))
    wanted = ("transportation", "water", "waterway", "park", "landcover", "landuse", "place")
    if name not in wanted or extent <= 0:
        return
    zoom, column, row = tile
    side = 2**zoom

    def place(x: int, y: int) -> Point:
        return (column + x / extent) / side, (row + y / extent) / side

    for feature in features:
        items = dict(_fields(feature))
        tags = _packed(bytes(items.get(2, b"")))
        properties = {keys[k]: values[v] for k, v in zip(tags[::2], tags[1::2], strict=False)}
        kind = items.get(3, 0)
        parts = _geometry(_packed(bytes(items.get(4, b""))))
        group = properties.get("class", "")
        if name == "place":
            title = properties.get("name:latin") or properties.get("name", "")
            if title and group in PLACE_RANKS and parts:
                found.places.append(Place(title, PLACE_RANKS[group], place(*parts[0][0])))
            continue
        style = _style(name, int(kind) if isinstance(kind, int) else 0, group)
        if style and parts:
            found.shapes.append(Shape(style, [[place(*p) for p in part] for part in parts]))


def read_tile(content: bytes, tile: tuple[int, int, int], found: MapData) -> None:
    """Add one tile, packed with gzip or not, to `found`."""
    try:
        if content.startswith(b"\x1f\x8b"):
            unpacker = zlib.decompressobj(wbits=31)
            content = unpacker.decompress(content, MAX_BYTES)
            if unpacker.unconsumed_tail:
                raise MapDataError("map.unavailable")
        for number, value in _fields(content):
            if number == 3 and isinstance(value, bytes):
                _read_layer(value, tile, found)
    except (zlib.error, IndexError, KeyError, ValueError) as exc:
        raise MapDataError("map.unavailable") from exc
    found.tiles.append(tile)
