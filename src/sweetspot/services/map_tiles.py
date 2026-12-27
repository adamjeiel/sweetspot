# SPDX-License-Identifier: GPL-3.0-only
"""The map behind a route. The only part of the app that uses the network."""

import logging
import shutil
from pathlib import Path

from sweetspot.core.basemap import MapData
from sweetspot.core.errors import MapDataError
from sweetspot.importers.vector_tile import read_tile
from sweetspot.platform.tile_cache import Download, cached_tile, download

FOLDER = "tiles"  # not part of backups: it can always be downloaded again

logger = logging.getLogger(__name__)

Tile = tuple[int, int, int]


def load_map(
    data_folder: Path, url_template: str, tiles: list[Tile], fetch: Download = download
) -> MapData:
    """Return what could be had of these tiles.

    Stops at the first failure, so a server that is down is not hammered.
    """
    found = MapData()
    for tile in tiles:
        try:
            content = cached_tile(data_folder / FOLDER, url_template, tile, fetch)
            read_tile(content, tile, found)
        except (OSError, ValueError, KeyError, IndexError, MapDataError):
            logger.warning("Could not load the map", exc_info=True)
            break
    return found


def clear_map_cache(data_folder: Path) -> None:
    """Forget every stored tile, which also forgets where the rides were."""
    folder = data_folder / FOLDER
    if folder.exists():
        shutil.rmtree(folder)
