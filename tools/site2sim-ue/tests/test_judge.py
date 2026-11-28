"""the read-back judge, with no unreal: worked numbers on a tiny checkpoint set."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import judge as J  # noqa: E402

STEP = 0.1953125  # z scale 25 / 128 steps per scale, cm


def cps():
    return {"height_step_cm": STEP, "paint_layers": ["a", "b"],
            "heights": [{"name": "p1", "z_cm": 1000.0}, {"name": "p2", "z_cm": 2000.0}],
            "weights": [{"name": "w1", "weights": {"a": 255, "b": 0}},
                        {"name": "w2", "weights": {"a": 100, "b": 155}}]}


def rb(dz=0.0, tz=0.0, wa=100 / 255, res=(5, 5)):
    return {"resolution": list(res),
            "heights": [{"name": "p1", "merged_cm": 1000.0 + dz, "trace_cm": 1000.0 + tz},
                        {"name": "p2", "merged_cm": 2000.0, "trace_cm": 2000.0}],
            "weights": [{"name": "w1", "merged": {"a": 1.0, "b": 0.0}},
                        {"name": "w2", "merged": {"a": wa, "b": 155 / 255}}]}


def test_an_exact_read_passes():
    fails, facts, nums = J.judge(cps(), rb(), 5, 2, 2)
    print(fails, facts, nums)
    assert fails == [] and nums["merged_worst_cm"] == 0 and nums["weight_worst"] == 0


def test_two_steps_pass_and_a_bit_more_fails():
    # 2 steps = 0.390625 cm. 0.39 cm passes, 0.40 cm is 2.05 steps and fails
    assert J.judge(cps(), rb(dz=0.39), 5, 2, 2)[0] == []
    fails, _, nums = J.judge(cps(), rb(dz=0.40), 5, 2, 2)
    print(fails, nums["merged_worst_steps"])
    assert len(fails) == 1 and fails[0].startswith("merged: 1/2")
    assert round(nums["merged_worst_steps"], 2) == 2.05


def test_a_trace_off_fails_on_its_own():
    # a flat collision, as the plain commandlet leaves it: the merged data is right, the trace is not
    fails, _, nums = J.judge(cps(), rb(tz=-500.0), 5, 2, 2)
    print(fails)
    assert len(fails) == 1 and fails[0].startswith("trace:") and nums["trace_off"] == 1


def test_a_missed_trace_fails():
    r = rb()
    r["heights"][1]["trace_cm"] = None
    fails, _, _ = J.judge(cps(), r, 5, 2, 2)
    assert fails == ["trace: no height read at 1 points, first p2"]


def test_weights_two_of_255_pass_and_three_fail():
    assert J.judge(cps(), rb(wa=102 / 255), 5, 2, 2)[0] == []
    fails, _, nums = J.judge(cps(), rb(wa=103 / 255), 5, 2, 2)
    print(fails, nums["weight_worst"])
    assert len(fails) == 1 and fails[0].startswith("weights: 1/4") and round(nums["weight_worst"], 6) == 3


def test_a_missing_weight_and_a_wrong_size_fail():
    r = rb(res=(4, 4))
    del r["weights"][0]["merged"]["b"]
    fails, _, _ = J.judge(cps(), r, 5, 2, 2)
    print(fails)
    assert fails[0] == "landscape resolution [4, 4], want 5 x 5"
    assert any(f.startswith("weights: 1 of 4 not read") for f in fails)


def with_start(z, ground):
    r = rb()
    r["starts"] = [{"name": "ps", "location_cm": [0.0, 0.0, z], "ground_cm": ground}]
    return r


def test_the_player_start_must_stand_1_to_5_m_above_the_ground():
    # 2 m up passes. at the origin under a 270 m terrain the downward trace finds nothing: red
    fails, facts, _ = J.judge(cps(), with_start(27200.0, 27000.0), 5, 2, 2, (100.0, 500.0))
    print(fails, facts)
    assert fails == [] and facts[0] == "player start 2.00 m above the ground"
    assert J.judge(cps(), with_start(0.0, None), 5, 2, 2, (100.0, 500.0))[0] == [
        "no ground under the player start at [0.0, 0.0, 0.0]"]
    assert J.judge(cps(), with_start(27600.0, 27000.0), 5, 2, 2, (100.0, 500.0))[0] == [
        "the ground is 6.00 m under the player start, want 1 to 5 m"]
    assert J.judge(cps(), rb(), 5, 2, 2, (100.0, 500.0))[0] == ["0 player starts, want 1"]


def test_two_landscapes_fail():
    # a rebuild whose clear was not saved leaves the old landscape beside the new one
    r = rb()
    r["landscapes"] = 2
    assert J.judge(cps(), r, 5, 2, 2)[0] == ["2 landscapes in the level, want 1"]


WANT = {"name": "M_s2s_ground", "size": "4K", "suffixes": ["B", "N", "ORM", "H"], "max_samplers": 16}
PAINT = [{"name": "grass", "surface": {"scan_id": "oilpq0"}}, {"name": "rock", "surface": None}]


def mat(name="M_s2s_ground", errors=(), samplers=3, drop=None):
    tex = [f"/Game/Fab/x/T_oilpq0_4K_{s}.T_oilpq0_4K_{s}" for s in WANT["suffixes"] if s != drop]
    return {"path": f"/Game/Sites/s/step_ground_material/{name}.{name}", "errors": list(errors),
            "samplers": samplers, "textures": tex}


def with_mat(m):
    r = rb()
    r["material"] = m
    return r


def test_the_ground_material_line_passes_on_a_clean_material():
    fails, facts, _ = J.judge(cps(), with_mat(mat()), 5, 2, 2, None, (PAINT, WANT))
    print(fails, facts)
    assert fails == []
    assert facts[0] == ("material M_s2s_ground compiled clean, 1/1 surfaces read their 4 textures, "
                        "4 textures on 3 own samplers")


def test_the_ground_material_line_names_each_problem():
    cases = [(mat(name="M_s2s_preview"), "the landscape's material is M_s2s_preview, want M_s2s_ground"),
             (mat(errors=["[SM6] bad pin"]), "the material has 1 compile errors, first [SM6] bad pin"),
             (mat(drop="H"), "grass: the material does not read oilpq0's H"),
             (mat(samplers=17), "the material takes 17 own samplers, the limit is 16"),
             (None, "the landscape has no material")]
    for m, want in cases:
        fails, _, _ = J.judge(cps(), with_mat(m), 5, 2, 2, None, (PAINT, WANT))
        print(fails)
        assert fails == [want]


def test_no_ground_check_without_surfaces():
    # a build.json before 0.4.0: the material is not judged, as before
    fails, facts, _ = J.judge(cps(), with_mat(None), 5, 2, 2)
    assert fails == [] and not any(f.startswith("material") for f in facts)
