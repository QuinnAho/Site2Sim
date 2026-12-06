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


def test_the_tuning_file_loads():
    t = C.tuning()
    print(t)
    assert t["repeats"] == 3 and t["repeat_tol"] == 0.10 and t["budget_60m_ms"] == 3.0
