# SPDX-License-Identifier: GPL-3.0-only
"""The simplified map drawn under a route, in Web Mercator coordinates."""

from dataclasses import dataclass, field

Point = tuple[float, float]


@dataclass(frozen=True)
class Shape:
    """One area or line. `style` says what it is: "water", "road", "path"..."""

    style: str
    parts: list[list[Point]]  # rings of an area, or pieces of a line


@dataclass(frozen=True)
class Place:
    """The name of a town or neighbourhood. Lower rank means more important."""

    name: str
    rank: int
    at: Point


@dataclass(frozen=True)
class MapData:
    """What one or more tiles hold. `tiles` are the squares that were read."""

    tiles: list[tuple[int, int, int]] = field(default_factory=list)
    shapes: list[Shape] = field(default_factory=list)
    places: list[Place] = field(default_factory=list)
