"""the pure rules of the report page: kinds, ramps, shading, class tables, grid and coordinate maths.
expected values are worked by hand in the comments."""

import math

import numpy as np

from site2sim.frames.site_frame import SiteFrame, site_to_geo
from site2sim.report import style
from site2sim.report import tuning as T


def test_kind_comes_from_the_entry_and_the_file_shape():
    cases = [
        ({"id": "height", "units": "metre"}, 1, "float32", False, "height"),
        ({"id": "canopy", "units": "metre"}, 1, "float32", False, "ramp"),
        ({"id": "slope", "units": "degree"}, 1, "float32", False, "ramp"),
        ({"id": "imagery", "units": None}, 4, "uint8", False, "imagery"),
        ({"id": "biome"}, 1, "uint8", True, "class"),
        ({"id": "mystery"}, 1, "uint8", False, "class"),  # whole numbers and no units: codes
        ({"id": "pair", "units": "metre"}, 2, "float32", False, "none"),
        ({"id": "roads", "file": "layers/vectors/roads.parquet"}, None, None, False, "vector"),
        ({"id": "cplx"}, 1, "complex64", False, "none"),
    ]
    for entry, count, dtype, table, want in cases:
        got = style.classify_layer(entry, count, dtype, table)
        print(entry["id"], count, dtype, "->", got)
        assert got == want


def test_ramp_indices_by_hand():
    # lo 0, hi 10, 255 levels: 0 -> 1, 10 -> 255, 5 -> 1 + rint(0.5 * 254) = 128, nan -> 0, 99 clips to 255
    got = style.ramp_indices(np.array([0.0, 10.0, 5.0, np.nan, 99.0]), 0.0, 10.0)
    print(got)
    assert got.tolist() == [1, 255, 128, 0, 255]


def test_ramp_palette_ends_are_the_stops():
    pal = style.ramp_palette(T.RAMPS["canopy"])
    print(pal[:6], pal[-3:])
    assert len(pal) == 3 * (T.RAMP_LEVELS + 1)
    assert pal[3:6] == [244, 240, 200] and pal[-3:] == [20, 80, 40]


def test_interp_midpoint():
    # halfway between (0, 0,0,0) and (1, 100,200,50) is 50, 100, 25
    got = style.interp_stops(((0.0, 0, 0, 0), (1.0, 100, 200, 50)), 0.5)
    print(got)
    assert got.tolist() == [50.0, 100.0, 25.0]


def test_hillshade_flat_and_slopes_by_hand():
    alt = 45.0
    flat = style.hillshade(np.zeros((5, 5)), 1.0, 270.0, alt, 1.0)
    # flat: normal is straight up, light is sin(altitude) = 0.70711
    print("flat", flat[2, 2])
    assert math.isclose(flat[2, 2], math.sin(math.radians(alt)), rel_tol=1e-9)
    # ground rising to the east by 1 m per m faces west. normal (-1, 0, 1) / sqrt 2
    # light from the west at 45 degrees: (-0.7071, 0, 0.7071) . (-1, 0, 1) / 1.4142 = 1.0
    # light from the east: (0.7071, 0, 0.7071) . (-1, 0, 1) / 1.4142 = 0.0
    east_up = np.tile(np.arange(5.0), (5, 1))
    west_light = style.hillshade(east_up, 1.0, 270.0, alt, 1.0)[2, 2]
    east_light = style.hillshade(east_up, 1.0, 90.0, alt, 1.0)[2, 2]
    print("rising east, light from west", west_light, "from east", east_light)
    assert math.isclose(west_light, 1.0, rel_tol=1e-9) and abs(east_light) < 1e-9
    # rows run south, so a surface that rises toward row 0 rises to the north and faces south
    north_up = np.tile(np.arange(4.0, -1.0, -1.0)[:, None], (1, 5))
    south_light = style.hillshade(north_up, 1.0, 180.0, alt, 1.0)[2, 2]
    north_light = style.hillshade(north_up, 1.0, 0.0, alt, 1.0)[2, 2]
    print("rising north, light from south", south_light, "from north", north_light)
    assert math.isclose(south_light, 1.0, rel_tol=1e-9) and abs(north_light) < 1e-9


def test_relief_keeps_the_tint_on_flat_ground_and_masks_holes():
    h = np.full((5, 5), 10.0)
    h[0, 0] = np.nan
    rgb, ok = style.relief_rgb(h, 0.0, 20.0, 1.0)
    print("pixel", rgb[2, 2], "mask corner", ok[0, 0])
    # flat light = sin(40) so gain is 1 and the pixel is the tint at t 0.5, between stops 0.35 and 0.65
    want = np.rint(style.interp_stops(T.RELIEF_TINT, 0.5))
    assert rgb[2, 2].tolist() == want.tolist()
    assert not ok[0, 0] and ok[2, 2]


def test_class_table_shapes_and_stable_colours():
    want = {11: {"name": "water", "colour": None}, 42: {"name": "forest", "colour": None}}
    assert style.parse_class_table({"11": "water", "42": "forest"}) == want
    assert style.parse_class_table([{"code": 11, "name": "water"}, {"value": 42, "label": "forest"}]) == want
    assert style.parse_class_table([[11, "water"], [42, "forest"]]) == want
    assert style.parse_class_table("junk") == {} and style.parse_class_table([{"x": 1}]) == {}
    assert style.parse_class_table({"0": None})[0]["name"] is None
    # the same code always gets the same colour, near codes differ, and a given colour wins
    near = [style.class_colour(c) for c in range(7292, 7300)]
    print(near)
    assert near == [style.class_colour(c) for c in range(7292, 7300)] and len(set(near)) == len(near)
    assert style.class_colour(5, "#AABBCC") == "#aabbcc"
    assert style.class_colour(5, "red") == style.class_colour(5)


def test_display_numbers_and_shares_by_hand():
    # 4 significant digits: 218.70379638671875 -> 218.7, 0.152001529547715 -> 0.152, 1e-09 stays, ints stay
    vals = (218.70379638671875, 0.152001529547715, 1e-09, 4062749, -2.021788742996451)
    got = [style.display_number(v) for v in vals]
    print(got)
    assert got == [218.7, 0.152, 1e-09, 4062749, -2.022]
    # 1 of 8 cells is 12.5 percent, 1 of 10000 is under a tenth
    assert style.share_text(1, 8) == "12.5%" and style.share_text(1, 10000) == "under 0.1%"


def test_grid_box_and_lattice():
    # 10 x 10 cells at 1 m, corner (-5, 5): spans east -5 .. 5 and north 5 .. -5
    box = style.grid_box([1.0, 0.0, -5.0, 0.0, -1.0, 5.0], 10, 10)
    print(box)
    assert (box["east"], box["south"], box["pitch"]) == (5.0, -5.0, 1.0)
    frame = SiteFrame(45.0, 6.0)
    lat = style.latlon_lattice(frame, box, 3, site_to_geo)
    # the middle of a 3 x 3 lattice is the site centre, and north is up so row 0 has the higher latitude
    print(lat["lat"][1][1], lat["lon"][1][1], lat["lat"][0][1], lat["lat"][2][1])
    assert abs(lat["lat"][1][1] - 45.0) < 1e-6 and abs(lat["lon"][1][1] - 6.0) < 1e-6
    assert lat["lat"][0][1] > lat["lat"][2][1] and lat["lon"][1][0] < lat["lon"][1][2]


def test_null_and_nested_values_show_without_a_crash():
    from site2sim.report.page import value_text
    assert value_text(None) == "—"
    assert value_text({"a": None, "b": {"c": [1.23456, 2]}}) == "a: —, b: {c: [1.235, 2]}"
    assert style.display_number(None) is None
