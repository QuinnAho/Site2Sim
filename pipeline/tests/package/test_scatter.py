"""the scatter table, the rule of unreal.scatter and the patch picker, on hand-made arrays."""

import copy

import numpy as np

from site2sim.package.manifest import scatter_assets_block
from site2sim.process import scatter_tuning as T
from site2sim.process.ground_tuning import NAMES
from site2sim.process.scatter_patch import pick_patch
from site2sim.validate.scatter_checks import scatter_problems

TABLE = {c["class"]: {k: v for k, v in c.items() if k != "class"} for c in T.classes_block()}


def block():
    return T.scatter_for("hocking_hills")


def problems(b, manifest="from_block"):
    m = scatter_assets_block(b) if manifest == "from_block" else manifest
    return scatter_problems(b, list(NAMES), TABLE, m)


def test_the_table_has_13_classes_on_known_layers_and_branches():
    print(list(T.CLASSES))
    assert len(T.CLASSES) == 13
    for name, r in T.CLASSES.items():
        assert set(r["layers"]) <= set(NAMES), name
        assert r["branch"] in T.ALL_BRANCHES, name
        assert r["density_param"] in T.DENSITY_PARAMS, name
        assert r["listing"].startswith("https://www.fab.com/listings/"), name


def test_forest_floor_classes_start_at_half_an_instance_per_m2():
    total = sum(r["density_per_m2"] for r in T.CLASSES.values() if r["branch"] == "clusters_on_trees")
    print(total)
    assert abs(total - 0.5) < 1e-9


def test_the_eight_parameters_by_name():
    assert list(T.PARAMETERS) == ["Seed", "ClutterDensity", "DebrisDensity", "RockDensity", "RubbleDensity",
                                  "WaterEdgeDensity", "GrassDensity", "CullScale"]


def test_edge_and_water_edge_weights_are_narrower():
    assert T.CLASSES["concrete_chips"]["weight"] == [0.2, 0.8]
    assert T.CLASSES["reed_grass"]["weight"] == [0.2, 0.8]
    assert T.CLASSES["lady_fern"]["weight"] == [0.5, 1.0]


def test_a_site_with_no_patch_entry_has_no_block():
    assert T.scatter_for("somewhere_else") is None


def test_the_true_block_has_no_problems():
    assert problems(block()) == []


def test_a_fern_on_the_water_bed_is_named():
    b = block()
    next(c for c in b["classes"] if c["class"] == "lady_fern")["layers"] = ["water_bed"]
    got = problems(b)
    print(got)
    assert got == ["lady_fern: layers ['water_bed'], the table gives ['forest_floor']"]


def test_a_layer_that_is_not_painted_a_branch_and_numbers_are_named():
    b = block()
    c = b["classes"][0]
    c["layers"] = ["moss"]
    c["branch"] = "logs"
    c["density_per_m2"] = 0
    c["scale"] = [1.2, 0.8]
    c["weight"] = [0.5, 1.5]
    got = problems(b)
    print(got)
    assert any("layer moss is not a paint layer" in p for p in got)
    assert any("branch logs" in p for p in got)
    assert any("density 0 per m2" in p for p in got)
    assert any("scale [1.2, 0.8], want a min under a max" in p for p in got)
    assert any("weight [0.5, 1.5] is out of range" in p for p in got)


def test_a_missing_license_and_a_stale_manifest_are_named():
    b = block()
    m = scatter_assets_block(b)
    m[2] = {**m[2], "license": " "}
    got = problems(b, m)
    print(got)
    assert "oak_branch: site.json has no license" in got
    assert any("do not match" in p for p in got)
    assert "site.json has no scatter_assets block" in problems(b, None)


def test_a_dropped_class_is_named():
    b = copy.deepcopy(block())
    b["classes"] = [c for c in b["classes"] if c["class"] != "pebbles"]
    assert "pebbles: in the scatter table, missing from build.json" in problems(b)


def masks_and_trees():
    # a 100 x 100 vertex site at 1 m. layers a to e each fill a 10 x 10 corner block of one 40 m square
    # at rows 50 to 89, columns 50 to 89, so that square holds 5 layers at 1% of 1600 = 16 cells, and
    # the square at the north west corner holds none of them
    m = {k: np.zeros((100, 100), np.uint8) for k in "abcde"}
    for i, k in enumerate("abcde"):
        m[k][50 + 8 * i: 58 + 8 * i, 50 + 8 * i: 58 + 8 * i] = 255
    trees = np.array([[60.5, 60.5]] * 30)  # 30 trees in the south east square
    return m, trees


def test_the_picker_finds_the_square_that_holds_layers_and_trees():
    m, trees = masks_and_trees()
    got = pick_patch(m, trees, (0.0, 0.0), 100.0, (0.0, 0.0), 40.0, 5.0, 5, 0.01, 30, 5000.0)
    print(got)
    assert got["trees"] == 30
    assert got["x_min_cm"] <= 5000.0 and got["x_max_cm"] > 8900.0
    assert all(v >= 0.01 for v in got["shares"].values())


def test_the_picker_gives_none_when_a_rule_cannot_be_met():
    m, trees = masks_and_trees()
    # 31 trees wanted, 30 exist
    assert pick_patch(m, trees, (0.0, 0.0), 100.0, (0.0, 0.0), 40.0, 5.0, 5, 0.01, 31, 5000.0) is None
    # a 6th layer wanted, 5 exist
    m["f"] = np.zeros((100, 100), np.uint8)
    assert pick_patch(m, trees, (0.0, 0.0), 100.0, (0.0, 0.0), 40.0, 5.0, 6, 0.01, 30, 5000.0) is None
    # a radius too short to reach the south east square, about 70 m from the target
    del m["f"]
    assert pick_patch(m, trees, (0.0, 0.0), 100.0, (0.0, 0.0), 40.0, 5.0, 5, 0.01, 30, 20.0) is None


def test_the_nearest_qualifying_square_wins():
    m, trees = masks_and_trees()
    # every square that covers the corner blocks qualifies, with a target on the south east side the
    # chosen one must be the one nearest to it, so its centre is within one step of the best possible
    got = pick_patch(m, trees, (0.0, 0.0), 100.0, (9000.0, 9000.0), 40.0, 5.0, 5, 0.01, 30, 5000.0)
    print(got)
    cx = (got["x_min_cm"] + got["x_max_cm"]) / 2
    assert cx >= 7000.0


def test_the_patch_bounds_in_the_table_are_a_256_m_square():
    p = T.PATCHES["hocking_hills"]
    assert p["x_max_cm"] - p["x_min_cm"] == 25600.0
    assert p["y_max_cm"] - p["y_min_cm"] == 25600.0


def test_a_package_before_0_5_0_gives_no_result():
    from types import SimpleNamespace

    from site2sim.validate.scatter_checks import scatter

    out = scatter(SimpleNamespace(build={"schema_version": "0.4.0", "paint_layers": []}, manifest={}))
    print(out)
    assert out.no_result and out.evidence.startswith("no result")
