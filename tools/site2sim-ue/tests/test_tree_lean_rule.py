"""the lean rule (tree_rules.place_of), with no unreal: a moved tree stands at its trunk, spun by its yaw,
tilted toward its crown top. every other tree is today's transform exactly. numbers worked by hand.

level frame: X east, Y south, Z up. a 20 degree lean puts the up axis at (sin 20, 0, cos 20) = (0.342020,
0, 0.939693) toward +X. sin 10 = 0.173648, cos 10 = 0.984808, tan 10 = 0.176327.
"""
import csv
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PLUGIN = HERE.parents[1] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import tree_rules as R  # noqa: E402

REAL = HERE.parents[1] / "sites" / "hocking_hills" / "unreal" / "trees.csv"
S20, C20 = math.sin(math.radians(20)), math.cos(math.radians(20))


def close(a, b, tol=1e-9):
    return all(abs(x - y) <= tol for x, y in zip(a, b, strict=True))


def same_turn(q1, q2, tol=1e-12):
    """one rotation, q or -q."""
    return abs(abs(sum(a * b for a, b in zip(q1, q2, strict=True))) - 1.0) <= tol


def moved_row(dx, dy, lean=10.0, yaw=30.0, h=1000.0, trunk=(1500.0, 0.0, 1050.0)):
    off = h * math.tan(math.radians(lean))
    return {"id": "3", "variant": "english_oak_a", "x_cm": str(trunk[0] + dx * off),
            "y_cm": str(trunk[1] + dy * off), "base_z_cm": "1000.0", "yaw_deg": str(yaw), "scale": "1.0",
            "height_cm": str(h), "trunk_x_cm": str(trunk[0]), "trunk_y_cm": str(trunk[1]),
            "trunk_base_z_cm": str(trunk[2]), "lean_deg": str(lean), "rule": R.MOVED}


def test_the_lean_quat_tilts_toward_east_and_south_and_keeps_the_yaw_as_a_spin():
    east, south = R.lean_quat(90.0, 20.0, 1.0, 0.0), R.lean_quat(90.0, 20.0, 0.0, 1.0)
    up_e, up_s = R.rotate(east, (0, 0, 1)), R.rotate(south, (0, 0, 1))
    print("up east", up_e, "up south", up_s)
    assert close(up_e, (S20, 0.0, C20)) and close(up_s, (0.0, S20, C20))
    # yaw 0 and yaw 90 share the up axis, and their forwards are 90 degrees apart round it
    e0 = R.lean_quat(0.0, 20.0, 1.0, 0.0)
    assert close(R.rotate(e0, (0, 0, 1)), up_e)
    f90, f0 = R.rotate(east, (1, 0, 0)), R.rotate(e0, (1, 0, 0))
    print("forward yaw 90", f90, "yaw 0", f0)
    assert abs(sum(a * b for a, b in zip(f90, f0, strict=True))) < 1e-12
    # the probe's numbers: yaw 90 east is the rotator (pitch 0, yaw 90, roll -20)
    assert close(R.rotator_of(east), (0.0, 90.0, -20.0))
    assert close(R.rotator_of(south), (-20.0, 90.0, 0.0))


def test_a_rotator_from_the_quat_turns_back_into_the_same_rotation():
    n = 0
    for yaw in (-170.0, -45.0, 0.0, 30.0, 90.0, 179.0, 250.0):
        for lean in (0.5, 5.0, 13.4, 40.0):
            for b in range(0, 360, 45):
                dx, dy = math.sin(math.radians(b)), -math.cos(math.radians(b))
                q = R.lean_quat(yaw, lean, dx, dy)
                assert same_turn(R.quat_of_rotator(*R.rotator_of(q)), q), (yaw, lean, b)
                n += 1
    print(n, "rotations round trip")
    assert n == 7 * 4 * 8


def test_a_moved_tree_stands_on_its_trunk_and_its_top_leans_over_the_crown():
    r = moved_row(1.0, 0.0)
    x, y, z, pitch, yaw, roll = R.place_of(r)
    q = R.quat_of_rotator(pitch, yaw, roll)
    up = R.rotate(q, (0, 0, 1))
    top = (x + 1000.0 * up[0], y + 1000.0 * up[1])
    print("place", (x, y, z), "rotator", (pitch, yaw, roll), "up", up, "top", top)
    assert (x, y, z) == (1500.0, 0.0, 1050.0)
    assert close(up, (0.173648, 0.0, 0.984808), 1e-6)
    # the top is h sin 10 = 173.65 cm east of the trunk, the crown top h tan 10 = 176.33: 2.68 cm short
    assert abs(top[0] - 1673.648) < 0.01 and abs(float(r["x_cm"]) - top[0] - 2.68) < 0.01


def test_a_trunk_offset_row_stands_on_its_trunk_and_leans_as_a_moved_one():
    # the trunk offset's two marks build exactly as the cliff rule's: same place, same rotator
    want = R.place_of(moved_row(0.6, -0.8))
    for rule in ("trunk_offset", "trunk_off_road"):
        got = R.place_of({**moved_row(0.6, -0.8), "rule": rule})
        print(rule, got)
        assert got == want and got[:3] == (1500.0, 0.0, 1050.0) and got[3:] != (0.0, 30.0, 0.0)
    # an unknown mark builds at its crown spot, upright
    assert R.place_of({**moved_row(0.6, -0.8), "rule": "n9_other"})[3:] == (0.0, 30.0, 0.0)


def test_a_moved_tree_that_does_not_lean_stands_upright_at_its_trunk():
    r = moved_row(0.0, 0.0, lean=0.0)
    print(R.place_of(r))
    assert R.place_of(r) == (1500.0, 0.0, 1050.0, 0.0, 30.0, 0.0)


def test_a_tree_that_did_not_move_and_a_table_without_trunk_columns_build_as_today():
    r = moved_row(1.0, 0.0)
    today = (1500.0 + 176.326980708465, 0.0, 1000.0, 0.0, 30.0, 0.0)
    unmoved = {**r, "rule": ""}
    old = {k: v for k, v in r.items() if k not in (*R.LEAN_COLUMNS, "rule")}
    blank = {**r, "trunk_x_cm": ""}
    for row in (unmoved, old, blank):
        got = R.place_of(row)
        print(got)
        assert got == (float(row["x_cm"]), 0.0, 1000.0, 0.0, 30.0, 0.0)
        assert close(got, today, 1e-6)


def test_a_moved_tree_falls_in_the_tile_of_its_trunk_and_in_the_box_by_its_row():
    r = moved_row(1.0, 0.0, trunk=(990.0, -10.0, 1050.0))  # crown top at x 1166, over the tile edge at 1000
    box = {"x_min_cm": 1100.0, "x_max_cm": 1200.0, "y_min_cm": -100.0, "y_max_cm": 100.0}
    g = R.tiles([r], box, (-1000.0, -1000.0), 1000.0, {"english_oak_a": {}})
    print(g)
    (tile, v), [t] = next(iter(g.items()))
    assert tile == (1, 0) and t[:4] == (3, 990.0, -10.0, 1050.0) and t[7] == 1.0
    assert R.tiles([r], {**box, "x_min_cm": 900.0, "x_max_cm": 1000.0}, (-1000.0, -1000.0), 1000.0,
                   {"english_oak_a": {}}) == {}


def test_a_dump_row_carries_the_rotation_when_given():
    d = R.dump_row(3, "english_oak_a", 1.0, 2.0, 3.0, 4.0, 1.0, None, (0.1, 0.2, 0.30000004, 0.9))
    print(d)
    assert d["quat"] == [0.1, 0.2, 0.3, 0.9]
    assert "quat" not in R.dump_row(3, "english_oak_a", 1.0, 2.0, 3.0, 4.0, 1.0, None)


@pytest.mark.skipif(not REAL.exists(), reason="the example package is not here")
def test_on_the_real_table_every_unmoved_tree_is_today_and_every_moved_one_leans_onto_its_top():
    with open(REAL, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    moved = [r for r in rows if r["rule"] in R.LEANING]
    still = [r for r in rows if r["rule"] not in R.LEANING]
    for r in still:
        today = (float(r["x_cm"]), float(r["y_cm"]), float(r["base_z_cm"]), 0.0, float(r["yaw_deg"]), 0.0)
        assert R.place_of(r) == today, r["id"]
    leaning, worst_top, worst_lean = 0, 0.0, 0.0
    for r in moved:
        x, y, z, p, yaw, roll = R.place_of(r)
        assert (x, y, z) == (float(r["trunk_x_cm"]), float(r["trunk_y_cm"]), float(r["trunk_base_z_cm"]))
        up = R.rotate(R.quat_of_rotator(p, yaw, roll), (0, 0, 1))
        h = float(r["height_cm"])
        worst_lean = max(worst_lean, abs(math.degrees(math.acos(up[2])) - float(r["lean_deg"])))
        off = math.hypot(x + h * up[0] - float(r["x_cm"]), y + h * up[1] - float(r["y_cm"])) / h
        worst_top = max(worst_top, off)
        leaning += float(r["lean_deg"]) > 0
    print(f"{len(still)} unmoved as today, {len(moved)} moved, {leaning} lean, worst lean off "
          f"{worst_lean:.2e} deg, worst top off {worst_top:.3%} of height")
    # with the trunk offset on (lane tp) nearly every row leans, so the table's size is held, not the split
    assert len(rows) > 1000 and leaning > 100
    assert worst_lean < 1e-6 and worst_top < 0.03
