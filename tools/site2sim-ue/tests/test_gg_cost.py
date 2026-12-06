"""the cost rows' pure helpers, no unreal. the numbers are worked by hand in each test."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_cost as C  # noqa: E402

T = {"repeats": 3, "min_over_ms": 1.0, "repeat_tol": 0.10}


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


def test_over_subtracts_the_mean_floor():
    rows = [{"tag": "grass_off_1", "GPUTime": 5.0}, {"tag": "grass_off_2", "GPUTime": 6.0},
            {"tag": "cull_60m", "GPUTime": 8.0}, {"tag": "no_reading"}]
    got = C.over(rows)
    print(got)
    assert got["floor"] == 5.5 and got["rows"][2]["GPUTime_over_floor"] == 2.5
    assert "GPUTime_over_floor" not in got["rows"][3]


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
