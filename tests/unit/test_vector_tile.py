# SPDX-License-Identifier: GPL-3.0-only
"""Tiles are read into the few things we draw; damaged ones are refused."""

import gzip

import pytest

from sweetspot.core.basemap import MapData
from sweetspot.core.errors import MapDataError
from sweetspot.importers.vector_tile import read_tile


def varint(value: int) -> bytes:
    out = bytearray()
    while value > 0x7F:
        out.append(value & 0x7F | 0x80)
        value >>= 7
    return bytes([*out, value])


def message(number: int, content: bytes) -> bytes:
    return varint(number << 3 | 2) + varint(len(content)) + content


def layer(name: str, group: str, kind: int, commands: list[int]) -> bytes:
    feature = (
        message(2, varint(0) + varint(0))
        + varint(3 << 3)
        + varint(kind)
        + message(4, b"".join(varint(c) for c in commands))
    )
    body = message(1, name.encode()) + message(2, feature)
    body += message(3, b"class") + message(4, message(1, group.encode()))
    return message(3, body)


def test_reads_a_road_in_map_coordinates() -> None:
    # Move to (0, 0), then a line to (4096, 4096): the whole tile.
    content = layer("transportation", "track", 2, [9, 0, 0, 10, 8192, 8192])
    for data in (content, gzip.compress(content)):
        found = MapData()
        read_tile(data, (1, 1, 0), found)
        assert found.tiles == [(1, 1, 0)]
        assert [s.style for s in found.shapes] == ["path"]
        assert found.shapes[0].parts == [[(0.5, 0.0), (1.0, 0.5)]]


def test_damaged_tile_is_refused() -> None:
    with pytest.raises(MapDataError):
        read_tile(b"\x1a\x7f\x00", (0, 0, 0), MapData())
