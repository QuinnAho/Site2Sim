"""the tree step's pure rules, with no unreal: the variants, the bounds check, the box, the tiles and the dump
row. numbers worked by hand.

the landscape corner is at (-1000, -1000) cm and tiles are 1000 cm wide, so tile (0, 0) is x and y -1000 to 0
and tile (1, 0) is x 0 to 1000.
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PLUGIN = HERE.parents[1] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import tree_rules as R  # noqa: E402

ORIGIN = (-1000.0, -1000.0)
TILE = 1000.0
TREES = {"assets": [
    {"variant": "english_oak_a", "asset": "english_oak", "path": "/Game/A", "bounds_height_m": 17.79},
    {"variant": "english_oak_d", "asset": "english_oak", "path": "/Game/D", "bounds_height_m": 8.45}]}


def row(i, v, x, y, z=100.0, yaw=10.0, s=1.0):
    return {"id": str(i), "variant": v, "x_cm": str(x), "y_cm": str(y), "base_z_cm": str(z),
            "yaw_deg": str(yaw), "scale": str(s)}


def test_variants_come_from_the_assets_and_a_block_without_assets_has_none():
    v = R.variants(TREES)
    print(v)
    assert v == {"english_oak_a": {"path": "/Game/A", "bounds_height_m": 17.79},
                 "english_oak_d": {"path": "/Game/D", "bounds_height_m": 8.45}}
    assert R.variants({"file": "unreal/trees.csv"}) == {}


def test_bounds_pass_inside_one_percent_and_fail_outside_it_or_when_missing():
    want = R.variants(TREES)
    # 1% of 17.79 is 0.1779: 17.95 is 0.16 off (ok), 18.0 is 0.21 off (fails)
    assert R.bounds_problems(want, {"english_oak_a": 17.95, "english_oak_d": 8.45}, 0.01) == []
    bad = R.bounds_problems(want, {"english_oak_a": 18.0, "english_oak_d": None}, 0.01)
    print(bad)
    assert len(bad) == 2
    assert bad[0].startswith("english_oak_a: bounds height 18.00 m in the engine, build.json says 17.79 m")
    assert bad[1].startswith("english_oak_d: no asset at /Game/D")


def test_the_box_is_min_inclusive_max_exclusive_and_null_is_everything():
    b = {"x_min_cm": 0.0, "x_max_cm": 10.0, "y_min_cm": 0.0, "y_max_cm": 10.0}
    assert R.inside(0.0, 0.0, b) and R.inside(9.99, 9.99, b)
    assert not R.inside(10.0, 5.0, b) and not R.inside(5.0, 10.0, b) and not R.inside(-0.01, 5.0, b)
    assert R.inside(1e9, -1e9, None)


def test_tiles_group_by_tile_and_variant_sorted_by_id_inside_the_box_only():
    rows = [row(5, "english_oak_a", -500, -500), row(2, "english_oak_a", -10, -990),
            row(3, "english_oak_d", 500, -500), row(4, "english_oak_a", 999, -1),
            row(9, "english_oak_a", 5000, 5000)]
    box = {"x_min_cm": -1000.0, "x_max_cm": 1000.0, "y_min_cm": -1000.0, "y_max_cm": 0.0}
    g = R.tiles(rows, box, ORIGIN, TILE, R.variants(TREES))
    print(g)
    assert list(g) == [((0, 0), "english_oak_a"), ((1, 0), "english_oak_a"), ((1, 0), "english_oak_d")]
    assert [t[0] for t in g[((0, 0), "english_oak_a")]] == [2, 5]
    assert g[((1, 0), "english_oak_a")] == [(4, 999.0, -1.0, 100.0, 0.0, 10.0, 0.0, 1.0)]
    assert R.counts(g) == {"english_oak_a": 3, "english_oak_d": 1}
    # with no box the tree at (5000, 5000) is placed too, in tile (6, 6)
    assert ((6, 6), "english_oak_a") in R.tiles(rows, None, ORIGIN, TILE, R.variants(TREES))


def test_a_row_with_a_variant_build_json_does_not_name_fails_with_its_name():
    with pytest.raises(ValueError, match="english_oak_b"):
        R.tiles([row(1, "english_oak_b", 0, 0)], None, ORIGIN, TILE, R.variants(TREES))


def test_tile_centre_and_label():
    # tile (1, 0): x 0 to 1000, y -1000 to 0
    assert R.tile_centre((1, 0), ORIGIN, TILE) == (500.0, -500.0)
    assert R.tile_label("S2S_Trees", (1, 0)) == "S2S_Trees_01_00"


def test_variant_tag_and_dump_row():
    assert R.variant_of(["x", "s2s.trees.english_oak_c"]) == "english_oak_c"
    assert R.variant_of(["s2s.scatter.fern"]) is None
    d = R.dump_row(12.0, "english_oak_a", -5120.004, 1.0, 27410.456, -143.21234, 1.1242281, None)
    print(d)
    assert d == {"id": 12, "variant": "english_oak_a", "x": -5120.0, "y": 1.0, "z": 27410.46, "yaw": -143.212,
                 "scale": 1.124228, "ground_z": None}
