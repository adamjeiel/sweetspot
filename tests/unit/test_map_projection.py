# SPDX-License-Identifier: GPL-3.0-only
"""Routes land on the right tiles, and never ask for too many of them."""

from sweetspot.core.mercator import MAX_TILES, project, tiles_for, view_box


def test_known_points() -> None:
    assert project(0.0, 0.0) == (0.5, 0.5)
    x, y = project(-46.63, -23.55)
    assert (int(x * 1024), int(y * 1024)) == (379, 580)  # tile of Sao Paulo at zoom 10


def test_box_keeps_the_shape_and_contains_the_points() -> None:
    left, top, right, bottom = view_box([0.3, 0.31], [0.4, 0.45], aspect=2.0)
    assert left < 0.3 and right > 0.31 and top < 0.4 and bottom > 0.45
    assert abs((right - left) / (bottom - top) - 2.0) < 1e-9


def test_tile_count_is_limited() -> None:
    for size in (1e-6, 0.001, 0.2, 1.0):
        tiles = tiles_for((0.0, 0.0, size, size), 4000)
        assert 0 < len(tiles) <= MAX_TILES
