# SPDX-License-Identifier: GPL-3.0-only
"""Download map tiles one at a time and keep them as the server asks.

Follows https://openfreemap.org/tos/: the app names itself, honours cache headers
and only asks for what is on screen.
"""

import json
import logging
import re
import time
from collections.abc import Callable, Mapping
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sweetspot.platform.files import atomic_write

USER_AGENT = "Sweetspot (+https://github.com/adamjeiel/sweetspot)"
DEFAULT_TTL_S = 7 * 24 * 3600
TIMEOUT_S = 10
# A vector tile starts with its first layer, or with the gzip mark.
TILE_STARTS = (b"\x1a", b"\x1f\x8b")

# Takes the address and request headers; returns status, headers and content.
Download = Callable[[str, dict[str, str]], tuple[int, Mapping[str, str], bytes]]

logger = logging.getLogger(__name__)


def download(url: str, headers: dict[str, str]) -> tuple[int, Mapping[str, str], bytes]:
    try:
        with urlopen(Request(url, headers=headers), timeout=TIMEOUT_S) as response:
            return response.status, dict(response.headers.items()), response.read()
    except HTTPError as error:
        if error.code == 304:  # the copy we have is still good
            return 304, dict(error.headers.items()), b""
        raise


def _expiry(headers: Mapping[str, str], now: float) -> float:
    age = re.search(r"max-age=(\d+)", headers.get("Cache-Control", ""))
    if age:
        return now + int(age.group(1))
    try:
        return parsedate_to_datetime(headers["Expires"]).timestamp()
    except (KeyError, ValueError, TypeError):
        return now + DEFAULT_TTL_S


def _read_info(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def cached_tile(
    folder: Path,
    url_template: str,
    tile: tuple[int, int, int],
    fetch: Download = download,
    now: float | None = None,
) -> bytes:
    """Return the tile from disk while fresh, otherwise ask the server.

    When the network fails, an old copy is better than none.
    """
    now = time.time() if now is None else now
    zoom, x, y = tile
    image = folder / str(zoom) / str(x) / f"{y}.pbf"
    info_path = image.with_suffix(".json")
    info = _read_info(info_path)
    stored = image.read_bytes() if image.is_file() else None
    if stored is not None and now < float(info.get("expires", 0)):
        return stored
    headers = {"User-Agent": USER_AGENT}
    if stored is not None:
        if info.get("etag"):
            headers["If-None-Match"] = info["etag"]
        if info.get("modified"):
            headers["If-Modified-Since"] = info["modified"]
    try:
        status, reply, content = fetch(url_template.format(z=zoom, x=x, y=y), headers)
    except OSError:
        if stored is None:
            raise
        logger.info("Using an old map tile, the server did not answer")
        return stored
    if status == 304 and stored is not None:
        content = stored
    else:
        # A hotel or company login page also answers 200; do not keep it as a map.
        if content and not content.startswith(TILE_STARTS):  # empty means nothing there
            raise OSError("The server did not send a map tile")
        atomic_write(image, content)
    fresh = {
        "expires": str(_expiry(reply, now)),
        "etag": reply.get("ETag", info.get("etag", "")),
        "modified": reply.get("Last-Modified", info.get("modified", "")),
    }
    atomic_write(info_path, json.dumps(fresh).encode("utf-8"))
    return content
