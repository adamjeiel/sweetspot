# SPDX-License-Identifier: GPL-3.0-only
"""Build the heat map from the stored activity files. Offline, no map behind it.

Reading every file again would be slow, so a thinned copy of each route is kept
in `routes/`. It holds positions, is not part of backups and is removed when the
activity is deleted.
"""

import json
import logging
from collections.abc import Sequence
from math import hypot
from pathlib import Path

from sweetspot.core.activity import Activity
from sweetspot.core.errors import ActivityFileError
from sweetspot.core.heatmap import CELL, HeatMap, Point, build_heatmap
from sweetspot.core.mercator import project
from sweetspot.platform.files import atomic_write
from sweetspot.services.activity_details import read_series

FOLDER = "routes"

logger = logging.getLogger(__name__)


def _thin(library: Path, activity: Activity) -> list[list[Point]]:
    """Points about 25 m apart are plenty for counting and drawing."""
    route = []
    for segment in read_series(library, activity):
        kept: list[Point] = []
        for sample in segment:
            if sample.longitude_deg is None or sample.latitude_deg is None:
                continue
            x, y = project(sample.longitude_deg, sample.latitude_deg)
            if not kept or hypot(x - kept[-1][0], y - kept[-1][1]) >= CELL * 0.4:
                kept.append((round(x, 8), round(y, 8)))
        route.append(kept)
    return route


def _route(data_folder: Path, library: Path, activity: Activity) -> list[list[Point]]:
    cache = data_folder / FOLDER / f"{activity.file_hash}.json"
    try:
        stored = json.loads(cache.read_text(encoding="utf-8"))
        return [[(float(x), float(y)) for x, y in segment] for segment in stored]
    except (OSError, ValueError, TypeError):
        pass
    route = _thin(library, activity)
    try:
        atomic_write(cache, json.dumps(route).encode("utf-8"))
    except OSError:
        logger.warning("Could not keep a route copy", exc_info=True)
    return route


def _forget_deleted(data_folder: Path, activities: Sequence[Activity]) -> None:
    wanted = {activity.file_hash for activity in activities}
    for path in (data_folder / FOLDER).glob("*.json"):
        if path.stem not in wanted:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logger.warning("Could not remove a route copy", exc_info=True)


def load_heatmap(
    data_folder: Path, library: Path, activities: Sequence[Activity]
) -> HeatMap | None:
    """Safe to call away from the window: it uses files only, not the database."""
    _forget_deleted(data_folder, activities)
    routes = []
    for activity in activities:
        try:
            routes.append(_route(data_folder, library, activity))
        except ActivityFileError:
            logger.warning("Activity %s left out of the heat map", activity.id)
    return build_heatmap(routes)
