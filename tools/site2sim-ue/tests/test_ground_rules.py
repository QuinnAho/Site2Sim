"""the ground material step's pure rules, with no unreal: finding a surface, its tile size and the plan."""
import json
import math
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import ground_rules as R  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

ROOT = "/Game/Fab/Megascans/Surfaces"
RULES = Path(__file__).resolve().parents[3] / "pipeline" / "src" / "site2sim" / "rules" / "land_use.json"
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


# lane gp step 2, S1. the mask rule: no part may give a layer ground where its weight is 0, or take ground
# where it is 1. worked by hand first, then swept over a grid
GRID = [i / 20 for i in range(21)]


def test_height_blend_by_hand():
    # w 0: lerp(-1, 1, 0) + 1 = 0, clamped up to 0.0001. w 1, h 0: 1. w 0.5, h 0.3: 0.3
    print(R.height_blend_alpha(0, 1), R.height_blend_alpha(1, 0), R.height_blend_alpha(0.5, 0.3))
    assert R.height_blend_alpha(0, 1) == 0.0001
    assert R.height_blend_alpha(1, 0) == 1.0
    assert R.height_blend_alpha(0.5, 0.3) == pytest.approx(0.3)


def test_contrast_by_hand_and_it_stays_a_height():
    # c 2: lerp(-2, 3, h). h 0.5 -> 0.5, h 0.6 -> 1.0, h 0.3 -> -0.5 -> 0
    print(R.contrast(0.5, 2), R.contrast(0.6, 2), R.contrast(0.3, 2))
    assert R.contrast(0.5, 2) == pytest.approx(0.5)
    assert R.contrast(0.6, 2) == pytest.approx(1.0)
    assert R.contrast(0.3, 2) == 0.0
    assert all(0.0 <= R.contrast(h, T.HEIGHT_CONTRAST) <= 1.0 for h in GRID)


def test_the_noisy_band_is_zero_at_the_ends_and_by_hand_in_the_middle():
    # w 0.5, n 1, k 0.5: 2 * 0.5 * 0.5 * 4 * 0.25 = 0.5
    print(R.band_height_offset(0.5, 1.0, 0.5))
    assert R.band_height_offset(0.5, 1.0, 0.5) == pytest.approx(0.5)
    for n in GRID:
        assert R.band_height_offset(0.0, n, T.BAND_K) == 0.0
        assert R.band_height_offset(1.0, n, T.BAND_K) == 0.0


def test_the_mask_rule_holds_with_contrast_and_band_on():
    # a layer at weight 0 stays at the floor, a layer at weight 1 stays at 1, for every height and noise
    worst0, worst1 = 0.0, 1.0
    for h in GRID:
        for n in GRID:
            hc = R.biased(R.contrast(h, T.HEIGHT_CONTRAST), max(T.HEIGHT_BIAS.values()))
            a0 = R.height_blend_alpha(0.0, hc + R.band_height_offset(0.0, n, T.BAND_K))
            a1 = R.height_blend_alpha(1.0, hc + R.band_height_offset(1.0, n, T.BAND_K))
            worst0, worst1 = max(worst0, a0), min(worst1, a1)
    print("highest alpha at w 0", worst0, "lowest at w 1", worst1)
    assert worst0 == 0.0001
    assert worst1 == 1.0


def test_noise_on_the_height_without_the_band_shape_breaks_the_rule():
    # the research's warning, as a true fail: h 0.9 plus 0.3 of plain noise gives a w 0 layer ground
    a = R.height_blend_alpha(0.0, 0.9 + 0.3)
    print(a)
    assert a > 0.0001


def test_macro_factor_and_distance_fade_by_hand():
    print(R.range_factor(0.5, (0.8, 1.2)), R.distance_fade(85, (20, 150)))
    assert R.range_factor(0.0, (0.8, 1.2)) == pytest.approx(0.8)
    assert R.range_factor(0.5, (0.8, 1.2)) == pytest.approx(1.0)
    assert R.distance_fade(10, (20, 150)) == 0.0
    assert R.distance_fade(85, (20, 150)) == pytest.approx(0.5)
    assert R.distance_fade(400, (20, 150)) == 1.0
    with pytest.raises(ValueError):
        R.distance_fade(1, (50, 50))


def test_anti_tile_offsets_differ_from_step_to_step():
    offs = [R.anti_tile_offset(i) for i in range(int(T.ANTI_TILE_STEPS) + 1)]
    print(offs)
    assert offs[0] == (0.0, 0.0)
    assert len({(round(a, 3), round(b, 3)) for a, b in offs}) == len(offs)


def test_vertex_uv_puts_each_vertex_on_its_pixel_centre():
    # the real site: corner -100800 cm, 100 cm per vertex, 2017 vertices
    (mx, ax), (my, ay) = R.vertex_uv({"x": -100800.0, "y": -100800.0}, {"x": 100.0, "y": 100.0}, (2017, 2017))
    first, last = -100800.0 * mx + ax, (-100800.0 + 2016 * 100.0) * mx + ax
    print(first, last, 0.5 / 2017, 2016.5 / 2017)
    assert first == pytest.approx(0.5 / 2017)
    assert last == pytest.approx(2016.5 / 2017)
    assert (-100800.0 + 1008 * 100) * my + ay == pytest.approx(1008.5 / 2017)
    with pytest.raises(ValueError):
        R.vertex_uv({"x": 0, "y": 0}, {"x": 0, "y": 100}, (10, 10))


def test_slope_mask_terms_match_the_slope_at_the_ramp_ends():
    a, b = R.slope_mask_terms(40.0, 10.0)
    for deg, want in ((30, 0.0), (40, 0.0), (50, 1.0), (70, 1.0)):
        nz = math.cos(math.radians(deg))
        got = R.saturate(nz * a + b)
        print(deg, got, R.slope_mask(nz, 40.0, 10.0))
        assert got == pytest.approx(want, abs=1e-9)
        assert R.slope_mask(nz, 40.0, 10.0) == pytest.approx(want, abs=1e-9)


def test_channel_and_sampler_rules():
    assert R.channel_mask("G") == (False, True, False)
    with pytest.raises(ValueError):
        R.channel_mask("A")
    assert R.sampler_kind("TC_Grayscale", False) == "SAMPLERTYPE_LINEAR_GRAYSCALE"
    assert R.sampler_kind("TC_DEFAULT", True) == "SAMPLERTYPE_COLOR"
    assert R.sampler_kind("TC_MASKS", False) == "SAMPLERTYPE_MASKS"
    assert R.sampler_kind("TC_DEFAULT", False) == "SAMPLERTYPE_LINEAR_COLOR"


def test_every_s1_switch_is_a_bool_and_the_layers_are_real_names():
    for s in ("GROUND_MACRO", "GROUND_DISTANCE_BLEND", "GROUND_HEIGHT_CONTRAST", "GROUND_NOISY_BAND",
              "GROUND_ANTI_TILE", "GROUND_PARALLAX", "GROUND_RENORMALISE", "GROUND_WET",
              "GROUND_MOSS"):
        assert isinstance(getattr(T, s), bool), s
    assert set(T.ANTI_TILE_LAYERS) <= {"forest_floor", "grass", "bare_soil", "rock", "gravel", "asphalt",
                                       "water_bed"}


def test_wet_factors_by_hand_from_lagarde():
    # porosity 1, fully wet: factor 0.2, albedo 0.2, roughness lerp(1, 0.2, 0.5) = 0.6
    a, r = R.wet_factors(1.0, 1.0, 0.2, 1.0)
    print(a, r)
    assert a == pytest.approx(0.2)
    assert r == pytest.approx(0.6)
    # dry is untouched whatever the porosity
    assert R.wet_factors(0.0, 0.7, 0.2, 1.0) == (1.0, 1.0)
    # porosity 0.5 at score 0.5 and level max 0.6: factor 0.6, level 0.3, albedo 0.88, roughness 0.94
    a, r = R.wet_factors(0.5, 0.5, 0.2, 0.6)
    print(a, r)
    assert a == pytest.approx(0.88)
    assert r == pytest.approx(0.94)


def test_every_layer_has_a_porosity_in_range():
    for name in ("forest_floor", "grass", "bare_soil", "rock", "gravel", "asphalt", "water_bed", "other"):
        p = R.porosity(name, T.WET_POROSITY, T.WET_POROSITY_DEFAULT)
        assert 0.0 <= p <= 1.0
    with pytest.raises(ValueError):
        R.porosity("x", {"x": 1.5}, 0.5)


class Sw:
    """a stand-in tuning with every switch off."""
    NOISE_TEXTURE = T.NOISE_TEXTURE
    WET_TEXTURE_NAME = T.WET_TEXTURE_NAME
    GROUND_MACRO = GROUND_NOISY_BAND = GROUND_ANTI_TILE = GROUND_MOSS = GROUND_WET = False


def test_extra_textures_follow_the_switches():
    off = Sw()
    print(R.extra_textures(off))
    assert R.extra_textures(off) == []
    on = Sw()
    on.GROUND_MOSS, on.GROUND_WET = True, True
    print(R.extra_textures(on))
    assert R.extra_textures(on) == ["T_Default_MacroVariation", "T_s2s_wet"]


def test_noise_terms_put_the_mean_in_the_middle_by_hand():
    # mean 0.489, spread 0.06, 2 sigmas: mul 1 / 0.24 = 4.1667, the mean lands on 0.5, +2 spreads on 1
    mul, add = R.noise_terms(0.489, 0.06, 2.0)
    print(mul, add)
    assert mul == pytest.approx(4.16667, rel=1e-4)
    assert 0.489 * mul + add == pytest.approx(0.5)
    assert (0.489 + 0.12) * mul + add == pytest.approx(1.0)
    for mip in (T.MACRO_MIPS + (T.BAND_MIP, T.ANTI_TILE_MIP, T.MOSS_MIP, T.MACRO_HUE_MIP)):
        assert mip in T.NOISE_STATS, mip


def test_parallax_ratio_is_the_scans_relief_over_its_size():
    # 4 cm over a 4 m leaf scan is 0.01 of a tile, over a 1 m grass scan 0.04
    print(R.parallax_ratio(4.0, 4.0), R.parallax_ratio(4.0, 1.0))
    assert R.parallax_ratio(4.0, 4.0) == pytest.approx(0.01)
    assert R.parallax_ratio(4.0, 1.0) == pytest.approx(0.04)


def test_wet_level_keeps_ground_under_the_dry_line_dry():
    # dry below 0.4: a score of 0.3 gives 0, 0.7 gives 0.5, 1 gives the max
    print(R.wet_level(0.3, 0.4, 1.0), R.wet_level(0.7, 0.4, 1.0), R.wet_level(1.0, 0.4, 0.8))
    assert R.wet_level(0.3, 0.4, 1.0) == 0.0
    assert R.wet_level(0.7, 0.4, 1.0) == pytest.approx(0.5)
    assert R.wet_level(1.0, 0.4, 0.8) == pytest.approx(0.8)
    assert 0.0 <= T.WET_DRY_BELOW < 1.0


def test_the_black_spot_and_its_fix_by_hand():
    # two layers at w 0.5, both contrasted heights 0.1: each share is 0.1, the sum 0.2, so a white pair of
    # colours (1, 1) comes out 0.2, a dark spot. renormalised, it is 1
    out, total = R.blended([1.0, 1.0], [0.5, 0.5], [0.1, 0.1])
    fixed = R.renormalised_alpha([1.0, 1.0], [0.5, 0.5], [0.1, 0.1], T.RENORMALISE_FLOOR)
    print(out, total, fixed)
    assert out == pytest.approx(0.2)
    assert fixed == pytest.approx(1.0)
    # where the shares add past 1 the engine already normalised, and the fix changes nothing
    a, _ = R.blended([0.2, 0.8], [0.5, 0.5], [0.9, 0.9])
    assert R.renormalised_alpha([0.2, 0.8], [0.5, 0.5], [0.9, 0.9], T.RENORMALISE_FLOOR) == pytest.approx(a)
    # and a layer at weight 0 still adds nothing: its share stays at the engine's 0.0001 floor
    b, _ = R.blended([1.0, 0.0], [1.0, 0.0], [0.0, 1.0])
    print(b)
    assert b == pytest.approx(1.0 / 1.0001)


def test_a_surface_whose_files_say_4k_in_lower_case_is_found():
    # the dirt trail scan xlpnffacc names its files T_xlpnffacc_4k_B and so on
    assets = [p.replace("_4K_", "_4k_") for p in installed("forest_dirt_xlpnffacc", "xlpnffacc")]
    got = find_in(assets)({"scan_id": "xlpnffacc"})
    print(got)
    assert got is not None and got["height"].endswith("T_xlpnffacc_4k_H.T_xlpnffacc_4k_H")


def test_albedo_gain_by_hand_and_every_layer_has_a_target():
    # the soil scan measured 0.058, bare soil 0.17: about 2.93
    g = R.albedo_gain("bare_soil", "sgekddoa", {"sgekddoa": 0.058}, {"bare_soil": 0.17})
    print(g)
    assert g == pytest.approx(2.931, abs=1e-3)
    assert R.albedo_gain("rock", "nope", T.SCAN_ALBEDO_MEASURED, T.LAYER_ALBEDO_TARGET) is None
    with pytest.raises(ValueError):
        R.albedo_gain("a", "s", {"s": 0.1}, {"a": 1.5})
    rules = json.loads(RULES.read_text(encoding="utf-8"))["ground_material"]["layers"]
    for layer, row in rules.items():
        g = R.albedo_gain(layer, row["scan_id"], T.SCAN_ALBEDO_MEASURED, T.LAYER_ALBEDO_TARGET)
        print(layer, row["scan_id"], g)
        assert g is not None, layer


def test_the_calibration_switch_carries_the_sunny_16_exposure():
    print(T.LIGHT_PRESET, T.LIGHT_PRESETS[T.LIGHT_PRESET]["exposure"]["ev100"])
    assert T.LIGHT_PRESETS["clear_day"]["exposure"]["ev100"] == 12.5
    assert T.LIGHT_PRESETS["clear_day_sunny16"]["exposure"]["ev100"] == 15.0
    assert T.LIGHT_PRESET == ("clear_day_sunny16" if T.GROUND_ALBEDO_CALIBRATE else "clear_day")
    assert T.LIGHT_PRESETS[T.LIGHT_PRESET]["exposure"]["ev100"] in (12.5, 15.0)


CAL = (T.LAYER_CALIBRATION, T.SCAN_ALBEDO_MEASURED, T.SCAN_MEAN_RGB)


def test_grass_calibration_by_hand():
    steps = R.layer_calibration("grass", "oilpq0", *CAL, False)
    print(steps)
    # gain 0.05 / 0.102 = 0.49020. contrast 1 is no node
    assert steps["brightness"] == pytest.approx(0.49020, abs=1e-4) and steps["contrast"] is None
    out = R.calibrate_colour(T.SCAN_MEAN_RGB["oilpq0"], steps)
    print(out)
    # the scan mean (0.086, 0.1172, 0.0247) has Y 0.103889. 0.84 of the way from grey: R 0.088862, G 0.115070,
    # B 0.037371, times 0.4902: 0.043561, 0.056407, 0.018319. the luminance is 0.103889 * 0.4902 = 0.050926
    assert out == pytest.approx((0.043561, 0.056407, 0.018319), abs=2e-6)
    y = 0.2126729 * out[0] + 0.7151522 * out[1] + 0.072175 * out[2]
    assert y == pytest.approx(0.050926, abs=2e-6)


def test_albedo_switch_takes_the_brightness_and_keeps_the_rest():
    steps = R.layer_calibration("grass", "oilpq0", *CAL, True)
    assert steps["brightness"] is None and steps["saturation"] == pytest.approx(0.84)
    assert R.layer_calibration("rock", "wgoradh", *CAL, False) is None


def test_contrast_scale_pivots_on_the_mean_and_neutral_values_change_nothing():
    table = {"x": {"contrast_scale": 0.5}}
    steps = R.layer_calibration("x", "s", table, {}, {"s": (0.1, 0.1, 0.1)}, False)
    # (0.2 - 0.1) * 0.5 + 0.1 = 0.15 and (0.04 - 0.1) * 0.5 + 0.1 = 0.07
    assert R.calibrate_colour((0.2, 0.04, 0.1), steps) == pytest.approx((0.15, 0.07, 0.1))
    neutral = R.layer_calibration("x", "s", {"x": {}}, {}, {"s": (0.1, 0.1, 0.1)}, False)
    assert R.calibrate_colour((0.2, 0.04, 0.1), neutral) == pytest.approx((0.2, 0.04, 0.1))


def test_a_bad_calibration_row_fails_loudly():
    with pytest.raises(ValueError):
        R.layer_calibration("x", "s", {"x": {"brightness_target": 1.5}}, {"s": 0.1}, {}, False)
    with pytest.raises(ValueError):
        R.layer_calibration("x", "s", {"x": {"saturation_scale": -1}}, {}, {}, False)


def test_layer_calibration_ships_off_and_off_is_the_old_material():
    # never run in Unreal, so it stays off until framed and seen. off must mean no steps and no nodes
    assert T.GROUND_LAYER_CALIBRATE is False
    src = (PLUGIN / "site2sim_build" / "step_ground_material.py").read_text(encoding="utf-8")
    assert 'if T.GROUND_LAYER_CALIBRATE and kind == "surface" else None' in src
    # the step only builds nodes when it gets steps, so off leaves the scan colour as it was
    assert "if steps is not None:" in src
