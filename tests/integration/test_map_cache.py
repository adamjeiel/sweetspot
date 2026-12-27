# SPDX-License-Identifier: GPL-3.0-only
"""Tiles are kept as the server says, and the app names itself. No real network."""

from collections.abc import Mapping
from pathlib import Path

from sweetspot.platform.tile_cache import cached_tile
from sweetspot.services.map_tiles import clear_map_cache, load_map

URL = "https://example.invalid/{z}/{x}/{y}.pbf"
TILE = b"\x1a\x00"


class Server:
    def __init__(self) -> None:
        self.requests: list[dict[str, str]] = []
        self.status = 200
        self.down = False
        self.content = TILE

    def __call__(self, url: str, headers: dict[str, str]) -> tuple[int, Mapping[str, str], bytes]:
        self.requests.append(headers)
        if self.down:
            raise OSError("offline")
        reply = {"Cache-Control": "max-age=100", "ETag": "v1"}
        content = b"" if self.status == 304 else self.content
        return self.status, reply, content


def test_cache_revalidation_and_offline(tmp_path: Path) -> None:
    server = Server()
    assert cached_tile(tmp_path, URL, (3, 1, 2), server, now=0) == TILE
    assert cached_tile(tmp_path, URL, (3, 1, 2), server, now=99) == TILE
    assert len(server.requests) == 1
    assert server.requests[0]["User-Agent"].startswith("Sweetspot")
    server.status = 304
    assert cached_tile(tmp_path, URL, (3, 1, 2), server, now=101) == TILE
    assert server.requests[1]["If-None-Match"] == "v1"
    server.down = True
    assert cached_tile(tmp_path, URL, (3, 1, 2), server, now=999) == TILE


def test_stops_at_the_first_failure_and_clears(tmp_path: Path) -> None:
    server = Server()
    assert load_map(tmp_path, URL, [(1, 0, 0)], server).tiles == [(1, 0, 0)]
    server.down = True
    assert load_map(tmp_path, URL, [(1, 1, 0), (1, 1, 1)], server).tiles == []
    assert len(server.requests) == 2
    clear_map_cache(tmp_path)
    assert not (tmp_path / "tiles").exists()


def test_a_login_page_is_not_kept(tmp_path: Path) -> None:
    server = Server()
    server.content = b"<html>"
    assert load_map(tmp_path, URL, [(1, 0, 0)], server).tiles == []
    assert not list(tmp_path.rglob("*.pbf"))
