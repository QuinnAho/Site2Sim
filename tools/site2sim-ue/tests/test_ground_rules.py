"""the ground material step's pure rules, with no unreal: finding a surface, its tile size and the plan."""
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import ground_rules as R  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

ROOT = "/Game/Fab/Megascans/Surfaces"
SUF = {"base_colour": "B", "normal": "N", "orm": "ORM", "height": "H"}


def installed(folder, sid, tier="High", tier_dir="tier_1", size="4K", suffixes=("B", "N", "ORM", "H")):
    base = f"{ROOT}/{folder}/{tier}/{sid}_{tier_dir}"
    return [f"{base}/Materials/MI_{sid}.MI_{sid}"] + [f"{base}/Textures/T_{sid}_{size}_{s}.T_{sid}_{size}_{s}"
                                                       for s in suffixes]


def find_in(assets):
    return lambda s: R.texture_paths(s["scan_id"], assets, ROOT, "High", "tier_1", "4K", SUF)


def test_a_surface_is_found_by_its_scan_id_whatever_the_folder_is_called():
    assets = installed("grass_b_oilpq0", "oilpq0") + installed("grass_a_sfklehwa", "sfklehwa")
    got = find_in(assets)({"scan_id": "oilpq0"})
    print(got)
    want = f"{ROOT}/grass_b_oilpq0/High/oilpq0_tier_1/Textures/T_oilpq0_4K_H.T_oilpq0_4K_H"
    assert got["height"] == want
    assert set(got) == set(SUF)


def test_the_mid_size_without_a_height_map_is_not_taken():
    # what step 1 found on disk: the 2K tier_2 folder has B, N and ORM and no H
    assets = installed("grass_b_oilpq0", "oilpq0", "Medium", "tier_2", "2K", ("B", "N", "ORM"))
    assert find_in(assets)({"scan_id": "oilpq0"}) is None
    assets += installed("grass_b_oilpq0", "oilpq0", "High", "tier_1", "4K", ("B", "N", "ORM"))
    assert find_in(assets)({"scan_id": "oilpq0"}) is None


def test_an_id_that_only_ends_another_id_does_not_match():
    # "pq0" is the tail of "oilpq0", but a folder ends in _<scan id>, so it must not match
    assert find_in(installed("grass_b_oilpq0", "oilpq0"))({"scan_id": "pq0"}) is None


def test_a_surface_tiles_at_its_real_size():
    # 2 m scan: one tile per 200 cm, so 1/200 uv per cm. 4 m: 1/400
    print(R.uv_per_cm(2.0), R.uv_per_cm(4.0))
    assert R.uv_per_cm(2.0) == pytest.approx(0.005)
    assert R.uv_per_cm(4.0) == pytest.approx(0.0025)
    with pytest.raises(ValueError):
        R.uv_per_cm(0)


def test_srgb_to_linear_by_hand():
    # #808080: 128/255 = 0.50196, ((0.50196 + 0.055) / 1.055) ** 2.4 = 0.21586
    r, g, b = R.linear("#808080")
    print(r)
    assert r == pytest.approx(0.21586, abs=1e-5) and r == g == b
    assert R.linear("#000000") == (0.0, 0.0, 0.0)


def surface(sid):
    return {"scan_id": sid, "title": "t", "listing": f"https://www.fab.com/listings/{sid}",
            "scan_size_m": 2.0}


def test_the_plan_keeps_layer_order_and_flat_colour_for_no_pick():
    paint = [{"name": "grass", "colour": "#8fbf4a", "surface": surface("oilpq0")},
             {"name": "rock", "colour": "#8c8c8c", "surface": None}]
    plan = R.plan_layers(paint, find_in(installed("grass_b_oilpq0", "oilpq0")))
    print([p[:2] for p in plan])
    assert [p[:2] for p in plan] == [("surface", "grass"), ("colour", "rock")]
    assert plan[1][2] == R.linear("#8c8c8c")


def test_every_missing_surface_is_named_with_its_link():
    paint = [{"name": "grass", "colour": "#8fbf4a", "surface": surface("oilpq0")},
             {"name": "gravel", "colour": "#c8b98c", "surface": surface("nothere1")},
             {"name": "asphalt", "colour": "#303030", "surface": surface("nothere2")}]
    with pytest.raises(LookupError) as e:
        R.plan_layers(paint, find_in(installed("grass_b_oilpq0", "oilpq0")))
    missing = [p["name"] for p in e.value.args[0]]
    msg = R.missing_message("gravel", paint[1]["surface"], "High", "4K")
    print(missing, msg)
    assert missing == ["gravel", "asphalt"]
    assert msg == "gravel: install https://www.fab.com/listings/nothere1 (nothere1, High 4K)"


def test_world_axes_planes_cover_each_axis_once():
    planes = R.world_axes_planes()
    normals = [n for _, _, n in planes]
    assert sorted(normals) == sorted([(True, False, False), (False, True, False), (False, False, True)])
    for _, pos, n in planes:
        # a plane samples the two axes it lies in, never the one it faces
        assert sum(pos) == 2 and not any(p and q for p, q in zip(pos, n, strict=True))


def test_the_tuning_reads_the_size_with_a_height_map_and_route_c_is_off():
    assert T.SURFACE_TEXTURES["height"] == "H"
    assert (T.SURFACE_TIER, T.SURFACE_TEXTURE_SIZE) == ("High", "4K")
    assert T.GROUND_DISPLACEMENT is False
