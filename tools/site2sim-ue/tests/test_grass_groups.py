"""any ground cover group in the grass step's list, on the hocking hills fixture's real rows. no unreal.
numbers worked by hand in the comments."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
from site2sim_build import cover_rules as C  # noqa: E402
from site2sim_build import grass_source_scans as S  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

GC = json.loads((ROOT / "fixtures" / "sites" / "hocking_hills_gorge" / "expected" / "unreal"
                 / "build.json").read_text(encoding="utf-8"))["ground_cover"]
NUM = {"wpo_disable_cm": 2000, "dynamic_shadow": False}


def varieties(wanted, params=None, meshes=1):
    """the scans source's plan for each group of the grass plan: {class: variety plan}."""
    plan, skipped = C.grass_plan(GC, wanted, T.GRASS_GROUPS_OPTIONAL)
    out = {}
    for _, rows in plan:
        planned, missing = S.plan(rows, {c["class"]: ["m"] * meshes for c in rows}, params or {}, NUM)
        assert missing == []
        out.update({c["class"]: p for c, p, _ in planned})
    return out, skipped


def test_default_plan_is_todays():
    # today: the grass_type groups among the defaults, in build.json's order
    today = [(g, rows) for g, rows in C.groups(GC, C.GRASS_ROUTE) if g["group"] in ("lawn", "rough_grass")]
    plan, skipped = C.grass_plan(GC, T.GRASS_GROUPS, T.GRASS_GROUPS_OPTIONAL)
    print([g["group"] for g, _ in plan])
    assert plan == today and skipped == 0
    assert [g["group"] for g, _ in plan] == ["lawn", "rough_grass"]
    assert [c["class"] for c in plan[0][1]] == ["grass_clumps"]


def test_floor_fern_gives_two_varieties():
    # lady_fern 0.4 per m2 x 100 = 40 per 100 m2, glade_fern 0.3 x 100 = 30. one mesh each, knob 1.0.
    # both sit on the ground_plants branch and the pcg route, and are drawn as grass all the same
    v, skipped = varieties(("floor_fern",))
    print({k: x["density_per_100m2"] for k, x in v.items()})
    assert sorted(v) == ["glade_fern", "lady_fern"] and skipped == 0
    assert v["lady_fern"]["density_per_100m2"] == pytest.approx(40.0)
    assert v["glade_fern"]["density_per_100m2"] == pytest.approx(30.0)
    # cull 100 to 200 m is 10000 to 20000 cm, scale and slope stay the row's
    assert v["lady_fern"]["cull_cm"] == (10000, 20000) or list(v["lady_fern"]["cull_cm"]) == [10000, 20000]
    assert v["glade_fern"]["scale"] == (0.7, 1.1)


def test_a_plant_knob_scales_a_ground_plants_class():
    # ClutterDensity 0.5: lady fern 0.4 x 100 x 0.5 = 20 per 100 m2, over 2 meshes 10 each
    v, _ = varieties(("floor_fern",), {"ClutterDensity": 0.5}, meshes=2)
    assert v["lady_fern"]["density_per_100m2"] == pytest.approx(10.0)


def test_floor_forb_gives_wood_sorrel_and_skips_the_megaplant():
    # wood_sorrel 2.0 x 100 = 200 per 100 m2. wood_anemone is megaplant, skipped, counted 1
    # (violet_wood_sorrel is disabled, so it is not counted or drawn)
    v, skipped = varieties(("floor_forb",))
    print(list(v), skipped)
    assert list(v) == ["wood_sorrel"] and skipped == 1
    assert v["wood_sorrel"]["density_per_100m2"] == pytest.approx(200.0)


def test_unknown_group_raises_with_the_known_names():
    with pytest.raises(ValueError, match="group floor_ferns in the package, known lawn, rough_grass"):
        C.grass_plan(GC, ("lawn", "floor_ferns"), T.GRASS_GROUPS_OPTIONAL)


def test_a_missing_default_name_is_tolerated_but_any_other_is_not():
    gc = {"groups": [g for g in GC["groups"] if g["group"] != "rough_grass"], "classes": GC["classes"]}
    plan, _ = C.grass_plan(gc, ("lawn", "rough_grass"), T.GRASS_GROUPS_OPTIONAL)
    assert [g["group"] for g, _ in plan] == ["lawn"]
    with pytest.raises(ValueError, match="rough_grass"):
        C.grass_plan(gc, ("lawn", "rough_grass"), ())


def stored(wanted, grass_on):
    return [g["group"] for g, _ in C.plant_groups(GC, wanted, grass_on)]


def test_plants_skip_a_group_the_grass_step_draws():
    both = stored(("lawn", "floor_fern"), True)
    print(both)
    assert "floor_fern" not in both and "litter" in both
    # the grass step off draws nothing, so the plant branch keeps every pcg group
    assert "floor_fern" in stored(("lawn", "floor_fern"), False)
    # the defaults name no pcg group, so the plant branch is today's
    every = [g["group"] for g, _ in C.groups(GC, C.PCG_ROUTE)]
    assert stored(T.GRASS_GROUPS, True) == stored((), False) == every
