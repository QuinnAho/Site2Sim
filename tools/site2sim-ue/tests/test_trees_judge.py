"""the trees judge, with no unreal: a three row table made by hand, worked numbers.

rows (cm): tree 0 is variant a at (0, 0), 20 m tall, bounds 17.79 m so scale 1.124228, yaw 90, base 1000.
tree 1 is variant d at (1000, 0), 4 m tall, bounds 8.45 m so scale 0.473373, yaw 200, base 1100.
tree 2 is variant a at (5000, 5000), 17.79 m tall, scale 1, yaw 10, base 1200, outside the box x 0 to 2000.
each instance sits 10 cm under its traced ground, the sink.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import trees_judge as J  # noqa: E402

CFG = {"place_tol_cm": 1.0, "yaw_tol_deg": 0.1, "lean_tol_deg": 0.5, "lean_dir_tol_deg": 2.0,
       "lean_dir_min_deg": 1.0, "crown_rel_tol": 0.03, "height_rel_tol": 0.01, "ground_over_max_cm": 300.0,
       "repeat_tol_cm": 1.0}
BOUNDS_M = {"english_oak_a": 17.79, "english_oak_d": 8.45}
BOX = {"x_min_cm": 0.0, "x_max_cm": 2000.0, "y_min_cm": -100.0, "y_max_cm": 100.0}


def pkg(bounds=None):
    rows = {"id": np.array([0, 1, 2]),
            "variant": np.array(["english_oak_a", "english_oak_d", "english_oak_a"], dtype=object),
            "x_cm": np.array([0.0, 1000.0, 5000.0]), "y_cm": np.array([0.0, 0.0, 5000.0]),
            "height_cm": np.array([2000.0, 400.0, 1779.0]), "yaw_deg": np.array([90.0, 200.0, 10.0]),
            "scale": np.array([20 / 17.79, 4 / 8.45, 1.0]), "base_z_cm": np.array([1000.0, 1100.0, 1200.0])}
    return {"build": {"trees": {"bounds": bounds}}, "rows": rows}


def dump(ids=(0, 1, 2)):
    r = pkg()["rows"]
    inst = [{"id": i, "variant": r["variant"][i], "x": r["x_cm"][i], "y": r["y_cm"][i],
             "z": r["base_z_cm"][i],
             "yaw": r["yaw_deg"][i], "scale": r["scale"][i], "ground_z": r["base_z_cm"][i] + 10.0}
            for i in ids]
    return {"bounds_m": dict(BOUNDS_M), "instances": inst}


def again(d, dx=0.0):
    return {**d, "instances": [{**i, "x": i["x"] + dx} for i in d["instances"]]}


def run(d, p=None, second="same"):
    second = d if second == "same" else second
    ok, line = J.judge(d, p or pkg(), CFG, second)
    print(line)
    return ok, line


def test_a_true_pass():
    ok, line = run(dump())
    assert ok
    assert line == ("PASS trees: 3 instances in 2 variants, count ok, place ok, lean ok, crown ok, "
                    "height ok, ground ok, repeat ok")


def test_a_true_pass_inside_a_box_counts_only_the_rows_in_it():
    # the box holds trees 0 and 1 (x 0 and 1000, y 0), tree 2 is outside
    ok, line = run(dump((0, 1)), pkg(BOX))
    assert ok
    assert line.startswith("PASS trees: 2 instances")


def test_count_fails_with_a_tree_missing_and_with_one_placed_twice():
    ok, line = run(dump((0, 2)))
    assert not ok and "count FAIL, english_oak_d: 0 instances, the table has 1 rows" in line
    d = dump()
    d["instances"].append(dict(d["instances"][0]))
    ok, line = run(d)
    fails = J.count_fails(J._arrays(d["instances"]), pkg()["rows"], None)
    print(fails)
    assert not ok and "1 ids are placed more than once" in fails


def test_count_fails_with_a_box_a_tree_outside_it_is_placed():
    ok, line = run(dump(), pkg(BOX))
    assert not ok and "count FAIL, english_oak_a: 2 instances, the table has 1 rows inside the bounds" in line


def test_place_fails_with_a_tree_2_cm_off_and_a_yaw_off():
    d = dump()
    d["instances"][1]["x"] += 2.0
    ok, line = run(d)
    assert not ok and "place FAIL, 1 of 3 are off their row by more than 1 cm, worst 2.0 cm" in line
    d = dump()
    d["instances"][0]["yaw"] = 90.5
    ok, line = run(d)
    assert not ok and "turned more than 0.1 degrees off their row, worst 0.50" in line


def test_a_yaw_across_the_wrap_is_close_not_far():
    # 359.95 against 0.05 is 0.1 degrees apart. the table says 10, so move both to the wrap
    p = pkg()
    p["rows"]["yaw_deg"][2] = 0.05
    d = dump()
    d["instances"][2]["yaw"] = 359.98
    ok, line = run(d, p)
    assert ok


def test_height_fails_when_a_scale_is_off_by_2_percent_and_passes_at_0_5():
    d = dump()
    d["instances"][0]["scale"] *= 1.02
    ok, line = run(d)
    assert not ok and "height FAIL, 1 of 3 are not the row's height to 1%, worst 2.0%" in line
    d = dump()
    d["instances"][0]["scale"] *= 1.005
    ok, line = run(d)
    assert ok


def test_height_uses_the_bounds_the_engine_read_not_the_table():
    # the engine's variant a is 18.5 m, not 17.79: every a is 4% too tall
    d = dump()
    d["bounds_m"]["english_oak_a"] = 18.5
    ok, line = run(d)
    assert not ok and "height FAIL, 2 of 3" in line


def test_ground_fails_with_a_floating_tree_and_a_buried_one():
    d = dump()
    d["instances"][0]["ground_z"] = 990.0  # the base is 10 cm above the ground
    ok, line = run(d)
    assert not ok and "ground FAIL, 1 of 3 have their base above the traced ground, worst 0.10 m" in line
    d = dump()
    d["instances"][0]["ground_z"] = 1000.0 + 350.0
    ok, line = run(d)
    assert not ok and "ground FAIL, 1 of 3 are sunk more than 3 m under the traced" in line
    assert "worst 3.50 m" in line


def test_repeat_fails_with_a_second_build_that_moved_or_dropped_a_tree():
    d = dump()
    ok, line = run(d, second=again(d, 5.0))
    assert not ok and "repeat FAIL, places differ by up to 5.0 cm" in line
    ok, line = run(d, second=dump((0, 1)))
    assert not ok and "repeat FAIL, 3 instances, then 2" in line


def test_repeat_fails_when_a_tree_changes_variant():
    d = dump()
    e = dump()
    e["instances"][0]["variant"] = "english_oak_d"
    ok, line = run(d, second=e)
    assert not ok and "repeat FAIL, the two builds give a tree a different variant" in line


def test_without_a_second_dump_the_repeat_is_not_run_and_not_a_pass():
    ok, line = J.judge(dump(), pkg(), CFG)
    print(line)
    assert not ok
    assert "ground ok, repeat not run" in line


def test_an_instance_with_no_row_fails_the_place():
    d = dump()
    d["instances"][2]["id"] = 99
    ok, line = run(d)
    assert not ok and "place FAIL, 1 instances have no row, first id 99" in line


REAL = Path(__file__).resolve().parents[3] / "sites" / "hocking_hills"
PLUGIN = REAL.parents[1] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"


def _has_placement(folder: Path) -> bool:
    f = folder / "unreal" / "build.json"
    return f.exists() and "assets" in __import__("json").loads(f.read_text(encoding="utf-8")).get("trees", {})


@pytest.mark.skipif(not _has_placement(REAL), reason="the example package is not built with tree placement")
def test_the_real_package_loads_and_the_step_rules_own_dump_of_it_passes():
    """the step's rule (tree_rules.place_of) places every row and the engine's turn of its rotator is the
    dump's quat, so the rule and the judge agree on the real table, the moved trees with them."""
    import csv
    sys.path.insert(0, str(PLUGIN))
    from site2sim_build import tree_rules as R
    p = J.load_package(REAL)
    r = p["rows"]
    with open(REAL / p["build"]["trees"]["file"], newline="", encoding="utf-8") as f:
        body = list(csv.DictReader(f))
    keep = np.nonzero(J.inside(r, p["build"]["trees"]["bounds"]))[0]
    inst = []
    for i in keep:
        x, y, z, pitch, yaw, roll = R.place_of(body[i])
        q = R.quat_of_rotator(pitch, yaw, roll)
        inst.append(R.dump_row(int(r["id"][i]), r["variant"][i], x, y, z, R.rotator_of(q)[1], r["scale"][i],
                               z + 10.0, q))
    bounds = {a["variant"]: a["bounds_height_m"] for a in p["build"]["trees"]["assets"]}
    d = {"bounds_m": bounds, "instances": inst}
    ok, line = J.judge(d, p, CFG, d)
    print(line, "moved", int(J.moved(r).sum()))
    assert ok and len(inst) > 300
    assert "lean ok, crown ok" in line
