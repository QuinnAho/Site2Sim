"""the routes file check, pure, no unreal. each test says what it expects by hand."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_routes as R  # noqa: E402

POSES = {"back10_pitch20", "eye_1p7m", "up_60m", "up_120m"}


def route(label="a", **kw):
    return {"label": label, "poses": ["eye_1p7m"], "varieties": [["/Game/m", 5.0, 20.0]], "end_cull_m": 20.0,
            **kw}


def test_a_good_file_has_no_problem():
    doc = {"floor_repeats": 3, "routes": [route("a", ab_repeats=3, occlusion=True), route("b")]}
    got = R.check(doc, POSES)
    print(got)
    assert got == []


def test_the_tags_a_doc_makes():
    # floors grass_off, _2, _3. route a: its row, ab 3 gives floors ab1..ab3 with a noinv at 2, on rows ab2
    # (and noinv) and ab3, then occ1. route b: its row only. a cost-off route makes none.
    doc = {"floor_repeats": 3, "routes": [route("a", ab_repeats=3, occlusion=True), route("b"),
                                          route("c", cost=False, checks=False)]}
    got = R.tags(doc)
    print(got)
    assert got == ["grass_off", "grass_off_2", "grass_off_3", "a", "grass_off_a_ab1", "a_ab2", "a_ab2_noinv",
                   "grass_off_a_ab2", "grass_off_a_ab2_noinv", "a_ab3", "grass_off_a_ab3", "a_occ1", "b"]


def test_two_routes_with_ab_rows_share_no_tag():
    # the block 2 e mistake: floor tags without the label. with it, a and b stay apart
    doc = [route("a", ab_repeats=2), route("b", ab_repeats=2)]
    print(R.duplicates(doc))
    assert R.duplicates(doc) == [] and R.check(doc, POSES) == []


def test_a_label_that_makes_a_tag_twice_fails():
    # route "a" makes a_ab2, and a route named "a_ab2" makes the same tag
    doc = [route("a", ab_repeats=2), route("a_ab2")]
    got = R.check(doc, POSES)
    print(got)
    assert R.duplicates(doc) == ["a_ab2"] and any("a_ab2" in p and "twice" in p for p in got)


def test_a_duplicate_label_fails():
    got = R.check([route("a"), route("a")], POSES)
    print(got)
    assert any("'a' is used twice" in p for p in got)


def test_a_label_that_reads_as_a_floor_fails():
    got = R.check([route("grass_off_x")], POSES)
    print(got)
    assert any("read as a floor" in p for p in got)


def test_the_run_plan_matches_the_tags():
    # the run and the check use one plan: n = 1 has the one floor row only, n = 3 has 4 off and 3 on rows
    assert [t for _, t, _ in R.ab_plan("x", 1)] == ["grass_off_x_ab1"]
    plan = R.ab_plan("x", 3)
    print(plan)
    assert [k for k, _, _ in plan].count("off") == 4 and [k for k, _, _ in plan].count("on") == 3
    assert [inv for _, t, inv in plan if t.endswith("_noinv")] == [False, False]


def test_each_kind_of_bad_route_is_named():
    cases = {
        "missing": ({"label": "a"}, "missing poses"),
        "pose": (route(poses=["moon"]), "unknown pose 'moon'"),
        "check pose": (route(check_poses=["moon"]), "unknown pose 'moon' in check_poses"),
        "short row": (route(varieties=[["/Game/m"]]), "a variety row is"),
        "long row": (route(varieties=[["/Game/m", 1, 2, 0, {}, 9]]), "a variety row is"),
        "extras text": (route(varieties=[["/Game/m", 1, 2, 0, 9]]), "extras is an object"),
        "extras key": (route(varieties=[["/Game/m", 1, 2, 0, {"tilt": 3}]]), "extras is an object"),
        "scale order": (route(varieties=[["/Game/m", 1, 2, None, {"scale": [1.3, 0.6]}]]), "scale must be"),
        "scale zero": (route(varieties=[["/Game/m", 1, 2, None, {"scale": [0, 1]}]]), "scale must be"),
        "turn text": (route(varieties=[["/Game/m", 1, 2, None, {"random_turn": "yes"}]]), "random_turn must"),
        "null jitter no extras": (route(varieties=[["/Game/m", 1, 2, None]]), "jitter must be"),
        "text density": (route(varieties=[["/Game/m", "5", 20]]), "density must be a number over 0"),
        "zero end": (route(varieties=[["/Game/m", 5, 0]]), "end_m must be a number over 0"),
        "neg jitter": (route(varieties=[["/Game/m", 5, 20, -1]]), "jitter must be"),
        "bad cull": (route(end_cull_m=0), "end_cull_m must be"),
        "ab zero": (route(ab_repeats=0), "ab_repeats must be"),
        "ab no cost": (route(ab_repeats=2, cost=False), "needs the route's own cost row"),
        "poses text": (route(poses="eye_1p7m"), "poses must be a list"),
        "no varieties": (route(varieties=[]), "varieties must be a list"),
        "not an object": ("a", "want an object"),
    }
    for name, (r, want) in cases.items():
        got = R.check([r], POSES)
        print(name, got)
        assert any(want in p for p in got), name


def test_a_stick_row_with_extras_is_fine():
    # part h2: the sticks as their own variety, the engine's jitter, a size range and a random turn
    r = route(varieties=[["/Game/m", 5, 20], ["/Game/stick", 3.5, 20.0, None, {"scale": [0.6, 1.3],
                                                                              "random_turn": True}]])
    got = R.check([r], POSES)
    print(got)
    assert got == []


def test_a_cost_only_route_may_have_no_poses():
    # the real block 2 c to f cost routes list no poses
    assert R.check([route(poses=[], checks=False)], POSES) == []


def test_bad_shapes_and_bad_json_are_problems_not_crashes():
    assert R.check(5, POSES) and R.check({"routes": 3}, POSES) and R.check([], POSES) == ["no routes"]
    assert R.check({"floor_repeats": 0, "routes": [route()]}, POSES)
    got = R.problems("{not json", POSES)
    print(got)
    assert len(got) == 1 and got[0].startswith("not json")
    assert R.problems(json.dumps([route()]), POSES) == []
