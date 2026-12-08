"""the trees judge on moved trees, with no unreal: the place against the trunk, the lean rule and the crown
rule, each with a true pass and a true fail. a four row table made by hand, worked numbers.

rows (cm), heights and scales as test_trees_judge's, every tree variant english_oak_a at bounds 10 m:
tree 0 stands at (0, 0), base 1000, yaw 90, did not move.
tree 1 was moved whole (filled): row place and trunk both (500, 0), base 1100, trunk base 1120, yaw 200,
       lean 0.
tree 2 was moved and leans 10 degrees east: trunk (1500, 0) base 1050, crown top h tan 10 = 176.33 cm east
       at (1676.33, 0), height 1000, yaw 30, bearing 90. its up axis is (sin 10, 0, cos 10) = (0.173648, 0,
       0.984808), its top 173.65 cm east of the trunk, 2.68 cm (0.27% of h) short of the crown top.
tree 3 was moved and leans 10 degrees south (level +Y, bearing 180): trunk (3000, 0), top at (3000, 176.33).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import trees_judge as J  # noqa: E402

CFG = {"place_tol_cm": 1.0, "yaw_tol_deg": 0.1, "lean_tol_deg": 0.5, "lean_dir_tol_deg": 2.0,
       "lean_dir_min_deg": 1.0, "crown_rel_tol": 0.03, "height_rel_tol": 0.01, "ground_over_max_cm": 300.0,
       "repeat_tol_cm": 1.0}
TAN10 = 176.326980708465  # cm, 1000 tan 10


def quat(yaw, lean=0.0, dx=1.0, dy=0.0):
    """tilt about Z x d by lean after a spin about Z by yaw, as (x, y, z, w): the lane note's recipe."""
    hy, hl = math.radians(yaw) / 2, math.radians(lean) / 2
    spin = np.array([0.0, 0.0, math.sin(hy), math.cos(hy)])
    tilt = np.array([-dy * math.sin(hl), dx * math.sin(hl), 0.0, math.cos(hl)])
    (ax, ay, az, aw), (bx, by, bz, bw) = tilt, spin
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def pkg(top_extra_cm=0.0):
    rows = {"id": np.array([0, 1, 2, 3]),
            "variant": np.array(["english_oak_a"] * 4, dtype=object),
            "x_cm": np.array([0.0, 500.0, 1500.0 + TAN10 + top_extra_cm, 3000.0]),
            "y_cm": np.array([0.0, 0.0, 0.0, TAN10]),
            "height_cm": np.array([1000.0] * 4), "yaw_deg": np.array([90.0, 200.0, 30.0, 30.0]),
            "scale": np.array([1.0] * 4), "base_z_cm": np.array([1000.0, 1100.0, 1000.0, 1000.0]),
            "trunk_x_cm": np.array([0.0, 500.0, 1500.0, 3000.0]), "trunk_y_cm": np.array([0.0] * 4),
            "trunk_base_z_cm": np.array([1000.0, 1120.0, 1050.0, 1050.0]),
            "lean_deg": np.array([0.0, 0.0, 10.0, 10.0]),
            "lean_toward_deg": np.array([0.0, 0.0, 90.0, 180.0]),
            "rule": np.array(["", "n1_moved", "n1_moved", "n1_moved"], dtype=object)}
    return {"build": {"trees": {"bounds": None}}, "rows": rows}


def dump(quats=True):
    r = pkg()["rows"]
    q = [quat(90.0), quat(200.0), quat(30.0, 10.0, 1.0, 0.0), quat(30.0, 10.0, 0.0, 1.0)]
    inst = []
    for i in range(4):
        d = {"id": i, "variant": "english_oak_a", "x": r["trunk_x_cm"][i], "y": r["trunk_y_cm"][i],
             "z": r["trunk_base_z_cm"][i], "yaw": 999.0 if i >= 2 else r["yaw_deg"][i], "scale": 1.0,
             "ground_z": r["trunk_base_z_cm"][i] + 10.0}
        if quats:
            d["quat"] = [round(c, 7) for c in q[i]]
        inst.append(d)
    return {"bounds_m": {"english_oak_a": 10.0}, "instances": inst}


def run(d, p=None):
    ok, line = J.judge(d, p or pkg(), CFG, d)
    print(line)
    return ok, line


def test_a_true_pass_with_two_leaning_trees_one_moved_whole_and_one_not_moved():
    # the dump's yaw of a leaning tree is junk (999) on purpose: its yaw is read about its own trunk
    ok, line = run(dump())
    assert ok
    assert "place ok, lean ok, crown ok" in line


def test_the_trunk_offsets_marks_judge_as_a_moved_tree_and_fail_on_the_crown_top():
    # lane tp: trees 2 and 3 marked by the trunk offset instead. same dump, same pass. then tree 2 stood on
    # its crown top fails the place rule as a moved one does, 176.3 cm off
    p = pkg()
    p["rows"]["rule"] = np.array(["", "n1_moved", "trunk_offset", "trunk_off_road"], dtype=object)
    print(J.moved(p["rows"]))
    assert J.moved(p["rows"]).tolist() == [False, True, True, True]
    ok, line = run(dump(), p)
    assert ok and "place ok, lean ok, crown ok" in line
    d = dump()
    d["instances"][2].update(x=1500.0 + TAN10, z=1000.0)
    ok, line = run(d, p)
    assert not ok and "worst 176.3 cm" in line


def test_the_spin_of_a_leaning_tree_is_its_yaw_and_its_up_is_the_lean():
    up, lean, spin = J.axes(np.array(dump()["instances"][2]["quat"])[None, :])
    print(up, lean, spin)
    assert np.allclose(up[0], [0.173648, 0.0, 0.984808], atol=1e-6)
    assert abs(lean[0] - 10.0) < 1e-4 and abs(spin[0] - 30.0) < 1e-4


def test_place_fails_when_a_moved_tree_stands_on_its_crown_top_not_its_trunk():
    d = dump()
    d["instances"][2].update(x=1500.0 + TAN10, z=1000.0)
    ok, line = run(d)
    assert not ok and "place FAIL, 1 of 4 are off their row by more than 1 cm, worst 176.3 cm" in line


def test_place_fails_when_a_leaning_tree_is_spun_half_a_degree_off_its_yaw():
    d = dump()
    d["instances"][2]["quat"] = [round(c, 7) for c in quat(30.5, 10.0, 1.0, 0.0)]
    ok, line = run(d)
    assert not ok and "place FAIL, 1 of 4 are turned more than 0.1 degrees off their row, worst 0.50" in line
    assert "lean ok" in line


def test_lean_passes_0_4_degrees_off_and_fails_0_6_off_and_an_unmoved_tree_tilted_1_degree():
    d = dump()
    d["instances"][2]["quat"] = quat(30.0, 10.4, 1.0, 0.0)
    ok, line = run(d)
    assert ok and "lean ok" in line
    d["instances"][2]["quat"] = quat(30.0, 10.6, 1.0, 0.0)
    ok, line = run(d)
    assert not ok and "lean FAIL, 1 of 4 lean more than 0.5 degrees off their row, worst 0.60" in line
    d = dump()
    d["instances"][0]["quat"] = quat(90.0, 1.0, 0.0, 1.0)
    ok, line = run(d)
    assert not ok and "lean FAIL, 1 of 4 lean more than 0.5 degrees off their row, worst 1.00" in line


def test_lean_passes_1_5_degrees_off_its_bearing_and_fails_3_off_and_the_wrong_side():
    def toward(b):
        # a compass bearing as a level direction, X east and Y south
        return math.sin(math.radians(b)), -math.cos(math.radians(b))
    d = dump()
    d["instances"][2]["quat"] = quat(30.0, 10.0, *toward(91.5))
    ok, line = run(d)
    assert "lean ok" in line
    d["instances"][2]["quat"] = quat(30.0, 10.0, *toward(93.0))
    ok, line = run(d)
    assert not ok and "lean FAIL, 1 of 2 lean more than 2 degrees off their bearing, worst 3.0" in line
    # south swapped for north: the level's +Y is south, so a tree tilted to -Y is 180 degrees off
    d = dump()
    d["instances"][3]["quat"] = quat(30.0, 10.0, 0.0, -1.0)
    ok, line = run(d)
    assert not ok and "off their bearing, worst 180.0" in line


def test_lean_fails_when_the_dump_has_no_rotation_and_a_tree_leans():
    ok, line = run(dump(quats=False))
    assert not ok and "lean FAIL, 2 leaning trees have no rotation in the dump" in line
    # read upright, their tops are h tan 10, 17.6% of h, off the crown tops
    assert "crown FAIL, 2 of 3 moved trees have their top more than 3% of their height off the measured " \
           "top, worst 17.6%" in line


def test_crown_passes_2_5_percent_off_and_fails_3_5_percent_off():
    # the tilt already leaves the top 2.68 cm (0.27%) short: 22.3 cm more is 2.5%, 32.3 cm more is 3.5%
    ok, line = run(dump(), pkg(top_extra_cm=22.32))
    assert ok and "crown ok" in line
    ok, line = run(dump(), pkg(top_extra_cm=32.32))
    assert not ok and "crown FAIL, 1 of 3 moved trees have their top more than 3% of their height off the " \
                      "measured top, worst 3.5%" in line


def test_a_table_without_the_trunk_columns_has_no_moved_trees_and_judges_as_before():
    p = pkg()
    for k in (*J.TRUNK, *J.LEAN, "rule"):
        del p["rows"][k]
    r = p["rows"]
    d = dump(quats=False)
    for i, inst in enumerate(d["instances"]):
        inst.update(x=r["x_cm"][i], y=r["y_cm"][i], z=r["base_z_cm"][i], yaw=r["yaw_deg"][i],
                    ground_z=r["base_z_cm"][i] + 10.0)
    ok, line = run(d, p)
    assert ok and "place ok, lean ok, crown ok" in line
