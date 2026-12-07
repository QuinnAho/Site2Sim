"""the cost rows' pure helpers, no unreal. the numbers are worked by hand in each test."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_cost as C  # noqa: E402

T = {"repeats": 3, "min_over_ms": 1.0, "repeat_tol": 0.10}
ROWS = json.loads((Path(__file__).resolve().parent / "gg_cost_rows.json").read_text(encoding="utf-8"))
ROWS_D = json.loads((Path(__file__).resolve().parent / "gg_cost_rows_d.json").read_text(encoding="utf-8"))
POST = {"post_pass": "PostProcessing", "post_tol_ms": 0.3}


def row(tag, gpu, post):
    passes = [] if post is None else [["PostProcessing", post, 5]]
    return {"tag": tag, "GPUTime": gpu, "profile_passes": passes}


def test_a_heavy_load_with_steady_repeats_passes():
    # floor 5.0 to 5.2, load 14.6 to 15.4: gap 14.6 - 5.2 = 9.4, spreads 0.1 / 5.1 = 0.02 and 0.4 / 15 = 0.027
    v = C.proof([5.0, 5.1, 5.2], [14.6, 15.0, 15.4], T)
    print(v)
    assert v["ok"] and v["over"] == 9.9 and v["worst_gap"] == 9.4


def test_a_measure_that_does_not_see_the_load_fails():
    # part a's second session: 2.21 off, 2.19 to 2.26 on, so the gap is under 0
    v = C.proof([2.21, 2.21, 2.21], [2.26, 2.19, 2.20], T)
    print(v)
    assert not v["ok"] and v["worst_gap"] < 0


def test_repeats_that_disagree_fail():
    # load 10, 15, 20: mean 15, worst 5 / 15 = 0.33, over the 0.10 band
    v = C.proof([5.0, 5.0, 5.0], [10.0, 15.0, 20.0], T)
    print(v)
    assert not v["ok"] and v["spread_on"] > 0.3


def test_too_few_readings_fail():
    v = C.proof([5.0], [15.0], T)
    print(v)
    assert not v["ok"]


def test_over_subtracts_the_median_floor():
    rows = [{"tag": "grass_off_1", "GPUTime": 5.0}, {"tag": "grass_off_2", "GPUTime": 6.0},
            {"tag": "cull_60m", "GPUTime": 8.0}, {"tag": "no_reading"}]
    got = C.over(rows)
    print(got)
    assert got["floor"] == 5.5 and got["rows"][2]["GPUTime_over_floor"] == 2.5
    assert "GPUTime_over_floor" not in got["rows"][3]


def test_one_hitched_floor_row_does_not_move_the_floor():
    # floors 5.0, 5.1, 9.0: the median is 5.1 (the mean, 6.37, would hide 1.27 ms), so 8.0 reads 2.9
    rows = [row("grass_off", 5.0, None), row("grass_off_2", 5.1, None), row("grass_off_3", 9.0, None),
            row("on", 8.0, None)]
    got = C.over(rows)
    print(got["floor"], got["rows"][3])
    assert got["floor"] == 5.1 and got["rows"][3]["GPUTime_over_floor"] == 2.9


def test_the_real_opaque_tile_rows_of_session_d_read_near_their_proof():
    # block 2 part g d: 9 floor rows, one hitched to 6.582. sorted 4.163, 4.163, 4.171, 4.205, 4.211, 4.216,
    # 4.224, 4.231, 6.582, so the median floor is 4.211 (the mean, 4.4, gave 1.67 to 1.73). the opaque rows
    # 6.196, 6.177 and 6.133 read 1.985, 1.966 and 1.922. d's own proof says 1.947
    got = C.over(ROWS_D["d"])
    opq = {r["tag"]: r["GPUTime_over_floor"] for r in got["rows"] if r["tag"].startswith("leaf_opq")}
    print(got["floor"], opq)
    assert got["floor"] == 4.211 and len(opq) == 3
    assert opq == {"leaf_opq_spread": 1.985, "leaf_opq_spread_ab2": 1.966, "leaf_opq_spread_ab3": 1.922}
    assert all(1.85 <= v <= 2.05 for v in opq.values())


def test_profile_reads_the_graphics_queue_wherever_it_sits():
    tree = [{"Name": "Graphics", "InclusiveMs": 12.5, "Children": [
        {"Name": "BasePass", "InclusiveMs": 3.0}, {"Name": "Nanite::VisBuffer", "InclusiveMs": 6.0}]},
        {"Name": "Async Compute", "InclusiveMs": 1.0}]
    for answer in (tree, {"returnValue": tree}, {"result": {"returnValue": tree}}):
        p = C.profile(answer)
        print(p)
        assert p["graphics_ms"] == 12.5 and p["top"][0] == ["Nanite::VisBuffer", 6.0]
        assert p["queues"]["Async Compute"] == 1.0
    assert C.profile({"returnValue": []}) is None
    wrapped = [{"Name": "Graphics", "InclusiveMs": 12.5, "Children": [{"Name": "Frame 7", "InclusiveMs": 12.4,
                                                                       "Children": tree[0]["Children"]}]}]
    p = C.profile(wrapped)
    print("wrapped:", p)
    assert p["graphics_ms"] == 12.5 and p["top"] == [["Nanite::VisBuffer", 6.0], ["BasePass", 3.0]]
    assert C.median_of([{"graphics_ms": 3.0}, None, {"graphics_ms": 5.0}, {"graphics_ms": 4.0}]) == 4.0
    # a capture without the key is skipped, none at all is None
    assert C.median_of([{"scene_ms": None}, {"scene_ms": 2.0}], "scene_ms") == 2.0
    assert C.median_of([{"scene_ms": None}], "scene_ms") is None


def _frame(scene_kids, beside=()):
    """a capture shaped like the editor's (part e's first session): queue, one frame node, the scene render
    beside slate, the render graph wrapper, then the passes inside a "Scene" scope with a few beside it.
    an async compute queue holds lumen."""
    rdg = [{"Name": "Scene", "InclusiveMs": 3.1, "Children": scene_kids}, *beside]
    return [{"Name": "Compute", "InclusiveMs": 2.1, "Children": [
        {"Name": "Frame 12", "InclusiveMs": 2.1, "Children": [
            {"Name": "SceneRender - ViewFamilies", "InclusiveMs": 2.0, "Children": [
                {"Name": "RenderGraphExecute - /ViewFamilies", "InclusiveMs": 2.0, "Children": [
                    {"Name": "Scene", "InclusiveMs": 2.0, "Children": [
                        {"Name": "DiffuseIndirectAndAO", "InclusiveMs": 1.5},
                        {"Name": "LumenSceneLighting", "InclusiveMs": 0.5}]}]}]}]}]},
        {"Name": "Graphics", "InclusiveMs": 4.0, "Children": [
            {"Name": "Frame 12", "InclusiveMs": 3.9, "Children": [
                {"Name": "SceneRender - ViewFamilies", "InclusiveMs": 3.3, "Children": [
                    {"Name": "RenderGraphExecute - /ViewFamilies", "InclusiveMs": 3.25, "Children": rdg}]},
                {"Name": "RenderGraphExecute - Slate", "InclusiveMs": 0.3}]}]}]


def test_profile_reads_the_passes_under_the_scene_render():
    # 14 passes of 0.1 to 1.4 ms inside Scene, Nanite::Streaming 0.35 beside it: the top 12 are 1.4 down to
    # 0.4 with 0.35 between 0.4 and 0.3, so 0.3 drops out. the old keys stay
    kids = [{"Name": f"Pass{i}", "InclusiveMs": i / 10} for i in range(1, 15)]
    p = C.profile({"returnValue": _frame(kids, [{"Name": "Nanite::Streaming", "InclusiveMs": 0.35}])})
    print(p)
    assert p["graphics_ms"] == 4.0 and p["queues"]["Compute"] == 2.1
    assert p["top"] == [["SceneRender - ViewFamilies", 3.3], ["RenderGraphExecute - Slate", 0.3]]
    assert p["scene_ms"] == 3.3
    assert len(p["passes"]) == 12 and p["passes"][0] == ["Pass14", 1.4]
    assert p["passes"][-2:] == [["Pass4", 0.4], ["Nanite::Streaming", 0.35]]
    assert p["compute_passes"] == [["DiffuseIndirectAndAO", 1.5], ["LumenSceneLighting", 0.5]]
    # Scene alone under the wrapper: its passes straight
    p = C.profile(_frame(kids[:3]))
    print(p["passes"])
    assert p["passes"] == [["Pass3", 0.3], ["Pass2", 0.2], ["Pass1", 0.1]]
    # no scene render node: the old keys, no passes
    q = C.profile([{"Name": "Graphics", "InclusiveMs": 1.0, "Children": [{"Name": "A", "InclusiveMs": 0.5},
                                                                         {"Name": "B", "InclusiveMs": 0.4}]}])
    print(q)
    assert q["passes"] == [] and q["scene_ms"] is None and q["top"][0] == ["A", 0.5]


def test_median_passes_takes_each_pass_median():
    # BasePass 1.0, 3.0, 2.0 -> 2.0 over 3 captures, Nanite 5.0 and 4.0 -> 4.5 over 2, a None is skipped
    a = {"passes": [["BasePass", 1.0], ["Nanite", 5.0]]}
    b = {"passes": [["BasePass", 3.0], ["Nanite", 4.0]]}
    c = {"passes": [["BasePass", 2.0]]}
    got = C.median_passes([a, None, b, c])
    print(got)
    assert got == [["Nanite", 4.5, 2], ["BasePass", 2.0, 3]]
    assert C.median_passes([{"compute_passes": [["Lumen", 1.0]]}], "compute_passes") == [["Lumen", 1.0, 1]]


def test_the_tuning_file_loads():
    t = C.tuning()
    print(t)
    assert t["repeats"] == 3 and t["repeat_tol"] == 0.10 and t["budget_60m_ms"] == 3.0


def test_a_row_in_the_other_post_state_is_void():
    # floors 5.0 and 5.2 read post 1.6, the on row reads post 0.5: 1.1 apart, over the 0.3 band, so no floor
    # in its state. the row in the floors' state (post 1.7, 0.1 off) reads 9.0 - 5.1 = 3.9
    rows = [row("grass_off", 5.0, 1.6), row("grass_off_2", 5.2, 1.6), row("on_a", 7.0, 0.5),
            row("on_b", 9.0, 1.7)]
    got = C.over(rows, t=POST)
    print(got)
    assert got["void"] == 1 and got["unreadable"] == 0
    assert got["rows"][2]["void"] and "GPUTime_over_floor" not in got["rows"][2]
    assert "0.5" in got["rows"][2]["void_why"] and "1.6" in got["rows"][2]["void_why"]
    assert not got["rows"][3].get("void") and got["rows"][3]["GPUTime_over_floor"] == 3.9


def test_a_row_reads_against_the_floors_of_its_own_state():
    # a high floor 5.6 at post 1.6 and a low floor 4.2 at 0.5. the low row 6.2 reads 2.0, not 6.2 - 4.9
    rows = [row("grass_off", 5.6, 1.6), row("grass_off_2", 4.2, 0.5), row("on_low", 6.2, 0.52)]
    got = C.over(rows, t=POST)
    print(got["rows"][2])
    assert got["rows"][2]["GPUTime_over_floor"] == 2.0 and got["void"] == 0


def test_a_row_with_no_post_reading_is_counted_not_void():
    # no pass list: read against both floors (median 5.0), 8.0 - 5.0 = 3.0, marked, not void
    rows = [row("grass_off", 4.8, 1.6), row("grass_off_2", 5.2, 1.6), row("on", 8.0, None)]
    got = C.over(rows, t=POST)
    print(got)
    assert got["unreadable"] == 1 and got["void"] == 0
    assert got["rows"][2]["post_unreadable"] and got["rows"][2]["GPUTime_over_floor"] == 3.0


def test_the_real_lawn_rows_ran_in_the_other_state_and_are_void():
    # block 2 e g1: floors post 1.594 to 1.599, its three lawn rows 0.525 to 0.540
    got = C.over(ROWS["g1"])
    print([(r["tag"], r.get("void")) for r in got["rows"]])
    assert [r["tag"] for r in got["rows"] if r.get("void")] == [
        "turf_cull15_noshadow", "turf_cull30_noshadow", "turf_cull15"]
    assert got["void"] == 3


def test_a_real_session_in_one_state_has_no_void_row():
    # block 2 f l2: every row reads 0.497 to 0.540
    got = C.over(ROWS["f_l2"])
    print(got["void"], got["unreadable"], len(got["rows"]))
    assert got["void"] == 0 and got["unreadable"] == 0
    assert all("GPUTime_over_floor" in r for r in got["rows"])


def test_the_real_session_that_flipped_reads_each_row_against_its_own_floors():
    # block 2 e l2: the last route sat low (0.534) after floors read high and low. the low floors
    # 4.179, 4.182, 4.191 have the median 4.182, so 7.271 - 4.182 = 3.089, not read against the high floors
    got = C.over(ROWS["e_l2"])
    r = next(r for r in got["rows"] if r["tag"] == "leaf_c12_cull15_noshadow")
    print(r)
    assert got["void"] == 0 and r["GPUTime_over_floor"] == 3.089


def test_a_void_reading_stops_the_proof_and_a_clean_one_does_not():
    off, on = [5.0, 5.1, 5.2], [9.0, 9.1, 9.2]
    ok = C.proof(off, on, T)
    bad = C.proof(off, on, T, void=["lawn_ab2"])
    print(ok["ok"], bad)
    assert ok["ok"] and not bad["ok"] and "lawn_ab2" in bad["why"]
