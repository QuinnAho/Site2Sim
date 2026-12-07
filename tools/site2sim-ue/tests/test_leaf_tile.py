"""block 3 prep: the leaf tile as the grass step's leaf litter source, pure parts only, no unreal. the recipe
is the real one (site2sim_build/gg_tile.json), every expected number worked by hand from it."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
from site2sim_build import cover_rules as C  # noqa: E402
from site2sim_build import grass_source_leaf_tile as S  # noqa: E402
from site2sim_build import grass_source_scans as SC  # noqa: E402
from site2sim_build import leaf_tile as L  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402
from site2sim_build import tuning_override as O  # noqa: E402

SHARED = "/Game/Sites/_shared"
OWN = {"variant": "", "root": SHARED, "tile_density_scale": 1.0, "tile_end_cull_scale": 1.0,
       "sticks_scale": (), "sticks_density_scale": 1.0, "pull_near_m": -1.0, "pull_far_m": -1.0,
       "pull_share": -1.0}
NEW_NAMES = ("GRASS_LEAF_LITTER_SOURCE", "LEAF_TILE_VARIANT", "LEAF_TILE_ROOT", "LEAF_TILE_DENSITY_SCALE",
             "LEAF_TILE_END_CULL_SCALE", "LEAF_STICKS_SCALE", "LEAF_STICKS_DENSITY_SCALE", "LEAF_PULL_NEAR_M",
             "LEAF_PULL_FAR_M", "LEAF_PULL_SHARE")


def test_the_default_plan_is_the_fixtures_open70_pulled_route_under_the_shared_root():
    # the fixture's route pulld_open70 (block2h2 routes_pulld.json): seeds 2, 3, 2, 3, 1, 3 at 10, 10, 10,
    # 10, 5, 5 per 100 m2 ending at 12, 14, 16, 18, 20, 20 m. open 70 has no baked twig, so seed 1 stays.
    # the sticks take open 70's density (sticks_like), 3.5, scale 0.6 to 1.3, a turn, ending at 20 m
    p = S.plan(L.raw(), OWN)
    print(json.dumps(p, indent=1))
    tile = f"{SHARED}/gg_tile/SM_gg_tile_c12opq11l4d_s"
    assert p["variant"] == "opaque_open70_pulld" and p["root"] == SHARED
    assert [(r["mesh"], r["density_per_100m2"], r["end_cull_m"]) for r in p["tiles"]] == [
        (tile + "2", 10.0, 12.0), (tile + "3", 10.0, 14.0), (tile + "2", 10.0, 16.0),
        (tile + "3", 10.0, 18.0), (tile + "1", 5.0, 20.0), (tile + "3", 5.0, 20.0)]
    assert sum(r["density_per_100m2"] for r in p["tiles"]) == 50.0
    assert p["sticks"] == [{"mesh": f"{SHARED}/gg_patch/SM_gg_wd0pcgibw_nanite_pa_opq",
                            "density_per_100m2": 3.5, "end_cull_m": 20.0, "scale": (0.6, 1.3),
                            "random_turn": True}]
    assert p["shadow"] is True and p["pull"] == {}
    assert all(f"GG_ROOT={SHARED}" in c and "GG_VARIANT=opaque_open70_pulld" in c for c in p["make"])


def test_overrides_scale_the_recipes_numbers_and_never_replace_them():
    # density 0.5: 5, 5, 5, 5, 2.5, 2.5. end cull 0.5: 6, 7, 8, 9, 10, 10 m. sticks x2: 7.0, range 0.5 to 2
    k = {**OWN, "tile_density_scale": 0.5, "tile_end_cull_scale": 0.5, "sticks_density_scale": 2.0,
         "sticks_scale": (0.5, 2.0)}
    p = S.plan(L.raw(), k)
    print(p["tiles"], p["sticks"])
    assert [r["density_per_100m2"] for r in p["tiles"]] == [5.0, 5.0, 5.0, 5.0, 2.5, 2.5]
    assert [r["end_cull_m"] for r in p["tiles"]] == [6.0, 7.0, 8.0, 9.0, 10.0, 10.0]
    assert p["sticks"][0]["density_per_100m2"] == 7.0 and p["sticks"][0]["scale"] == (0.5, 2.0)


def test_a_variant_with_a_baked_twig_swaps_that_seed_and_takes_its_sticks_like():
    # opaque_130_pulld: twig on seed 1, so the 5 per 100 m2 row at 20 m uses seed 2.
    # its sticks are like opaque_130's, 5.0
    p = S.plan(L.raw(), {**OWN, "variant": "opaque_130_pulld"})
    seeds = [r["mesh"].rsplit("_s", 1)[1] for r in p["tiles"]]
    print(seeds, p["sticks"][0]["density_per_100m2"])
    assert seeds == ["2", "3", "2", "3", "2", "3"] and p["sticks"][0]["density_per_100m2"] == 5.0


def test_the_pull_overrides_go_to_the_material_in_cm_and_are_checked():
    raw = L.raw()
    r = L.pick_variant(raw)
    # near 6 m is 600 cm, far stays the recipe's 16 m, share 0.5
    got = L.pull_overrides(raw, r, near_m=6.0, share=0.5)
    print(got)
    assert got == {"gg_pull_near_cm": 600.0, "gg_pull_k": 0.5}
    assert L.pull_overrides(raw, r) == {}
    with pytest.raises(ValueError, match="under its far"):
        L.pull_overrides(raw, r, near_m=20.0)  # over the recipe's far of 16 m
    with pytest.raises(ValueError, match="not pulled"):
        L.pull_overrides(raw, L.pick_variant(raw, "opaque_open70"), share=0.5)


def test_roots_and_rebase():
    assert L.rebase("/Game/Sites/_probe/gg_tile/SM_x", SHARED + "/") == SHARED + "/gg_tile/SM_x"
    # a fab asset is not moved
    assert L.rebase("/Game/Fab/Materials/M", SHARED) == "/Game/Fab/Materials/M"
    for bad in ("/Game/Other", "/Game/Sites/", "/Game/Sites/a/b", "/Game/Sites"):
        with pytest.raises(ValueError):
            L.check_root(bad)
        print("refused root:", bad)


def test_copy_jobs_are_block2h2s_jobs_moved_under_the_root():
    # make_jobs.py of block2h2: source is the copy without _opqd, opaque, suffix gpulld, the foliage parent
    # and the far billboard on pulled copies. the stick is an opaque copy of the _nanite_pa scan
    raw = L.raw()
    jobs = L.copy_jobs(raw, None, SHARED)
    print(json.dumps(jobs[0], indent=1), jobs[-1])
    assert len(jobs) == 10
    j = jobs[0]
    assert j["source"] == "/Game/Sites/_probe/gg_patch/SM_gg_rbtpO_VarA_nanite_pa"
    assert j["dest"] == SHARED + "/gg_patch/SM_gg_rbtpO_VarA_nanite_pa_opqd" and j["opaque"] is True
    t = j["params"]["tint_parent"]
    assert j["params"]["suffix"] == "gpulld" and t["from"] == "/Game/Fab/Materials/Standard/M_MS_Foliage"
    assert t["copy"] == SHARED + "/gg_patch/M_gg_Foliage_gpulld"
    assert t["also"] == [{"from": "/Game/Fab/Materials/Standard/M_MS_Billboard",
                          "copy": SHARED + "/gg_patch/M_gg_Billboard_gpulld"}]
    assert t["pull"]["k"] == 1.0 and t["pull"]["by_distance"]["near_m"] == 8.0
    assert jobs[-1] == {"source": "/Game/Sites/_probe/gg_patch/SM_gg_wd0pcgibw_nanite_pa",
                        "dest": SHARED + "/gg_patch/SM_gg_wd0pcgibw_nanite_pa_opq", "shape": "PRESERVE_AREA",
                        "opaque": True}


def test_the_source_pick_and_a_typo():
    assert C.grass_source("leaf_litter", "leaf_litter", "leaf_tile") == "leaf_tile"
    assert C.grass_source("leaf_litter", "leaf_litter", "scans") == "scans"
    assert C.grass_source("lawn", "leaf_litter", "leaf_tile") == "scans"
    with pytest.raises(ValueError):
        C.grass_source("leaf_litter", "leaf_litter", "leaf_tiles")


def test_with_the_scans_picked_the_leaf_litter_plan_is_as_before():
    # the real fixture package's leaf litter rows, three meshes a class, GrassDensity 1, CullScale 1.
    # before the change, step_grass planned cover_rules.variety per class. by hand: 1.0 * 100 / 3 = 33.33 and
    # 2.0 * 100 / 3 = 66.67 per 100 m2, cull 30 to 40 m is 3000 to 4000 cm, scale 0.8 to 1.2
    build = json.loads((REPO / "fixtures/sites/hocking_hills_gorge/expected/unreal/build.json").read_text(
        encoding="utf-8"))
    gc, params = build["ground_cover"], build["scatter"]["parameters"]
    numbers = {"wpo_disable_cm": T.GRASS_WPO_DISABLE_CM, "dynamic_shadow": T.GRASS_DYNAMIC_SHADOW}
    wanted = C.grass_groups_wanted(T.GRASS_GROUPS, True, T.GRASS_LEAF_LITTER_GROUP)
    (g, rows), = [(g, rows) for g, rows in C.groups(gc, C.GRASS_ROUTE) if g["group"] == "leaf_litter"]
    assert "leaf_litter" in wanted
    assert C.grass_source(g["group"], T.GRASS_LEAF_LITTER_GROUP, "scans") == "scans"
    paths = {c["class"]: [f"/Game/Fab/{c['scan_id']}_{i}" for i in range(3)] for c in rows}
    planned, missing = SC.plan(rows, paths, params, numbers)
    got = [(c["class"], round(p["density_per_100m2"], 2), p["cull_cm"], p["scale"]) for c, p, _ in planned]
    print(got)
    assert missing == []
    assert got == [("litter_leaves", 33.33, (3000, 4000), (0.8, 1.2)),
                   ("litter_leaves_b", 66.67, (3000, 4000), (0.8, 1.2)),
                   ("litter_leaves_c", 66.67, (3000, 4000), (0.8, 1.2))]
    assert all(p["wpo_disable_cm"] == 2000 and p["dynamic_shadow"] is False for _, p, _ in planned)
    # a class with no mesh is reported, as before
    planned, missing = SC.plan(rows, {}, params, numbers)
    assert planned == [] and len(missing) == 3 and missing[0].startswith("litter_leaves: install https://")


def test_the_defaults_change_nothing():
    assert T.SCATTER_GRASS is False and T.GRASS_LEAF_LITTER is False and T.GROUND_LAYER_CALIBRATE is False
    assert T.GROUND_ALBEDO_CALIBRATE is False
    # the table takes the measured lift (gg_lift.json oak_litter_measured)
    lift = json.loads((REPO / "tools/site2sim-ue/probes/gg_lift.json").read_text(encoding="utf-8"))
    oak = lift["forest_floor"]["oak_litter_measured"]
    print(oak)
    assert T.LAYER_ALBEDO_TARGET["forest_floor"] == oak["value"] == 0.154


def test_every_new_name_is_settable_for_one_build(monkeypatch):
    sets = {"GRASS_LEAF_LITTER_SOURCE": "scans", "LEAF_TILE_VARIANT": "opaque_open70",
            "LEAF_TILE_ROOT": "/Game/Sites/_probe", "LEAF_TILE_DENSITY_SCALE": 2,
            "LEAF_TILE_END_CULL_SCALE": 1.5,
            "LEAF_STICKS_SCALE": [0.5, 1.5], "LEAF_STICKS_DENSITY_SCALE": 0.0, "LEAF_PULL_NEAR_M": 6,
            "LEAF_PULL_FAR_M": 20.0, "LEAF_PULL_SHARE": 0.5}
    assert set(sets) == set(NEW_NAMES)
    for name in NEW_NAMES:
        monkeypatch.setattr(T, name, getattr(T, name))  # put each back after the test
    done = O.apply(T, O.parse(json.dumps(sets)))
    print(done)
    assert set(done) == set(NEW_NAMES) and T.LEAF_STICKS_SCALE == (0.5, 1.5)
    # and the knobs a build reads follow them
    k = S.knobs(T)
    assert k["variant"] == "opaque_open70" and k["sticks_scale"] == (0.5, 1.5) and k["pull_share"] == 0.5
    with pytest.raises(ValueError):
        O.apply(T, {"LEAF_TILE_VARIANT": 3})
