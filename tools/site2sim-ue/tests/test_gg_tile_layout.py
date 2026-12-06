"""the litter tile's layout, pure, no unreal. a 10-leaf tile on a 100 cm square: k = ceil(sqrt(10)) = 4, so
16 cells of 25 cm, 10 of them used, one leaf each."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_tile_make as T  # noqa: E402

R = {"tile_cm": 100.0, "leaves": 10, "tilt_max_deg": 4.0, "lift_cm": [0.0, 4.0], "twigs": [2, 4],
     "leaf_meshes": ["a", "b", "c"]}


def test_counts_and_ranges_hold():
    for seed in range(20):
        p = T.layout(seed, R)
        leaves = [q for q in p if q["kind"] == "leaf"]
        twigs = [q for q in p if q["kind"] == "twig"]
        print(seed, len(leaves), len(twigs))
        assert len(leaves) == 10 and 2 <= len(twigs) <= 4
        for q in leaves:
            assert -50.0 <= q["x"] <= 50.0 and -50.0 <= q["y"] <= 50.0
            assert 0.0 <= q["z"] <= 4.0 and 0 <= q["mesh"] < 3
            assert math.hypot(q["pitch"], q["roll"]) <= 4.0 + 1e-9
        assert all(q["mesh"] is None and q["z"] == 0.0 and q["pitch"] == 0.0 for q in twigs)


def test_one_leaf_per_grid_cell():
    p = [q for q in T.layout(7, R) if q["kind"] == "leaf"]
    cells = {(int((q["x"] + 50) // 25), int((q["y"] + 50) // 25)) for q in p}
    print(sorted(cells))
    assert len(cells) == 10


def test_a_seed_repeats_and_seeds_differ():
    assert T.layout(1, R) == T.layout(1, R)
    assert T.layout(1, R) != T.layout(2, R)


def test_the_recipe_file_loads_and_overrides():
    r = T.recipe({"leaves": 5})
    print(r["leaves"], len(r["leaf_meshes"]))
    assert r["leaves"] == 5 and len(r["leaf_meshes"]) == 9 and r["tile_cm"] == 200.0
