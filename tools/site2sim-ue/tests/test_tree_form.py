"""the tree form judge, with no unreal: made-up trees with worked numbers, a true PASS and FAIL per rule.

the star tree: a trunk of 8 one metre steps up Z from the origin (height 8 m), radius 0.25 falling
0.02 a step.
limbs leave the trunk at chosen heights, each 4 one metre steps, at a chosen elevation and azimuth,
radius 0.04
falling 0.005 a step. the limbs are order 1 and the trunk is order 0, since the trunk is thicker.
by hand, for limbs at +40 degrees: every limb segment points up, so down share 0 and mean elevation 40.
turned to -40 degrees every segment points down: down share 1, elevation -40, every chord points down.
a limb leaving a trunk that arrives going straight up, at elevation e, makes an angle of 90 - e with it.
limbs at z 3, 4 and 5 (first branch height 3 / 8 = 0.375), azimuths 0, 120 and 240 degrees.
trunk path length 8, limb path length 4, so the order 1 length ratio is 0.5.
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tree_form as T  # noqa: E402
import tree_form_baseline as B  # noqa: E402

PARAMS = {"eps_m": 1e-6, "min_branch_len_frac": 0.05, "taper_slack": 0.05, "junction_tol": 0.001,
          "min_fit_branches": 8, "min_azimuth_branches": 3, "min_trees_per_band": 3}


def build(nodes):
    """nodes: (parent, (x, y, z), r) in order."""
    return T.Tree("made_up", "bones", np.array([n[1] for n in nodes], float),
                  np.array([n[0] for n in nodes]), np.array([n[2] for n in nodes], float))


def star(elev=40.0, az=(0.0, 120.0, 240.0), at=(3, 4, 5), limb_steps=4, trunk_r0=0.25, no_radius=False):
    nodes = [(-1, (0, 0, 0), trunk_r0)]
    for i in range(1, 9):
        nodes.append((i - 1, (0, 0, float(i)), trunk_r0 - 0.02 * i))
    for a, k in zip(az, at, strict=True):
        prev = k
        for j in range(1, limb_steps + 1):
            e, ar = math.radians(elev), math.radians(a)
            x = j * math.cos(e) * math.cos(ar)
            y = j * math.cos(e) * math.sin(ar)
            z = k + j * math.sin(e)
            nodes.append((prev, (x, y, z), 0.04 - 0.005 * j))
            prev = len(nodes) - 1
    t = build(nodes)
    if no_radius:
        t.radius = None
    return t


def y_tree(r_parent, r_child):
    """a stem of 3 nodes at radius r_parent forking at node 2 into two arms of 3 nodes of radius r_child."""
    nodes = [(-1, (0, 0, 0), r_parent), (0, (0, 0, 1), r_parent), (1, (0, 0, 2), r_parent)]
    for sx in (1, -1):
        prev = 2
        for j in range(1, 4):
            nodes.append((prev, (sx * j, 0, 2 + j), r_child))
            prev = len(nodes) - 1
    return build(nodes)


def m_of(tree):
    return T.measure_tree(tree, PARAMS)


# ---------------------------------------------------------------- readers and order

def test_dump_reader_ids_radius_and_schema(tmp_path):
    d = {"schema": T.SCHEMA, "tree": "x", "source": "bones", "units": "m", "up": "z",
         "points": [{"id": 10, "parent": -1, "p": [0, 0, 0], "r": None},
                    {"id": 30, "parent": 10, "p": [0, 0, 1], "r": None},
                    {"id": 20, "parent": 30, "p": [1, 0, 2], "r": None}]}
    f = tmp_path / "x.json"
    f.write_text(json.dumps(d))
    t = T.load_dump(f)
    print("parents", t.parent.tolist(), "radius", t.radius)
    assert t.parent.tolist() == [-1, 0, 1]
    assert t.radius is None
    d["schema"] = "other"
    f.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        T.load_dump(f)


def growth_dict():
    """branch 1: points 0 1 2 going up. branch 2 starts on top of point 1 (bud 5) and goes sideways and up.
    raw positions are (x, y up, z) so the Tree must have (x, z, y)."""
    pos = [[0, 0, 0], [0, 1, 0], [0, 2, 0], [0, 1, 0], [1, 2, 0]]
    return {"points": {"positions": pos, "attributes": {
                "pscale": {"values": [0.1, 0.09, 0.08, 0.05, 0.04]},
                "budNumber": {"values": [1, 5, 6, 5, 5]}}},
            "primitives": {"points": [[0, 1, 2], [3, 4]], "attributes": {
                "branchNumber": {"values": [1, 2]}, "branchParentNumber": {"values": [0, 1]},
                "branchSourceBudNumber": {"values": [0, 5]}}}}


def test_growth_reader_swaps_axes_and_links_junction():
    t = T.tree_from_growth(growth_dict(), "g")
    print("parent", t.parent.tolist(), "pos4", t.pos[4].tolist())
    assert t.parent.tolist() == [-1, 0, 1, 1, 3]
    assert t.pos[4].tolist() == [1.0, 0.0, 2.0]       # raw y 2 is up, so z 2
    s = T.structure(t, PARAMS)
    assert s.order.tolist() == [0, 0, 0, 1, 1]        # point 2 is thicker than point 3, so it continues
    assert s.height == 2.0
    assert len(s.branches) == 2


def test_order_falls_back_to_subtree_length_without_radii():
    t = y_tree(0.1, 0.05)
    t.radius = None
    s = T.structure(t, PARAMS)
    # equal arms, the first one found continues
    assert sorted(set(s.order.tolist())) == [0, 1]
    t2 = build([(-1, (0, 0, 0), 0), (0, (0, 0, 1), 0), (1, (1, 0, 1), 0),
                (1, (0, 0, 2), 0), (3, (0, 0, 3), 0)])
    t2.radius = None
    assert T.structure(t2, PARAMS).order.tolist() == [0, 0, 1, 0, 0]   # the long way up wins


# ---------------------------------------------------------------- T1

def test_t1_up_passes_and_down_fails():
    band = {"t1_down_o1": {"lo": 0, "hi": 0.2}, "t1_elev_o1": {"lo": 10, "hi": 80},
            "t1_chord_down_o1": {"lo": 0, "hi": 0.2}}
    up, down = m_of(star(40)), m_of(star(-40))
    print("up", up["t1_down_o1"], up["t1_elev_o1"], up["t1_chord_down_o1"])
    print("down", down["t1_down_o1"], down["t1_elev_o1"], down["t1_chord_down_o1"])
    assert up["t1_down_o1"] == 0.0 and up["t1_chord_down_o1"] == 0.0
    assert up["t1_elev_o1"] == pytest.approx(40.0)
    assert down["t1_down_o1"] == 1.0 and down["t1_chord_down_o1"] == 1.0
    assert down["t1_elev_o1"] == pytest.approx(-40.0)
    assert up["max_order"] == 1 and up["branches"] == 4
    ok_up, line_up = T.judge("up", up, band)
    ok_dn, line_dn = T.judge("down", down, band)
    print(line_up)
    print(line_dn)
    assert ok_up and line_up.startswith("PASS")
    assert not ok_dn and line_dn.startswith("FAIL")
    assert all(f"T1 {k}" in line_dn for k in band)


# ---------------------------------------------------------------- T2 and T3

def test_t2_s_one_passes_and_s_three_fails():
    band = {"t2_s_median": {"lo": 0.8, "hi": 1.6}}
    r1 = 0.1 / math.sqrt(2)                  # S = 2 * 0.005 / 0.01 = 1
    r3 = 0.1 * math.sqrt(1.5)                # S = 2 * 0.015 / 0.01 = 3
    ok = m_of(y_tree(0.1, r1))
    bad = m_of(y_tree(0.1, r3))
    print("S", ok["t2_s_median"], bad["t2_s_median"])
    assert ok["t2_s_median"] == pytest.approx(1.0)
    assert bad["t2_s_median"] == pytest.approx(3.0)
    assert T.judge("ok", ok, band)[0]
    ok3, line = T.judge("bad", bad, band)
    print(line)
    assert not ok3 and "T2 t2_s_median" in line


def test_t2_t3_skipped_without_radii():
    m = m_of(star(40, no_radius=True))
    assert m["t2_s_median"] is None and m["t3_taper_viol"] is None and m["t5_a"] is None
    band = {"t2_s_median": {"lo": 1, "hi": 1.2}, "t3_taper_viol": {"lo": 0, "hi": 0}}
    assert T.judge("bones", m, band)[0]       # nothing to judge, nothing fails


def test_t3_thickening_toward_the_tip_fails():
    band = {"t3_taper_viol": {"lo": 0, "hi": 0.0}, "t3_child_thicker": {"lo": 0, "hi": 0.0}}
    good = m_of(star(40))
    print("taper", good["t3_taper_viol"], good["t3_child_thicker"])
    assert good["t3_taper_viol"] == 0.0 and good["t3_child_thicker"] == 0.0
    assert T.judge("good", good, band)[0]
    t = star(40)
    t.radius[9:13] = [0.02, 0.03, 0.04, 0.05]      # first limb widens by 50 percent a step, order 1 chain
    bad = m_of(t)
    print("taper bad", bad["t3_taper_viol"])
    assert bad["t3_taper_viol"] > 0
    assert not T.judge("bad", bad, band)[0]
    # a child thicker than its parent at a junction
    thick = m_of(y_tree(0.1, 0.12))
    assert thick["t3_child_thicker"] == 1.0


# ---------------------------------------------------------------- T4 to T8

def test_t4_angle_passes_at_45_and_fails_when_flat_or_hanging():
    band = {"t4_mean_o1": {"lo": 20, "hi": 70}}
    ok = m_of(star(45))
    print("t4", ok["t4_mean_o1"], m_of(star(-40))["t4_mean_o1"])
    assert ok["t4_mean_o1"] == pytest.approx(45.0)
    assert T.judge("ok", ok, band)[0]
    assert m_of(star(-40))["t4_mean_o1"] == pytest.approx(130.0)
    assert not T.judge("hang", m_of(star(-40)), band)[0]
    assert not T.judge("flat", m_of(star(0)), band)[0]      # 90 degrees


def test_t5_child_shorter_passes_and_longer_fails():
    band = {"t5_ratio_o1": {"lo": 0.0, "hi": 0.9}}
    ok = m_of(star(40))
    assert ok["t5_ratio_o1"] == pytest.approx(0.5)
    assert T.judge("ok", ok, band)[0]
    long_limbs = m_of(star(40, limb_steps=12))              # 12 m limbs on an 8 m trunk
    assert long_limbs["t5_ratio_o1"] == pytest.approx(1.5)
    assert not T.judge("long", long_limbs, band)[0]


def test_t6_first_branch_height_and_widest_point():
    band = {"t6_first_branch": {"lo": 0.3, "hi": 0.8}}
    ok = m_of(star(40))
    print("t6", ok["t6_first_branch"], ok["t6_widest_h"])
    assert ok["t6_first_branch"] == pytest.approx(0.375)     # lowest limb leaves at z 3 of 8
    assert T.judge("ok", ok, band)[0]
    low = m_of(star(40, at=(1, 2, 3)))
    assert low["t6_first_branch"] == pytest.approx(0.125)
    assert not T.judge("low", low, band)[0]
    # widest point: a limb tip, 4 cos 40 out, at z = k + 4 sin 40 for k 3 to 5 (all equally wide, any may win)
    rise = 4 * math.sin(math.radians(40))
    assert (3 + rise) / 8 - 1e-9 <= ok["t6_widest_h"] <= (5 + rise) / 8 + 1e-9


def test_t8_spread_passes_and_one_sided_fails():
    band = {"t8_resultant": {"lo": 0.0, "hi": 0.5}}
    ok = m_of(star(40))
    print("t8", ok["t8_resultant"], m_of(star(40, az=(0, 0, 0)))["t8_resultant"])
    assert ok["t8_resultant"] == pytest.approx(0.0, abs=1e-9)
    assert T.judge("ok", ok, band)[0]
    one = m_of(star(40, az=(0, 10, 350)))
    assert one["t8_resultant"] > 0.9
    assert not T.judge("one", one, band)[0]
    assert m_of(y_tree(0.1, 0.05))["t8_resultant"] is None   # under min_azimuth_branches


# ---------------------------------------------------------------- judge, groups, baseline

def test_judge_line_and_none_skipped():
    band = {"t1_down_o1": {"lo": 0, "hi": 0.2}}
    assert T.judge("a", {"t1_down_o1": None}, band) == (True, "PASS a: 0 measures inside their bands")
    assert T.judge("a", {"t1_down_o1": float("nan")}, band)[0]
    ok, line = T.judge("a", {"t1_down_o1": 0.5}, band)
    assert not ok and line == "FAIL a: T1 t1_down_o1=0.5 outside 0..0.2"


def test_group_of_first_match_and_unmapped():
    cfg = {"group_map": {"oak": "broadleaf", "pine": "conifer"}}
    assert T.group_of("Megaplant__English_Oak_A", cfg) == "broadleaf"
    assert T.group_of("scots_pine_b", cfg) == "conifer"
    assert T.group_of("bracken", cfg) is None


REAL_CFG = json.loads(B.BANDS_FILE.read_text(encoding="utf-8"))
GP = "/Game/Megaplant_Library/%s/x"


def test_group_map_splits_conifers_by_habit_and_none_fall_to_broadleaf():
    # pines and juniper raise their limbs, spruce, cypress, cedar and hemlock carry them below horizontal
    for n in ("Tree_Aleppo_Pine", "Tree_Baltic_Pine", "Tree_Utah_Juniper"):
        assert T.group_of(GP % n, REAL_CFG) == "conifer_rising", n
    for n in ("Tree_Japanese_Cypress", "Tree_Himalayan_Cedar", "Tree_Norway_Spruce", "Tree_Eastern_Hemlock"):
        assert T.group_of(GP % n, REAL_CFG) == "conifer_drooping", n


def test_group_map_bamboo_is_an_excluded_grass():
    g = T.group_of(GP % "Tree_Giant_Bamboo", REAL_CFG)
    assert g == "grass" and g in REAL_CFG["excluded_groups"]


def test_group_map_dead_pine_is_dead_not_conifer():
    g = T.group_of(GP % "Tree_Dead_Pine", REAL_CFG)
    assert g == "dead" and g in REAL_CFG["excluded_groups"]


def test_group_map_sapling_wins_over_species_and_is_banded_with_enough_trees():
    assert T.group_of(GP % "Tree_Baltic_Pine_Saplings_01", REAL_CFG) == "sapling"
    assert T.group_of(GP % "Tree_Baltic_Pine_01", REAL_CFG) == "conifer_rising"
    assert "sapling" not in REAL_CFG["excluded_groups"]
    cfg = dict(CFG, params=dict(PARAMS, min_trees_per_band=3))
    assert "t1_down_o1" in B.make_bands(rows_of("sapling", [0.1, 0.2, 0.3]), cfg)["sapling"]
    assert "t1_down_o1" not in B.make_bands(rows_of("sapling", [0.1, 0.2]), cfg)["sapling"]


def test_group_map_order_specific_beats_tree_catch_all_and_ginkgo_stays_broadleaf():
    cfg = {"group_map": [["pine", "conifer"], ["/tree_", "broadleaf"]]}
    assert T.group_of("/x/Tree_Pine_A", cfg) == "conifer"          # specific first
    assert T.group_of("/x/Tree_Oak_A", cfg) == "broadleaf"
    assert T.group_of(GP % "Tree_Ginkgo", REAL_CFG) == "broadleaf"


SC = {"max_share_of_band": 0.25,
      "species": {"a": {"samples": "sa", "packs": "pa"}, "b": {"samples": "sb", "packs": "pb"}}}
SBANDS = {"g": {"t1_down_o1": {"lo": 0.0, "hi": 1.0}, "t2_s_median": {"lo": 1.0, "hi": 2.0}}}


def srow(name, source, **m):
    return {"name": name, "source": source, "group": "g", **m}


def test_source_check_ok_fail_pending_and_no_radius():
    rows = [srow("pa_1", "bones", t1_down_o1=0.10), srow("sa_1", "growth_json", t1_down_o1=0.20,
                                                         t2_s_median=1.5),
            srow("sb_1", "growth_json", t1_down_o1=0.5)]            # b has no bones yet
    r = T.source_check(rows, SBANDS, SC)
    assert r["species"]["a"]["measures"]["t1_down_o1"]["diff_share"] == pytest.approx(0.10)
    assert r["mixable"]["t1_down_o1"] is True                      # b is pending, not failed
    assert r["species"]["b"]["measures"]["t1_down_o1"]["status"] == "pending"
    assert r["mixable"]["t2_s_median"] is False                    # bones lack radius
    assert r["mixable"]["t8_resultant"] is None                    # nothing measured anywhere
    rows[0]["t1_down_o1"] = 0.60                                   # gap 0.4 of the band, over 0.25
    assert T.source_check(rows, SBANDS, SC)["mixable"]["t1_down_o1"] is False



def test_bones_only_takes_the_measured_disagreements_and_leaves_radius_to_json():
    rows = [srow("pa_1", "bones", t1_down_o1=0.60), srow("sa_1", "growth_json", t1_down_o1=0.20,
                                                         t2_s_median=1.5)]
    r = T.source_check(rows, SBANDS, SC)
    print("mixable", {k: v for k, v in r["mixable"].items() if v is not None})
    # t1 differs by 0.4 of the band, over 0.25, so bones only. t2 is not mixable but bones cannot measure it
    assert T.bones_only(r) == ["t1_down_o1"]
    rows[0]["t1_down_o1"] = 0.25                                   # gap 0.05, mixable
    assert T.bones_only(T.source_check(rows, SBANDS, SC)) == []

CFG = {"params": PARAMS, "margin": {"rel_of_span": 0.1, "floor": {"share": 0.02, "deg": 3.0, "ratio": 0.05}},
       "excluded_groups": ["plant"]}


def rows_of(group, values, key="t1_down_o1"):
    return [{"group": group, "name": f"{group}{i}", key: v} for i, v in enumerate(values)]


def test_make_bands_percentiles_margin_and_exclusion():
    # 0.00 to 0.20 in steps of 0.01: p5 = 0.01, p95 = 0.19, span 0.18, margin max(0.018, floor 0.02) = 0.02
    rows = rows_of("broadleaf", [i / 100 for i in range(21)]) + rows_of("plant", [0.5] * 5) \
        + rows_of("shrub", [0.1, 0.2])
    bands = B.make_bands(rows, CFG)
    print(bands)
    assert set(bands) == {"broadleaf", "shrub"}            # plants out
    assert bands["broadleaf"]["t1_down_o1"] == {"lo": 0.0, "hi": 0.21, "n": 21}
    assert "t1_down_o1" not in bands["shrub"]               # two trees, under min_trees_per_band
    deg = B.make_bands(rows_of("broadleaf", [30.0, 40.0, 50.0], "t1_elev_o1"), CFG)
    # p5 31, p95 49, span 18, margin max(1.8, floor 3) = 3
    assert (deg["broadleaf"]["t1_elev_o1"]["lo"], deg["broadleaf"]["t1_elev_o1"]["hi"]) == (28.0, 52.0)
    # a spread (std) cannot go below zero, but an elevation can
    low = B.make_bands(rows_of("broadleaf", [0.0, 1.0, 2.0], "t4_std_o1"), CFG)
    assert low["broadleaf"]["t4_std_o1"]["lo"] == 0.0
    neg = B.make_bands(rows_of("broadleaf", [-10.0, -9.0, -8.0], "t1_elev_o1"), CFG)
    assert neg["broadleaf"]["t1_elev_o1"]["lo"] < -10.0


def test_every_tree_passes_the_band_it_set():
    trees = [m_of(star(e)) for e in (30, 35, 40, 42, 45)]
    for m in trees:
        m["group"] = "broadleaf"
    band = B.make_bands(trees, CFG)["broadleaf"]
    assert "t1_elev_o1" in band and "t6_first_branch" in band
    for m in trees:
        ok, line = T.judge(m["name"], m, band)
        assert ok, line
    ok, line = T.judge("hanging", m_of(star(-40)), band)
    print(line)
    assert not ok


# ------------------------------------------------ real data, skipped when the samples are absent

SAMPLES = os.environ.get("S2S_PVE_SAMPLES")


@pytest.mark.skipif(not SAMPLES or not Path(SAMPLES).is_dir(), reason="S2S_PVE_SAMPLES not set")
def test_real_beech_and_maple_read_sanely():
    beech = next(Path(SAMPLES).rglob("Beech_01.json"))
    maple = next(Path(SAMPLES).rglob("NorwayMaple_01.json"))
    mb, mm = m_of(T.load_growth_json(beech)), m_of(T.load_growth_json(maple))
    for m in (mb, mm):
        print(m["name"], m["points"], m["branches"], m["max_order"], round(m["height_m"], 2),
              "down o1", m["t1_down_o1"], "elev o1", m["t1_elev_o1"])
    assert 15 < mb["height_m"] < 35                          # a unit or axis error would show here
    assert mb["t1_down_o1"] < 0.2 and mm["t1_down_o1"] < 0.2  # the lane's stop clause: no axis wrong


def test_make_bands_bones_only_drops_the_json_rows_for_that_measure():
    # bones 0.0, 0.1, 0.2 and json 0.8, 0.9: mixed the top is near 0.9, bones only p95 = 0.19 plus margin 0.02
    bones_rows = [{"group": "broadleaf", "name": f"b{i}", "source": "bones", "t1_down_o1": v}
                  for i, v in enumerate([0.0, 0.1, 0.2])]
    json_rows = [{"group": "broadleaf", "name": f"j{i}", "source": "growth_json", "t1_down_o1": v}
                 for i, v in enumerate([0.8, 0.9])]
    rows = bones_rows + json_rows
    mixed = B.make_bands(rows, CFG)["broadleaf"]["t1_down_o1"]
    bones = B.make_bands(rows, CFG, ["t1_down_o1"])["broadleaf"]["t1_down_o1"]
    print("mixed", mixed, "bones only", bones)
    assert mixed["hi"] > 0.8 and bones["n"] == 3 and bones["hi"] == pytest.approx(0.21)


def test_both_conifer_habits_are_banded():
    assert not {"conifer_rising", "conifer_drooping"} & set(REAL_CFG["excluded_groups"])

