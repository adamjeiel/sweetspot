# SPDX-License-Identifier: GPL-3.0-only
"""Fetch the map without freezing the window and draw it in the app's colours."""

import logging
import threading
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as Outline
from PySide6.QtCore import SignalInstance

from sweetspot.core.basemap import MapData, Place, Point
from sweetspot.i18n.translator import tr
from sweetspot.services.map_tiles import load_map
from sweetspot.ui import theme
from sweetspot.ui.charts import Canvas

logger = logging.getLogger(__name__)

CREDIT = "OpenFreeMap © OpenMapTiles · Data © OpenStreetMap contributors"
AREAS = ("built", "wood", "park", "water")
# Roads by importance: style, edge color, fill color and width. Lesser first.
ROADS = (
    ("street", "edge", "road", 1.4),
    ("road", "edge", "road", 2.4),
    ("major", "major_edge", "major", 3.2),
)
MAX_PLACES = 7


def fetch_in_background(
    arrived: SignalInstance,
    generation: int,
    data_folder: Path,
    url: str,
    tiles: list[tuple[int, int, int]],
) -> None:
    """Download on another thread and emit `arrived(generation, MapData)`.

    The signal must belong to a widget that outlives the drawings.
    """

    def run() -> None:
        found = load_map(data_folder, url, tiles)
        try:
            arrived.emit(generation, found)
        except RuntimeError:  # the window closed while we were downloading
            logger.info("Map arrived after the window was gone")

    # A daemon thread must not keep the app open after the window closes.
    threading.Thread(target=run, daemon=True).start()


def _outline(parts: list[list[Point]], closed: bool) -> Outline | None:
    """Join many pieces into one path, so each style is drawn in one go."""
    points: list[Point] = []
    codes = []
    for part in parts:
        if len(part) < 2:
            continue
        points.extend(part)
        codes.append(Outline.MOVETO)
        codes.extend([Outline.LINETO] * (len(part) - 1))
        if closed:
            codes[-1] = Outline.CLOSEPOLY
    return Outline(points, codes) if points else None


def _add(axes: Axes, outline: Outline | None, **look: object) -> None:
    if outline is not None:
        # add_artist leaves the view limits alone.
        axes.add_artist(PathPatch(outline, transform=axes.transData, **look))


def map_colors() -> dict[str, str]:
    """The map in shades of the theme, so it sits quietly behind the route."""
    p = theme.now
    water = theme.mix(p.primary, p.surface, 0.28)
    return {
        "land": p.alt,
        "built": p.track,
        "wood": theme.mix(p.primary, p.surface, 0.18),
        "park": theme.mix(p.primary, p.surface, 0.12),
        "water": water,
        "stream": water,
        "edge": p.line,
        "road": p.surface,
        "major_edge": p.gold_line,
        "major": p.gold_bg,
        "trail": theme.mix(p.accent, p.muted, 0.5),
    }


def _draw_shapes(axes: Axes, data: MapData) -> None:
    parts: dict[str, list[list[Point]]] = {}
    for shape in data.shapes:
        parts.setdefault(shape.style, []).extend(shape.parts)
    colors = map_colors()
    for style in AREAS:
        outline = _outline(parts.get(style, []), closed=True)
        _add(axes, outline, facecolor=colors[style], linewidth=0, zorder=0.2)
    stream = _outline(parts.get("stream", []), closed=False)
    _add(axes, stream, fill=False, edgecolor=colors["stream"], linewidth=1.2, zorder=0.3)
    roads = [
        (_outline(parts.get(style, []), closed=False), colors[edge], colors[fill], width)
        for style, edge, fill, width in ROADS
    ]
    for line, edge, _, width in roads:  # every edge first, so crossings stay clean
        _add(axes, line, fill=False, edgecolor=edge, linewidth=width + 1.2, zorder=0.4)
    for line, _, fill, width in roads:
        _add(axes, line, fill=False, edgecolor=fill, linewidth=width, zorder=0.5)
    trail = _outline(parts.get("path", []), closed=False)
    _add(
        axes,
        trail,
        fill=False,
        edgecolor=colors["trail"],
        linewidth=0.9,
        linestyle="--",
        zorder=0.6,
    )


def visible_places(places: list[Place], left: float, right: float, top: float,
                   bottom: float) -> list[Place]:  # fmt: skip
    """The most important names inside the view, far enough apart to be read."""
    gap_x, gap_y = (right - left) * 0.14, (bottom - top) * 0.08
    chosen: list[Place] = []
    for place in sorted(places, key=lambda p: (p.rank, p.name)):
        x, y = place.at
        inside = left < x < right and top < y < bottom
        crowded = any(
            abs(x - other.at[0]) < gap_x and abs(y - other.at[1]) < gap_y for other in chosen
        )
        repeated = any(place.name == other.name for other in chosen)  # border of tiles
        if inside and not crowded and not repeated and len(chosen) < MAX_PLACES:
            chosen.append(place)
    return chosen


def paint_map(canvas: Canvas, data: MapData) -> bool:
    """Draw the map behind the route. False when there is nothing to show."""
    axes = canvas.figure.axes[0]
    if not data.tiles:
        axes.set_title(tr("map.unavailable"), loc="center", fontsize=9)
        canvas.draw_idle()
        return False
    for zoom, x, y in data.tiles:
        side = 1 / 2**zoom
        corner = (x * side, y * side)
        land = Rectangle(corner, side, side, facecolor=map_colors()["land"], linewidth=0,
                         transform=axes.transData, zorder=0.1)  # fmt: skip
        axes.add_artist(land)
    _draw_shapes(axes, data)
    (left, right), (bottom, top) = axes.get_xlim(), axes.get_ylim()
    for place in visible_places(data.places, left, right, top, bottom):
        axes.text(*place.at, place.name, color=theme.now.muted, fontsize=8, ha="center",
                  clip_on=True, zorder=0.8)  # fmt: skip
    axes.text(
        0.995, 0.01, CREDIT, transform=axes.transAxes, ha="right", va="bottom", fontsize=7,
        bbox={"facecolor": theme.now.surface, "alpha": 0.85, "edgecolor": "none"},
    )  # fmt: skip
    canvas.draw_idle()
    return True
