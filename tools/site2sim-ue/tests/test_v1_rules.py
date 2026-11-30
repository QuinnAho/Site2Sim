"""lane v1's pure rules, with no unreal. expected values worked by hand.

fvs at 20 m: 20 x 3.28084 - 4.5 = 61.1168 ft, ln = 4.11278, 4.11278 - 4.5084 = -0.39562,
-6.0116 / -0.39562 = 15.1954, minus 1 = 14.1954 in = 36.06 cm.
"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v1"))
import v1rules as R  # noqa: E402

FVS = {"b1": 4.5084, "b2": -6.0116, "ft_per_m": 3.28084, "cm_per_in": 2.54, "base_ft": 4.5, "knee_m": 20.0}


def test_fvs_at_20_m_is_36_cm():
    d = R.fvs_dbh_cm(20.0, FVS)
    print("dbh at 20 m", d)
    assert d == pytest.approx(36.06, abs=0.05)


def test_fvs_under_breast_height_is_none():
    assert R.fvs_dbh_cm(1.0, FVS) is None


def test_fvs_goes_on_straight_above_the_knee():
    d20, d22, d25 = (R.fvs_dbh_cm(h, FVS) for h in (20.0, 22.0, 25.0))
    print("dbh 20, 22, 25 m", d20, d22, d25)
    assert (d25 - d20) / 5 == pytest.approx((d22 - d20) / 2, rel=1e-9)
    assert d25 > d22 > d20


def test_fvs_rises_with_height():
    ds = [R.fvs_dbh_cm(h, FVS) for h in (8, 12, 16, 20, 24, 30)]
    print(ds)
    assert ds == sorted(ds)


def test_spread_has_both_ends():
    s = R.spread(8.0, 30.0, 12)
    assert s[0] == 8.0 and s[-1] == 30.0 and len(s) == 12
    assert s[1] == pytest.approx(10.0)


def test_line_and_invert():
    line = R.line_through(8.0, 10.0, 22.0, 24.0)
    assert line == pytest.approx((2.0, 1.0))
    assert R.invert(line, 30.0) == pytest.approx(28.0)
    with pytest.raises(ValueError):
        R.line_through(1.0, 1.0, 1.0, 2.0)


def test_plan_inverts_both_lines_and_clamps():
    # height = 4 + 0.5 x length, so 20 m needs length 32. width = 100 x 1000 x radius, so 36.06 cm is 0.00036
    g = {"count": 2, "height_m": [8.0, 20.0], "seed_base": 7023, "seed_step": 10}
    limits = {"length_m": [0.2, 40.0], "radius_m": [0.0005, 0.02]}
    rows = R.plan(g, FVS, (4.0, 0.5), (0.0, 100000.0), limits)
    print(rows)
    assert [r["seed"] for r in rows] == [7023, 7033]
    assert rows[1]["plant_target_length_m"] == pytest.approx(32.0)
    assert rows[0]["plant_target_length_m"] == pytest.approx(8.0)
    # 36 cm over 100000 is 0.00036, under the 0.0005 floor
    assert rows[1]["incremental_radius_m"] == 0.0005


def ring(r, z, n=16, cx=50.0, cy=-30.0):
    a = [2 * math.pi * i / n for i in range(n)]
    return [(cx + r * math.cos(t), cy + r * math.sin(t), z) for t in a]


def test_trunk_width_reads_the_ring_and_skips_a_branch():
    pts = ring(25.0, 0.0) + ring(20.0, 130.0) + [(250.0, -30.0, 132.0)] + ring(5.0, 900.0)
    w = R.trunk_width_cm(pts, 130.0, 10.0)
    print("width", w)
    assert w == pytest.approx(40.0, abs=1e-6)


def test_trunk_width_empty_slab_is_none():
    assert R.trunk_width_cm(ring(20.0, 0.0), 130.0, 10.0) is None
    assert R.trunk_width_cm([], 130.0, 10.0) is None


def rect(h, w, rows, cols, top=2, left=3):
    return [[1 if top <= i < top + h and left <= j < left + w else 0 for j in range(cols)]
            for i in range(rows)]


def tri(h, rows, cols):
    # a cone: one cell wide at the top, h cells wide at the bottom
    return [[1 if i < h and abs(j - cols // 2) <= i // 2 else 0 for j in range(cols)] for i in range(rows)]


def test_same_shape_at_two_sizes_overlaps_fully():
    a = R.normalise(rect(10, 4, 20, 20), 20)
    b = R.normalise(rect(20, 8, 40, 40, top=5, left=10), 20)
    assert R.overlap(a, b) == pytest.approx(1.0)


def test_a_rectangle_and_a_cone_differ():
    a = R.normalise(rect(20, 10, 30, 30), 20)
    b = R.normalise(tri(20, 30, 30), 20)
    o = R.overlap(a, b)
    print("rect against cone", o)
    assert o < 0.9


def test_distinct_groups_by_overlap():
    a = R.normalise(rect(20, 10, 30, 30), 20)
    a2 = R.normalise(rect(10, 5, 30, 30), 20)
    b = R.normalise(tri(20, 30, 30), 20)
    n, groups = R.distinct([a, a2, b, a], 0.9)
    print(n, groups)
    assert n == 2 and groups == [0, 0, 1, 0]


def test_empty_mask():
    assert R.mask_box([[0, 0], [0, 0]]) is None
    assert R.overlap(R.normalise([[0, 0], [0, 0]], 4), R.normalise([[0]], 4)) == 1.0


# part 2, the diagnosis


def test_flatten_gives_dotted_paths():
    d = {"a": {"b": 1, "c": [2, {"d": 3}]}, "e": None}
    f = R.flatten(d)
    print(f)
    assert f == {"a.b": 1, "a.c[0]": 2, "a.c[1].d": 3, "e": None}


def test_field_diff_lists_only_what_differs():
    a = {"g": {"force": 1.0, "cycles": 50}}
    b = {"g": {"force": 9.8, "cycles": 50, "extra": True}}
    d = R.field_diff(a, b)
    print(d)
    assert d == {"g.extra": [None, True], "g.force": [1.0, 9.8]}
    assert R.field_diff(a, a) == {}


def test_grow_on_length_undoes_the_scale_node():
    # pack tree 19.0 m after a 0.95 scale is 20 m authored, times 1.1 is 22 m
    got = R.grow_on_length_m(1900.0, 0.95, 1.1)
    print("length", got)
    assert got == pytest.approx(22.0, abs=1e-3)


def test_diag_poses_stand_twice_the_height_off():
    f = {"distance_per_height": 2.0, "z_share": 0.5, "fov": 60.0, "width": 1600, "height": 900}
    side, turned = R.diag_poses(2500.0, 10.0, 1500.0, f)
    print(side, turned)
    # 15 m tree: 30 m back, 7.5 m up
    assert side["location"] == {"x": 2500.0, "y": 10.0 - 3000.0, "z": 750.0}
    assert side["rotation"]["yaw"] == 90.0
    assert turned["location"] == {"x": 2500.0 - 3000.0, "y": 10.0, "z": 750.0}
    assert turned["rotation"]["yaw"] == 0.0
    assert side["width"] == 1600 and turned["fov"] == 60.0


DIAG = {"pack_tree": "Tree_A", "grown_cases": {"O1": "oak_01", "O8": "oak_08"}, "folder": "/Game/g/diag",
        "cases": {"G0": {}, "GR1": {}}}


def test_diag_mesh_names_each_kind_of_case():
    assert R.diag_mesh("P", DIAG, "/Game/pack", "/Game/g/oak") == "/Game/pack/Tree_A"
    assert R.diag_mesh("O8", DIAG, "/Game/pack", "/Game/g/oak") == "/Game/g/oak/oak_08"
    assert R.diag_mesh("GR1", DIAG, "/Game/pack", "/Game/g/oak") == "/Game/g/diag/GR1"
    p3 = {**DIAG, "folder": "/Game/g/p3", "cases": {"R1": {}}, "borrowed": {"G0": "/Game/g/diag/G0"}}
    assert R.diag_mesh("G0", p3, "/Game/pack", "/Game/g/oak") == "/Game/g/diag/G0"
    assert R.diag_mesh("R1", p3, "/Game/pack", "/Game/g/oak") == "/Game/g/p3/R1"
    with pytest.raises(KeyError):
        R.diag_mesh("G1", DIAG, "/Game/pack", "/Game/g/oak")


def test_values_off_reads_floats_enums_and_bools():
    want = {"a": 0.0, "b": 0.002, "c": "Length", "d": False, "e": 3}
    # 0.002 read back as a float32 is 0.0020000000949949026, an enum by its name in any case
    got = {"a": 0.0, "b": 0.0020000000949949026, "c": "length", "d": False, "e": 3}
    print(R.values_off(want, got, 1e-4))
    assert R.values_off(want, got, 1e-4) == {}
    bad = {"a": 1.0, "b": 0.002, "c": "Radius", "d": 0, "e": None}
    off = R.values_off(want, bad, 1e-4)
    print(off)
    # False against 0 counts as off: a bool must read back as a bool
    assert off == {"a": [0.0, 1.0], "c": ["Length", "Radius"], "d": [False, 0], "e": [3, None]}


def test_result_row_formats_and_fills_gaps():
    run = {"mesh": {"height_cm": 1778.5, "bones": 1154, "trunk_width_cm": 24.755}, "export_sec": 61.94,
           "dump": {"path": "s/G0.json"}}
    frames = [{"tries": [{"frame": {"path": "f/G0_side.png"}}]},
              {"tries": [{"frame": {}}, {"frame": {"path": "f/G0_turned.png"}}]}]
    row = R.result_row("G0", run, frames, "D:/w")
    print(row)
    assert row == ["G0", "17.79", "1,154", "24.8", "61.9", "s/G0.json", "f/G0_side.png, f/G0_turned.png"]
    assert R.result_row("O1", {"mesh": {}}, None, "D:/w") == ["O1", "none", "none", "none", "none", "none",
                                                              "not taken"]


def test_rel_path_drops_the_root_in_either_slash():
    assert R.rel_path(r"D:\w\.runs\v1\P.json", "D:\\w") == ".runs/v1/P.json"
    assert R.rel_path("d:/w/.runs/P.json", "D:/w/") == ".runs/P.json"
    assert R.rel_path("E:/x/P.json", "D:/w") == "E:/x/P.json"


def test_percentile_is_linear_between_ranks():
    # 4 values, q 0.5: rank 1.5, halfway between 20 and 30
    assert R.percentile([40, 10, 30, 20], 0.5) == pytest.approx(25.0)
    assert R.percentile([40, 10, 30, 20], 1.0) == 40
    assert R.percentile([7], 0.97) == 7
    with pytest.raises(ValueError):
        R.percentile([], 0.5)


def _tree(rows):
    return [{"id": i, "parent": par, "p": p} for i, (par, p) in enumerate(rows)]


def test_crown_width_ratio_by_hand():
    # root at (1, 1, 0). horizontal distances from it 0, 1, 2, 3, 4, height 10 m
    pts = _tree([(-1, [1, 1, 0]), (0, [2, 1, 2]), (1, [1, 3, 5]), (2, [4, 1, 8]), (3, [1, -3, 10])])
    # q 0.5: median distance 2, width 4 over 10
    assert R.crown_width_ratio(pts, 0.5) == pytest.approx(0.4)
    # q 0.97: rank 3.88, distance 3.88, width 7.76 over 10
    got = R.crown_width_ratio(pts, 0.97)
    print("width ratio", got)
    assert got == pytest.approx(0.776)
    assert R.crown_width_ratio(_tree([(-1, [0, 0, 0]), (0, [5, 0, 0])]), 0.97) is None


DUMPS = Path(__file__).resolve().parents[3] / ".runs" / "v1" / "diag" / "skeletons"


@pytest.mark.parametrize("case,want", [("P", 0.17), ("G0", 0.22)])
def test_crown_width_ratio_on_part_2_dumps(case, want):
    # the orchestrator's figures, measured on part 2's dumps. they live in .runs, so skip without them
    import json

    path = DUMPS / f"{case}.json"
    if not path.exists():
        pytest.skip(f"no dump {path.name}")
    got = R.crown_width_ratio(json.loads(path.read_text(encoding="utf-8"))["points"], 0.97)
    print(case, got)
    assert got == pytest.approx(want, abs=0.01)


def test_judge_line_takes_the_one_verdict():
    out = "warming\nFAIL /Game/g/p3/R1: T1 t1_down_o1=0.8 outside 0..0.205\n"
    assert R.judge_line(out) == "FAIL /Game/g/p3/R1: T1 t1_down_o1=0.8 outside 0..0.205"
    assert R.judge_line("PASS a: 9 measures inside their bands") == "PASS a: 9 measures inside their bands"
    assert R.judge_line("") is None
    assert R.judge_line("PASS a: 1\nPASS b: 1") is None


def test_bounds_width_ratio_by_hand():
    # G0's bounds: 456.4 and 416.1 cm wide, mean 436.25, over 1489.1 cm is 0.2930
    got = R.bounds_width_ratio({"height_cm": 1489.1, "width_x_cm": 456.4, "width_y_cm": 416.1})
    print("bounds W/H", got)
    assert got == pytest.approx(436.25 / 1489.1)
    assert R.bounds_width_ratio({"height_cm": 1489.1, "width_x_cm": 456.4}) is None
    assert R.bounds_width_ratio({}) is None


def test_p3_row_puts_the_width_and_judge_in():
    run = {"mesh": {"height_cm": 1000.0, "bones": 1600, "trunk_width_cm": 28.67, "width_x_cm": 300.0,
                    "width_y_cm": 400.0}, "export_sec": 65.2}
    frames = [{"tries": [{"frame": {"path": "D:/w/f/R1_side.png"}}]}]
    row = R.p3_row("R1", run, frames, {"line": "PASS R1: 9", "width_ratio": 0.2161}, "D:/w")
    print(row)
    # bounds: mean width 350 over 1000 is 0.35
    assert row == ["R1", "10.00", "28.7", "1,600", "0.22", "0.35", "`PASS R1: 9`", "65.2", "f/R1_side.png"]
    assert R.p3_row("P", None, None, None, "D:/w") == ["P", "none", "none", "none", "none", "none", "none",
                                                       "none", "not taken"]


def test_set_columns_reads_a_set2_case():
    sets = {"GrowerParams.RandomSeed": 505, "GrowerParams.GrowthCycles": 70,
            "GrowerParams.TrunkGrowth.PlantTargetLength": 20.0, "GrowerParams.Phototropism.Apical": 0.25}
    assert R.set_columns(sets) == ["505", "70", "20.0", "0.25"]
    assert R.set_columns({}) == ["none"] * 4


# part 4. worked by hand: DBH 25 cm is 9.843 in, crown 6.2141 + 1.4026 x 9.843 = 20.019 ft = 6.10 m,
# height 4.5 + exp(4.5202 - 4.8896 / 10.843) = 4.5 + exp(4.0693) = 63.0 ft = 19.2 m. DBH 50 cm is 19.685 in,
# crown 33.82 ft = 10.31 m, height 4.5 + exp(4.2838) = 77.0 ft = 23.5 m (the Oak Crown Reference table)
RT = {"cw_b0_ft": 6.2141, "cw_b1_ft_per_in": 1.4026, "ht_b0": 4.5202, "ht_b1": -4.8896, "base_ft": 4.5,
      "ft_per_m": 3.28084, "cm_per_in": 2.54, "scale_base": 0.95, "scale_base_length_m": 12.0}


def test_scale_for_height_matches_the_note_table():
    got = {h: R.scale_for_height(h, RT) for h in (16.0, 18.0, 24.0, 25.0, 28.0)}
    print(got)
    assert got == {16.0: 1.267, 18.0: 1.425, 24.0: 1.9, 25.0: 1.979, 28.0: 2.217}


def test_bechtold_crown_width():
    a, b = R.bechtold_cw_m(25.0, RT), R.bechtold_cw_m(50.0, RT)
    print("crown 25 and 50 cm", a, b)
    assert a == pytest.approx(6.1, abs=0.05)
    assert b == pytest.approx(10.3, abs=0.05)


def test_fvs_height():
    a, b = R.fvs_height_m(25.0, RT), R.fvs_height_m(50.0, RT)
    print("height 25 and 50 cm", a, b)
    assert a == pytest.approx(19.2, abs=0.05)
    assert b == pytest.approx(23.5, abs=0.05)


def test_low_limb_share_counts_under_the_floor():
    # 10 and 44.9 are low, 45 and 80 are not
    assert R.low_limb_share([10.0, 44.9, 45.0, 80.0], 45.0) == 0.5
    assert R.low_limb_share([60.0, 70.0], 45.0) == 0.0
    assert R.low_limb_share([-5.0], 45.0) == 1.0


def test_low_limb_share_of_no_limbs_is_none():
    assert R.low_limb_share([], 45.0) is None


def test_ratio_guards_missing_and_zero():
    assert R.ratio(6.0, 4.0) == 1.5
    assert R.ratio(None, 4.0) is None
    assert R.ratio(6.0, 0) is None


def test_set3_row_worked_by_hand():
    mesh = {"height_cm": 2400.0, "trunk_width_cm": 50.0, "bones": 1709, "width_x_cm": 1000.0,
            "width_y_cm": 1100.0}
    sets = {"rt": RT, "grower": {"GrowerParams.RandomSeed": 101}, "scale": {"Scale": 1.9}}
    row = R.set3_row("S1", sets, mesh, 80.04, {"line": "PASS S1", "width_ratio": 0.3}, 0.25, ["a.png"], 625)
    print(row)
    # width 10.5 m over crown 10.31 m is 1.02, height 24.0 over 23.5 is 1.02
    assert row == ["S1", "101", "1.900", "24.00", "50.0", "1,709", "0.30", "0.44", "10.50", "10.31", "1.02",
                   "23.47", "1.02", "0.25", "5.67", "`PASS S1`", "80.0", "a.png"]


def test_set3_row_with_nothing_says_none():
    row = R.set3_row("S1", {"rt": RT}, {}, None, None, None, [])
    assert row == ["S1"] + ["none"] * 16 + ["not taken"]


def test_count_assembly_nodes_counts_part_index():
    text = ("(Parts=((MeshObjectPath=a),(MeshObjectPath=b)),"
            "Nodes=((PartIndex=1,T=1),(PartIndex=3,T=2),(PartIndex=0)))")
    assert R.count_assembly_nodes(text) == 3
    assert R.count_assembly_nodes("") == 0


def test_leaf_density_worked_by_hand():
    # 625 nodes over a 10.5 m wide bounds: 10.5 squared is 110.25, 625 / 110.25 is 5.669
    assert R.leaf_density(625, 10.5) == pytest.approx(5.6689, abs=1e-3)
    assert R.leaf_density(None, 10.5) is None
    assert R.leaf_density(625, 0) is None
