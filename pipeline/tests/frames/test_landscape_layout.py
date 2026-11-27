"""landscape layout: vertex counts and the choice of layout, checked against hand-worked values."""

import pytest

from site2sim.frames.landscape_layout import (
    Layout,
    layout_for_extent,
    layout_for_vertices,
    valid_layouts,
)


def test_2017_is_16_by_2_by_63():
    # worked by hand: 16 * 2 * 63 + 1 = 2016 + 1 = 2017
    lay = Layout(16, 2, 63)
    print(lay, lay.vertices)
    assert lay.vertices == 2017
    assert lay.quads == 2016


def test_bad_layouts_are_refused():
    # 17 components breaks the world partition limit, 3 sections and 64 quads are not allowed
    for args in [(17, 1, 63), (0, 1, 63), (4, 3, 63), (4, 1, 64)]:
        print("refused", args)
        with pytest.raises(ValueError):
            Layout(*args)


def test_valid_layouts_count_and_limits():
    # worked by hand: 16 component counts x 2 section counts x 6 quad sizes = 192.
    # the biggest is 16 * 2 * 255 + 1 = 8161, under 8192, so none drop out.
    lays = valid_layouts()
    biggest = max(lay.vertices for lay in lays)
    print(f"{len(lays)} layouts, biggest {biggest}")
    assert len(lays) == 192
    assert biggest == 8161


def test_exact_vertex_count_2017():
    # worked by hand: 2016 = c * s * q with c <= 16. q = 63 gives c * s = 32, only 16 x 2.
    # 2016 / 7, / 15, / 31, / 127, / 255 are not whole numbers that fit.
    lay = layout_for_vertices(2017)
    print(lay)
    assert lay == Layout(16, 2, 63)


def test_tie_goes_to_fewer_components():
    # worked by hand: 504 = 8 * 1 * 63 = 4 * 2 * 63. fewer components wins, so 4 x 2 x 63.
    lay = layout_for_vertices(505)
    print(lay)
    assert lay == Layout(4, 2, 63)


def test_inexact_count_rounds_up_to_the_next_layout():
    # worked by hand: 2001 needs at least 2000 quads. 32 * 63 = 2016 is the smallest product >= 2000
    # (16 * 127 = 2032, 8 * 255 = 2040, 64 * 31 is over 32 component-sections). so 2017.
    lay = layout_for_vertices(2001)
    print(lay, lay.vertices)
    assert lay.vertices == 2017


def test_2km_at_1m_is_2017():
    # worked by hand: 2000 m / 1 m = 2000 quads, 2001 vertices, rounds up to 2017
    lay = layout_for_extent(2000.0, 1.0)
    print(lay, lay.vertices)
    assert lay == Layout(16, 2, 63)


def test_small_extent_gives_the_smallest_layout():
    # worked by hand: 5 m at 1 m is 6 vertices, the smallest layout is 1 * 1 * 7 + 1 = 8
    lay = layout_for_extent(5.0, 1.0)
    print(lay, lay.vertices)
    assert lay == Layout(1, 1, 7)


def test_too_big_is_refused():
    # worked by hand: 8162 vertices is past the biggest world partition layout (8161)
    with pytest.raises(ValueError):
        layout_for_vertices(8162)
    with pytest.raises(ValueError):
        layout_for_extent(10_000.0, 1.0)
