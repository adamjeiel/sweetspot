# SPDX-License-Identifier: GPL-3.0-only
"""Web Mercator, the projection that map tiles use.

The world is a square from 0 to 1, with y growing to the south.
"""

from collections.abc import Sequence
from math import asinh, floor, log2, pi, radians, tan

TILE_PIXELS = 256
MAX_ZOOM = 14  # the most detailed vector tiles there are
MAX_TILES = 24
# Tiles end here; the projection goes to infinity at the poles.
MAX_LATITUDE = 85.0511

Box = tuple[float, float, float, float]  # left, top, right, bottom


def project(longitude_deg: float, latitude_deg: float) -> tuple[float, float]:
    latitude = max(-MAX_LATITUDE, min(MAX_LATITUDE, latitude_deg))
    return (longitude_deg + 180) / 360, (1 - asinh(tan(radians(latitude))) / pi) / 2


def view_box(xs: Sequence[float], ys: Sequence[float], aspect: float) -> Box:
    """A box around the points with a margin, shaped like the drawing area."""
    width = max(max(xs) - min(xs), 1e-6) * 1.15
    height = max(max(ys) - min(ys), 1e-6) * 1.15
    width, height = max(width, height * aspect), max(height, width / aspect)
    x, y = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return x - width / 2, y - height / 2, x + width / 2, y + height / 2


def tiles_for(box: Box, width_pixels: int) -> list[tuple[int, int, int]]:
    """The (zoom, x, y) tiles that cover the box about as sharp as the screen."""
    left, top, right, bottom = box
    zoom = max(0, min(MAX_ZOOM, floor(log2(width_pixels / (TILE_PIXELS * (right - left))))))
    while True:
        side = 2**zoom
        columns = range(max(0, floor(left * side)), min(side - 1, floor(right * side)) + 1)
        rows = range(max(0, floor(top * side)), min(side - 1, floor(bottom * side)) + 1)
        if len(columns) * len(rows) <= MAX_TILES or zoom == 0:
            return [(zoom, x, y) for x in columns for y in rows]
        zoom -= 1
