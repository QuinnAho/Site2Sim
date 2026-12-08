"""the scatter judge, with no unreal: a 40 x 40 vertex package made by hand, worked numbers.

the grid is 1 m a cell, origin (0, 0), flat ground at z 1000 cm, so the landscape spans 39 x 39 m. layer a
is weight 1.0 on columns 0 to 19 (x 0 to 1900 cm), layer b is weight 0.5 on columns 20 to 39. read
bilinearly, a is 0.5 or more for x up to 19.5 m: 19.5 x 39 = 760.5 m2. b is 0.2 or more from x 19.4 m, which
the 4 x 4 points per cell count as 78 of 156 columns, 760.5 m2 too. fern is on a and chip on b, both at 0.01
per m2, so both budgets are 7.605. the grass class has no budget.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scatter_judge as S  # noqa: E402

CFG = {"weight_share_min": 0.99, "ground_tol_cm": 100.0, "budget_tolerance": 0.5, "budget_slack_min": 3,
       "budget_subsamples": 4,
       "repeat_tol_cm": 1.0}


def cls(name, layers, weight, density, branch="clusters_on_trees", sink=0.0):
    return {"class": name, "layers": layers, "weight": weight, "density_per_m2": density, "branch": branch,
            "sink_cm": sink}


def pkg():
    a = np.zeros((40, 40))
    a[:, :20] = 1.0
    b = np.zeros((40, 40))
    b[:, 20:] = 0.5
    build = {"scale_cm": {"x": 100.0}, "location_cm": {"x": 0.0, "y": 0.0}, "landscape": {"vertices": 40},
             "scatter": {"patch": None, "classes": [
                 cls("fern", ["a"], [0.5, 1.0], 0.01),
                 cls("chip", ["b"], [0.2, 0.8], 0.01, "edges"),
                 cls("clumps", ["a"], [0.5, 1.0], 3.0, "grass")]}}
    return {"build": build, "masks": {"a": a, "b": b}, "ground_cm": np.full((40, 40), 1000.0)}


def good_dump():
    ferns = [{"class": "fern", "x": 100.0 + 200 * i, "y": 500.0 + 300 * i, "z": 1000.0} for i in range(8)]
    chips = [{"class": "chip", "x": 2100.0 + 200 * i, "y": 500.0 + 300 * i, "z": 1000.0} for i in range(8)]
    return ferns + chips


def moved(dump, dx):
    return [{**d, "x": d["x"] + dx} for d in dump]


def test_the_budget_is_density_times_the_in_range_area():
    b = S.budgets(pkg()["build"]["scatter"], pkg()["masks"], (0.0, 0.0), 100.0, 4, (0.0, 3900.0, 0.0, 3900.0))
    print(b)
    assert b == pytest.approx({"fern": 7.605, "chip": 7.605})


def test_a_true_pass():
    ok, line = S.judge(good_dump(), pkg(), CFG, moved(good_dump(), 0.5))
    print(line)
    assert ok
    assert line == ("PASS scatter: 16 instances in 2 classes, weights ok, ground ok, counts ok, repeat ok")


def test_ferns_on_bare_ground_fail_the_weights():
    d = good_dump()
    for i in range(3):
        d[i]["x"] = 3000.0  # layer a is 0 there: 3 of 8 are out, 62.5% in
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert not ok
    assert "weights FAIL, fern: 62.5% of 8" in line
    assert "ground ok" in line


def test_one_fern_floating_fails_the_ground():
    d = good_dump()
    d[0]["z"] = 1200.0  # 2 m up
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert not ok
    assert "ground FAIL, fern: 1 of 8 are off the ground by more than 1 m, worst 2.00 m" in line


def test_a_sunk_class_gets_its_extra():
    p = pkg()
    p["build"]["scatter"]["classes"][0]["sink_cm"] = 150.0
    d = good_dump()
    d[0]["z"] = 1200.0
    ok, line = S.judge(d, p, CFG, moved(d, 0.0))
    print(line)
    assert ok


def test_too_few_ferns_fail_the_count():
    d = [x for x in good_dump() if x["class"] != "fern"] + good_dump()[:2]  # 2 ferns, budget 8, slack 4
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert not ok
    assert "counts FAIL, fern: 2 instances, budget 8 give or take 4" in line


def test_a_count_inside_the_slack_passes():
    d = [x for x in good_dump() if x["class"] != "fern"] + good_dump()[:5]  # 5 ferns, 3 off, slack 4
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert ok


def test_a_second_build_that_moved_fails_the_repeat():
    d = good_dump()
    ok, line = S.judge(d, pkg(), CFG, moved(d, 5.0))  # 5 cm
    print(line)
    assert not ok
    assert "repeat FAIL, chip: places differ by up to 5.0 cm" in line


def test_a_second_build_with_another_count_fails_the_repeat():
    d = good_dump()
    ok, line = S.judge(d, pkg(), CFG, d[:-1])
    print(line)
    assert not ok
    assert "repeat FAIL, chip: 8 instances, then 7" in line


def test_without_a_second_dump_the_repeat_is_not_run_and_not_a_pass():
    ok, line = S.judge(good_dump(), pkg(), CFG)
    print(line)
    assert not ok
    assert "weights ok, ground ok, counts ok, repeat not run" in line


def test_a_class_the_package_does_not_name_fails():
    d = good_dump() + [{"class": "mushroom", "x": 100.0, "y": 100.0, "z": 1000.0}]
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert not ok
    assert "mushroom: not a stored class" in line


def test_a_place_off_the_grid_is_out_of_every_rule():
    d = good_dump()
    d[0]["x"] = -500.0
    ok, line = S.judge(d, pkg(), CFG, moved(d, 0.0))
    print(line)
    assert not ok
    assert "weights FAIL" in line and "ground FAIL" in line


REAL = Path(__file__).resolve().parents[3] / "sites" / "hocking_hills"


def _has_scatter(folder: Path) -> bool:
    # a package processed before build.json 0.5.0 has no scatter block, so there is nothing to budget
    f = folder / "unreal" / "build.json"
    return f.exists() and "scatter" in json.loads(f.read_text(encoding="utf-8"))


@pytest.mark.skipif(not _has_scatter(REAL), reason="the example package is not built with a scatter block")
def test_the_real_packages_budget_in_its_patch():
    p = S.load_package(REAL)
    sc = p["build"]["scatter"]
    b = S.budgets(sc, p["masks"], (p["build"]["location_cm"]["x"], p["build"]["location_cm"]["y"]), 100.0, 4)
    total = sum(b.values())
    print({k: round(v) for k, v in b.items()}, round(total))
    assert 2_000 < total < 150_000


def test_plant_classes_leave_out_groups_the_grass_step_draws():
    build = {"ground_cover": {
        "groups": [{"group": "fern", "route": "pcg"}, {"group": "litter", "route": "pcg"}],
        "classes": [{"class": "lady", "group": "fern", "enabled": True, "kind": "static",
                     "density_per_m2": 0.4, "density_param": "ClutterDensity"},
                    {"class": "leaf", "group": "litter", "enabled": True, "kind": "static",
                     "density_per_m2": 1.0, "density_param": "ClutterDensity"}]}}
    assert [c["class"] for c in S.plant_classes(build)] == ["lady", "leaf"]
    assert [c["class"] for c in S.plant_classes(build, ("fern",))] == ["leaf"]
