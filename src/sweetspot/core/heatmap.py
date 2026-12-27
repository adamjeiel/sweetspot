# SPDX-License-Identifier: GPL-3.0-only
"""Which stretches of road the athlete repeats most.

Routes are lists of segments of Web Mercator points (see core/mercator.py).
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil, hypot

Point = tuple[float, float]
Route = Sequence[Sequence[Point]]

CELL = 1.6e-6  # about 60 m: two passes closer than this are the same road
NEARBY = 1.3e-3  # about 50 km: rides this close belong to the same region
MAX_JUMP = 25 * CELL  # longer than this is a gap in the recording, not a road
PICTURE_CELLS = 180  # detail kept for a small drawing
LEVELS = 4


@dataclass(frozen=True)
class HeatMap:
    """Lines in a box of width 1, with level 0 (once) to 3 (most repeated)."""

    lines: list[tuple[float, float, float, float, int]]
    height: float
    routes: int  # rides drawn
    total: int  # rides that have a position


def _center(route: Route) -> Point:
    xs = [x for segment in route for x, _ in segment]
    ys = [y for segment in route for _, y in segment]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def _main_region(routes: list[Route]) -> list[Route]:
    """Rides around the busiest place, so a trip far away does not shrink the drawing."""
    centers = [_center(route) for route in routes]

    def neighbours(center: Point) -> list[int]:
        return [
            index
            for index, other in enumerate(centers)
            if hypot(other[0] - center[0], other[1] - center[1]) <= NEARBY
        ]

    best = max((neighbours(center) for center in centers), key=len)
    return [routes[index] for index in best]


def _pairs(route: Route) -> list[tuple[Point, Point]]:
    return [
        (a, b)
        for segment in route
        for a, b in zip(segment, segment[1:], strict=False)
        if hypot(b[0] - a[0], b[1] - a[1]) <= MAX_JUMP
    ]


def _cells(a: Point, b: Point) -> list[tuple[int, int]]:
    steps = max(1, ceil(hypot(b[0] - a[0], b[1] - a[1]) / (CELL / 2)))
    return [
        (
            int((a[0] + (b[0] - a[0]) * i / steps) / CELL),
            int((a[1] + (b[1] - a[1]) * i / steps) / CELL),
        )
        for i in range(steps + 1)
    ]


def _level(count: int, highest: int) -> int:
    if count <= 1:
        return 0
    share = count / highest
    if share >= 0.8 and highest >= 3:
        return LEVELS - 1
    return 2 if share >= 0.5 else 1


def build_heatmap(routes: Sequence[Route]) -> HeatMap | None:
    """Count the rides on each stretch and fit the region into a box of width 1."""
    known = [route for route in routes if any(len(segment) > 1 for segment in route)]
    if not known:
        return None
    chosen = _main_region(known)
    pairs = [_pairs(route) for route in chosen]
    rides: Counter[tuple[int, int]] = Counter()
    for route_pairs in pairs:
        # A set, so going around a block many times in one ride counts once.
        rides.update({cell for a, b in route_pairs for cell in _cells(a, b)})
    if not rides:
        return None
    highest = max(rides.values())
    xs = [p[0] for route_pairs in pairs for pair in route_pairs for p in pair]
    ys = [p[1] for route_pairs in pairs for pair in route_pairs for p in pair]
    left, top = min(xs), min(ys)
    size = max(max(xs) - left, max(ys) - top, CELL)
    step = size / PICTURE_CELLS
    lines: dict[tuple[int, int, int, int], int] = {}
    for route_pairs in pairs:
        for segment in route_pairs:
            a, b = segment
            key = (
                round((a[0] - left) / step), round((a[1] - top) / step),
                round((b[0] - left) / step), round((b[1] - top) / step),
            )  # fmt: skip
            count = rides[int((a[0] + b[0]) / 2 / CELL), int((a[1] + b[1]) / 2 / CELL)]
            lines[key] = max(lines.get(key, 0), _level(count, highest))
    width = max(max(xs) - left, CELL)
    scale = step / width
    return HeatMap(
        lines=[
            (x1 * scale, y1 * scale, x2 * scale, y2 * scale, level)
            for (x1, y1, x2, y2), level in lines.items()
        ],
        height=(max(ys) - top) / width,
        routes=len(chosen),
        total=len(known),
    )
