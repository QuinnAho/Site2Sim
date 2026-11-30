"""the scatter step's pure rules, with no unreal: meshes by scan id, branches, the patch box and volume,
tree points, cluster and sampler numbers, cull and collision, the dump and its counts. numbers worked by
hand."""
import math
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PLUGIN = HERE.parents[1] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
sys.path.insert(0, str(HERE))
import s2sue  # noqa: E402
from site2sim_build import scatter_rules as R  # noqa: E402

ROOTS = ("/Game/Fab/Megascans/3D", "/Game/Fab/Megascans/Plants")


def row(name, branch="rocks", layers=("rock",), density=0.1, scale=(0.5, 1.0), cull=(64.0, 128.0)):
    return {"class": name, "branch": branch, "layers": list(layers), "weight": [0.5, 1.0],
            "density_param": "RockDensity", "density_per_m2": density, "scale": list(scale),
            "slope_max_deg": 60.0,
            "cull_m": list(cull), "sink_cm": 5.0, "scan_id": "abc", "listing": "https://www.fab.com/listings/x"}


def build(patch):
    return {"location_cm": {"x": -1000.0, "y": -2000.0, "z": 0.0},
            "scale_cm": {"x": 100.0, "y": 100.0, "z": 25.0},
            "landscape": {"vertices": 11}, "height_encoding": {"min_m": 200.0, "max_m": 300.0},
            "scatter": {"patch": patch, "classes": [], "branches": []}}


def test_find_meshes_takes_only_the_scans_static_meshes():
    paths = ["/Game/Fab/Megascans/3D/rocks_small_pack_abc/Medium/abc_tier_2/StaticMeshes/abc_000.abc_000",
             "/Game/Fab/Megascans/3D/rocks_small_pack_abc/Medium/abc_tier_2/StaticMeshes/abc_001",
             "/Game/Fab/Megascans/3D/rocks_small_pack_abc/Medium/abc_tier_2/Materials/MI_abc.MI_abc",
             "/Game/Fab/Megascans/Plants/plant_abc/Medium/FoliageTypes/FT_abc_VarA.FT_abc_VarA",
             "/Game/Fab/Megascans/3D/rocks_xabc/Medium/StaticMeshes/other.other",
             "/Game/Elsewhere/thing_abc/StaticMeshes/x.x"]
    got = R.find_meshes("abc", paths, ROOTS)
    print(got)
    base = "/Game/Fab/Megascans/3D/rocks_small_pack_abc/Medium/abc_tier_2/StaticMeshes"
    assert got == [f"{base}/abc_000.abc_000", f"{base}/abc_001.abc_001"]
    assert R.find_meshes("zzz", paths, ROOTS) == []


def test_by_branch_keeps_listed_order_drops_grass_and_unlisted():
    sc = {"branches": ["rocks", "edges"],
          "classes": [row("a"), row("g", branch="grass"), row("b", branch="edges"),
                      row("w", branch="water_edge")]}
    got = R.by_branch(sc)
    print({k: [c["class"] for c in v] for k, v in got.items()})
    assert list(got) == ["rocks", "edges"]
    assert [c["class"] for c in got["rocks"]] == ["a"] and [c["class"] for c in got["edges"]] == ["b"]
    assert R.missing_branches(["rocks", "logs"], ["rocks"]) == ["logs"]


def test_patch_box_and_volume():
    b = build({"x_min_cm": -500.0, "x_max_cm": 500.0, "y_min_cm": 0.0, "y_max_cm": 2000.0})
    assert R.patch_box(b) == (-500.0, 500.0, 0.0, 2000.0)
    # z: 200 m to 300 m, plus 10 m each side, so 19000 to 31000 cm, centre 25000, half 6000 cm
    centre, scale = R.volume(b, 1000.0, 100.0)
    print(centre, scale)
    assert centre == (0.0, 1000.0, 25000.0)
    assert scale == (5.0, 10.0, 60.0)
    # no patch: the whole landscape, 10 quads of 1 m from the corner
    assert R.patch_box(build(None)) == (-1000.0, 0.0, -2000.0, -1000.0)


def test_trees_near_takes_those_whose_cluster_reaches_the_box():
    rows = [{"id": "1", "x_cm": "0", "y_cm": "0", "z_cm": "5"},
            {"id": "2", "x_cm": "650", "y_cm": "0", "z_cm": "5"},
            {"id": "3", "x_cm": "450", "y_cm": "0", "z_cm": "5"}]
    got = R.trees_near(rows, (-100.0, 100.0, -100.0, 100.0), 500.0)
    print(got)
    assert got == [(0.0, 0.0, 5.0, 1), (450.0, 0.0, 5.0, 3)]


def test_cluster_numbers():
    # 0.1 per m2 over a 5.5 m disc (95.03 m2): 9.5 -> 10 points
    assert R.cluster_size(0.1, 5.5) == round(0.1 * math.pi * 30.25) == 10
    assert R.cluster_size(0.0001, 1.0) == 1
    a, b = R.cluster_offsets(19, 550.0, 7), R.cluster_offsets(19, 550.0, 7)
    assert a == b and len(a) == 19
    assert all(math.hypot(x, y) <= 550.0 for x, y in a)
    assert R.cluster_offsets(19, 550.0, 8) != a


def test_rates_slope_seeds_cull_collision():
    assert R.slope_floor(60.0) == pytest.approx(0.5)
    # by name, so the same class keeps its seed whatever else is in the table
    assert R.class_seed("fern", 100) != R.class_seed("stone", 100)
    assert R.class_seed("fern", 100) == R.class_seed("fern", 100)
    assert R.cull_cm((64.0, 128.0), 0.5) == (3200, 6400)
    assert R.cull_cm((64.0, 128.0), 1.0) == (6400, 12800)
    # a 60 cm boulder at 1.4 times is 84 cm, under 1 m: no collision. at 2.0 times it is 120 cm
    assert R.wants_collision(60.0, 1.4, 100.0) is False
    assert R.wants_collision(60.0, 2.0, 100.0) is True


def test_class_plan_has_every_number_a_chain_needs():
    p = R.class_plan(row("a"), {"CullScale": 0.5}, ["m1", "m2"], 30.0,
                     {"cluster_radius_m": 5.5, "cluster_seed": 1, "sampler_seed": 2,
                      "collision_min_cm": 100.0})
    print(p)
    assert p["rate"] == 0.1 and len(p["cluster"]) == 10
    assert p["cull"] == (3200, 6400) and p["collision"] is False and p["tag"] == "s2s.scatter.a"
    assert p["weight"] == (0.5, 1.0) and p["scale"] == (0.5, 1.0) and p["sink_cm"] == 5.0
    assert R.param_types({"Seed": 1, "RockDensity": 1.0}) == {"Seed": "int", "RockDensity": "double"}


def test_dump_rows_and_counts():
    comps = [(["s2s.scatter.fern", "PCG Generated Component"], [(1.0, 2.0, 3.0), (4.123456, 5.0, 6.0)]),
             (["PCG Generated Component"], [(9.0, 9.0, 9.0)]),
             (["s2s.scatter.stone"], [(7.0, 8.0, 9.0)])]
    rows = R.dump_rows(comps)
    print(rows)
    assert rows == [{"class": "fern", "x": 1.0, "y": 2.0, "z": 3.0},
                    {"class": "fern", "x": 4.12, "y": 5.0, "z": 6.0},
                    {"class": "stone", "x": 7.0, "y": 8.0, "z": 9.0}]
    assert R.counts(rows) == {"fern": 2, "stone": 1}
    classes = [row("fern", layers=("forest_floor",)), row("stone", layers=("rock", "bare_soil"))]
    assert R.counts_by_layer({"fern": 2, "stone": 1}, classes) == {"forest_floor": 2, "rock+bare_soil": 1}


def test_s2sue_generates_only_after_a_build_that_made_the_scatter():
    with_block, without = {"scatter": {"classes": []}}, {}
    assert s2sue.wants_generate(with_block, None) is True
    assert s2sue.wants_generate(with_block, "step_scatter") is True
    assert s2sue.wants_generate(with_block, "step_terrain,step_light") is False
    assert s2sue.wants_generate(without, None) is False


def test_grass_varieties_split_the_density_in_the_engines_unit():
    sc = {"classes": [row("clumps", branch="grass", layers=("grass",), density=3.0, cull=(50.0, 100.0)),
                      row("tall", branch="grass", layers=("grass",), density=1.0), row("fern")]}
    got = R.grass_classes(sc)
    print({k: [c["class"] for c in v] for k, v in got.items()})
    assert list(got) == ["grass"] and [c["class"] for c in got["grass"]] == ["clumps", "tall"]
    # 3 per m2 is 300 per 10 x 10 m, over 3 meshes 100 each, at GrassDensity 0.5 50 each
    v = R.grass_varieties(got["grass"][0], 3, {"GrassDensity": 0.5, "CullScale": 1.0})
    print(v)
    assert v == {"density_per_100m2": 50.0, "cull_cm": (5000, 10000), "scale": (0.5, 1.0)}


def tree(i, x, y, z):
    return {"id": str(i), "x_cm": str(x), "y_cm": str(y), "z_cm": str(z)}


def test_view_spot_takes_the_densest_then_flattest_tree_inside_the_inset():
    box = (0.0, 10000.0, 0.0, 10000.0)
    rows = [tree(1, 5000, 5000, 0), tree(2, 5400, 5000, 300),   # near the middle, on a slope
            tree(3, 2500, 2500, 100), tree(4, 2600, 2500, 100),  # flat pair, further out
            tree(5, 100, 100, 0), tree(6, 150, 100, 0)]          # flat, but outside the 2000 inset
    got = R.view_spot(rows, box, 2000.0, 1000.0)
    print(got)
    # trees 3 and 4 tie on count and flatness, 4 is nearer the middle
    assert got[:3] == (2600.0, 2500.0, 100.0)
    # looking from (2600, 2500) at the middle (5000, 5000): atan2(2500, 2400) = 46.17 degrees
    assert got[3] == pytest.approx(math.degrees(math.atan2(2500, 2400)))


def test_step_ahead_moves_along_the_yaw():
    # yaw 0 is +x, yaw 90 is +y (south): 200 cm from (100, 100)
    assert R.step_ahead(100.0, 100.0, 0.0, 200.0) == pytest.approx((300.0, 100.0))
    assert R.step_ahead(100.0, 100.0, 90.0, 200.0) == pytest.approx((100.0, 300.0))


def test_view_spot_none_when_no_tree_fits():
    assert R.view_spot([tree(1, 50, 50, 0)], (0.0, 10000.0, 0.0, 10000.0), 2000.0, 1000.0) is None
    assert R.view_spot([], (0.0, 10000.0, 0.0, 10000.0), 2000.0, 1000.0) is None


def test_view_spot_prefers_a_crowd_of_trees_over_a_lone_flat_one():
    box = (0.0, 10000.0, 0.0, 10000.0)
    rows = [tree(1, 5000, 5000, 0),
            tree(2, 3000, 3000, 0), tree(3, 3200, 3000, 50), tree(4, 3000, 3200, 80)]
    got = R.view_spot(rows, box, 2000.0, 1000.0)
    print(got)
    assert got[:2] == (3200.0, 3000.0)  # the crowd of three wins, ties go to the lower id


# the forest floor holds its budget whatever the tree count

def _grid_png(tmp_path, arr):
    from PIL import Image
    p = tmp_path / "g.png"
    Image.fromarray(arr).save(p)
    return p.read_bytes()


def test_read_png_gray8_matches_pillow_on_every_filter(tmp_path):
    import numpy as np
    rng = np.random.default_rng(3)
    arr = (rng.integers(0, 256, (40, 50)) // 2 + np.arange(50)).clip(0, 255).astype(np.uint8)
    # pillow picks a filter per row, so noise over a gradient exercises several of them
    w, h, rows = R.read_png_gray8(_grid_png(tmp_path, arr))
    assert (w, h) == (50, 40)
    assert np.array([list(r) for r in rows]).tolist() == arr.tolist()
    assert len(R.read_png_gray8(_grid_png(tmp_path, arr), 7)[2]) == 7


def _patch_world(tmp_path, n_trees, layer_value=255):
    import numpy as np
    size = 301
    grid = np.full((size, size), layer_value, np.uint8)
    rows = R.read_png_gray8(_grid_png(tmp_path, grid))[2]
    box = (0.0, 30000.0, 0.0, 30000.0)
    rng = random.Random(11)
    trees = [(rng.uniform(0, 30000), rng.uniform(0, 30000), 0.0, i) for i in range(n_trees)]
    return {"fl": rows}, box, trees


def _expected_stored(c, grids, box, trees, seed):
    """every copied point sits in range here, so the stored count is the points copied inside the patch."""
    budget = R.class_budget(c, grids, box, (0.0, 0.0), 100.0)
    cluster, chosen = R.floor_plan(budget, trees, box, 550.0, seed, 1.0)
    inside = 0
    for x, y, _, _ in chosen:
        for dx, dy in cluster:
            inside += box[0] <= x + dx <= box[1] and box[2] <= y + dy <= box[3]
    return budget, inside


@pytest.mark.parametrize("density", [0.0005, 0.05, 0.1, 0.15])
@pytest.mark.parametrize("n_trees", [1000, 2000])
def test_floor_count_holds_the_density_whatever_the_tree_count(tmp_path, n_trees, density):
    cfg = s2sue.load(HERE / "s2sue.json")["scatter"]
    tol, slack = cfg["budget_tolerance"], cfg["budget_slack_min"]
    grids, box, trees = _patch_world(tmp_path, n_trees)
    c = row("fern", branch="clusters_on_trees", layers=("fl",), density=density)
    budget, got = _expected_stored(c, grids, box, trees, R.class_seed("fern", 2026))
    print(n_trees, density, round(budget), got)
    assert budget == pytest.approx(density * 301 * 301)
    # edge clusters lose a share outside the patch, so the bound is the judge's own tolerance
    assert abs(got - budget) <= max(tol * budget, slack)


def test_floor_subset_repeats_with_the_seed_and_changes_with_another():
    box = (0.0, 100.0, 0.0, 100.0)
    trees = [(float(i % 10 * 10), float(i // 10 * 10), 0.0, i) for i in range(100)]
    a = R.floor_plan(7.3, trees, box, 550.0, 5, 1.0)
    b = R.floor_plan(7.3, trees, box, 550.0, 5, 1.0)
    c = R.floor_plan(7.3, trees, box, 550.0, 6, 1.0)
    assert a == b and a[1] != c[1]
    # 7.3 points over 100 trees is 0.073 each: a cluster of one on about seven trees
    assert len(a[0]) == 1 and 2 <= len(a[1]) <= 15
    assert R.floor_plan(0.0, trees, box, 550.0, 5, 1.0) == ([], [])
    assert R.floor_plan(5.0, [], box, 550.0, 5, 1.0) == ([], [])
