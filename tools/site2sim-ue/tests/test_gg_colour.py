"""the tile's colour against its surface: region maths, Lab stats and the tint step. no unreal.
expected values worked by hand in each test's comment."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_colour as C  # noqa: E402


def test_one_pixel_looking_30_down_meets_the_ground_at_twice_the_height():
    # the ray along the view: 100 cm up, 30 degrees down, so 100 / sin 30 = 200 cm
    d = C.ground_distance(100.0, -30.0, 90.0, 1, 1)
    print("distance", d)
    assert d.shape == (1, 1)
    assert d[0, 0] == pytest.approx(200.0)


def test_straight_down_corners_are_root_one_and_a_half_times_the_height():
    # 90 degree fov, 2 x 2: pixel centres at half the tangent, so the ray is (0.5, 0.5, -1), length root 1.5
    d = C.ground_distance(100.0, -90.0, 90.0, 2, 2)
    print(d)
    assert np.allclose(d, 100.0 * math.sqrt(1.5))


def test_a_level_view_never_meets_the_ground():
    d = C.ground_distance(100.0, 0.0, 90.0, 1, 1)
    print(d)
    assert np.isinf(d[0, 0])


def test_the_check_pose_rows_get_nearer_downwards():
    # the fixture's check pose: 364 cm up, 20 degrees down, 1280 x 768. the centre ray meets at 1064 cm
    d = C.ground_distance(1000 * math.tan(math.radians(20)), -20.0, 90.0, 1280, 768)
    col = d[:, 640]
    print("bottom", col[-1], "centre", col[384], "top", col[0])
    assert col[-1] < col[384] < col[200]
    assert col[384] == pytest.approx(1000 / math.cos(math.radians(20)), rel=0.01)
    assert np.isinf(col[0])


def test_band_keeps_the_range():
    d = np.array([[100.0, 400.0], [1000.0, np.inf]])
    print(C.band(d, 300, 1000))
    assert C.band(d, 300, 1000).tolist() == [[False, True], [True, False]]


def test_lab_pixels_match_the_asset_kits_conversion():
    rgb = np.array([[1.0, 1.0, 1.0], [0.2, 0.1, 0.05]])
    labs = C.lab_pixels(rgb)
    print(labs)
    assert labs[0] == pytest.approx([100.0, 0.0, 0.0], abs=0.01)
    assert labs[1] == pytest.approx(C.fkmeasure.linear_rgb_to_lab(rgb[1]))


def test_stats_of_half_black_half_white():
    # pixel labs are L 0 and L 100, so their mean is L 50 and each sits 50 away: spread 50. the mean colour
    # is taken in linear light: 0.5 grey is L 116 * 0.5 ** (1/3) - 16 = 76.07
    img = np.zeros((2, 2, 3))
    img[0] = 1.0
    s = C.stats(img, np.ones((2, 2), bool))
    print(s)
    assert s["n"] == 4
    assert s["rgb"] == pytest.approx([0.5, 0.5, 0.5])
    assert s["lab"][0] == pytest.approx(76.07, abs=0.01)
    assert s["spread"] == pytest.approx(50.0, abs=0.01)


def test_stats_of_one_colour_has_no_spread_and_no_gap():
    img = np.full((3, 3, 3), [0.2, 0.1, 0.05])
    s = C.stats(img, np.ones((3, 3), bool))
    print(s)
    assert s["spread"] == pytest.approx(0.0, abs=1e-6)
    assert C.gap(s, s) == 0.0


def test_stats_refuse_an_empty_region():
    with pytest.raises(ValueError):
        C.stats(np.zeros((2, 2, 3)), np.zeros((2, 2), bool))


def test_cover_counts_the_pixels_that_moved_inside_the_region():
    # 4 pixels in the region, 1 changed from dark brown to leaf yellow, 1 nudged by 1e-4 (under tol): 1 / 4
    bare = np.full((2, 3, 3), [0.03, 0.02, 0.01])
    rgb = bare.copy()
    rgb[0, 0] = [0.17, 0.13, 0.06]
    rgb[0, 1] += 1e-4
    rgb[1, 2] = [0.9, 0.9, 0.9]  # outside the region, not counted
    mask = np.array([[True, True, True], [True, False, False]])
    got = C.cover(rgb, bare, mask)
    print("cover", got)
    assert got == 0.25


def test_cover_of_the_bare_surface_is_zero_and_an_empty_region_is_refused():
    bare = np.random.default_rng(1).random((4, 4, 3))
    assert C.cover(bare, bare, np.ones((4, 4), bool)) == 0.0
    with pytest.raises(ValueError):
        C.cover(bare, bare, np.zeros((4, 4), bool))


def test_gap_of_two_greys_is_their_lightness_step():
    # two greys: CIEDE2000 is dL over SL. L 50 and 60, Lbar 55: SL = 1 + 0.015 * 25 / sqrt(20 + 25) = 1.0559
    a, b = {"lab": [50.0, 0.0, 0.0]}, {"lab": [60.0, 0.0, 0.0]}
    print(C.gap(a, b))
    assert C.gap(a, b) == pytest.approx(10 / 1.0559, abs=0.01)


def test_first_tint_step_scales():
    # 0.5 measured 0.2, want 0.1: 0.5 * 0.1 / 0.2 = 0.25 on every channel
    got = C.next_tint([([0.5] * 3, [0.2] * 3)], [0.1] * 3)
    print(got)
    assert got == [0.25] * 3


def test_second_step_follows_the_secant():
    # (0.5, 0.3) then (0.25, 0.2): slope 0.4, want 0.15, so 0.25 + (0.15 - 0.2) / 0.4 = 0.125
    got = C.next_tint([([0.5] * 3, [0.3] * 3), ([0.25] * 3, [0.2] * 3)], [0.15] * 3)
    print(got)
    assert got == [0.125] * 3


def test_a_backward_secant_falls_back_to_scaling():
    # (0.5, 0.2) then (0.25, 0.3) slopes the wrong way, so 0.25 * 0.15 / 0.3 = 0.125
    got = C.next_tint([([0.5] * 3, [0.2] * 3), ([0.25] * 3, [0.3] * 3)], [0.15] * 3)
    print(got)
    assert got == [0.125] * 3


def test_tint_is_clamped():
    got = C.next_tint([([0.5] * 3, [0.01] * 3)], [1.0] * 3, hi=2.0)
    print(got)
    assert got == [2.0] * 3


def test_read_capture_round_trip(tmp_path):
    a = np.arange(2 * 3 * 3, dtype=np.float32).reshape(2, 3, 3)
    p = tmp_path / "c.f32"
    a.tofile(p)
    got = C.read_capture(p, 3, 2)
    print(got.shape)
    assert np.array_equal(got, a)


def test_tint_rule_is_the_ratio_of_the_means():
    # neutral 0.5, surface 0.1, tile 0.2: 0.5 * 0.1 / 0.2 = 0.25; second channel 0.5 * 0.3 / 0.15 = 1.0
    got = C.tint_rule(0.5, [0.1, 0.3, 0.05], [0.2, 0.15, 0.05])
    print(got)
    assert got == [0.25, 1.0, 0.5]


def test_to_srgb8_ends_and_middle():
    # 0.5 linear is sRGB 0.7354, so 188 of 255
    got = C.to_srgb8(np.array([0.0, 1.0, 0.5, 2.0]))
    print(got)
    assert got.tolist() == [0, 255, 188, 255]


def test_luminance_of_white_and_grey():
    white = np.full((2, 2, 3), 255, np.uint8)
    grey = np.full((2, 2, 3), 188, np.uint8)
    print(C.luminance(white), C.luminance(grey))
    assert C.luminance(white) == pytest.approx(1.0)
    assert C.luminance(grey) == pytest.approx(0.5, abs=0.003)


def test_ev_step_one_stop_per_doubling():
    # a frame twice as bright as wanted at ev 3 wants ev 4
    print(C.ev_step(3.0, 0.4, 0.2), C.ev_step(3.0, 0.1, 0.2))
    assert C.ev_step(3.0, 0.4, 0.2) == 4.0
    assert C.ev_step(3.0, 0.1, 0.2) == 2.0


def test_ev_step_held_to_max_stops():
    # a near black frame asks for 8.6 stops brighter, held to 1.5: ev 3 goes to 1.5
    print(C.ev_step(3.0, 0.00045, 0.18, 1.5))
    assert C.ev_step(3.0, 0.00045, 0.18, 1.5) == 1.5
    assert C.ev_step(3.0, 0.0, 0.18, 1.5) == 1.5


def grey_row(*vals):
    return np.array([[[v, v, v] for v in vals]], dtype=np.uint8)


def test_sky_ratio_reads_only_the_top_rows():
    # 10 rows, share 0.2 is the top 2. before reads 100 there, after 110, the rest differs and is ignored
    before = np.zeros((10, 1, 3))
    after = np.zeros((10, 1, 3))
    before[:2], after[:2] = 100, 110
    before[2:], after[2:] = 50, 5
    print(C.sky_ratio(before, after, 0.2))
    assert C.sky_ratio(before, after, 0.2) == 1.1


def test_a_held_pair_passes_and_an_unheld_one_fails():
    # tolerance 0.02: 1.0 and 1.015 are held, 1.035 (session e) and 0.82 (session c) are not
    t = C.tuning()["exposure_tol"]
    print(t, [C.exposure_held(r, t) for r in (1.0, 1.015, 1.035, 0.82)])
    assert [C.exposure_held(r, t) for r in (1.0, 1.015, 1.035, 0.82)] == [True, True, False, False]


def test_unheld_lists_the_pairs_that_failed():
    rows = [{"name": "a", "exposure_pairs": {"p1": {"ratio": 1.0, "exposure_held": True},
                                             "p2": {"ratio": 1.15, "exposure_held": False}}},
            {"name": "b"}, {"name": "c", "exposure_pairs": {"p1": {"ratio": 0.82, "exposure_held": False}}}]
    got = C.unheld(rows)
    print(got)
    assert got == (3, [("a", "p2", 1.15), ("c", "p1", 0.82)])


def test_the_same_region_overlaps_fully():
    lab = np.array([[50.0, 40.0, 40.0], [60.0, -20.0, 10.0]])
    got = C.mix_overlap(lab, lab, C.tuning())
    print(got)
    assert got == {"hue": 1.0, "light": 1.0}


def test_two_flat_colours_far_apart_share_no_hue():
    # a,b (40, 40) and (-40, -40) sit in different bins, the lightness is the same 50
    a, b = np.array([[50.0, 40.0, 40.0]] * 3), np.array([[50.0, -40.0, -40.0]] * 3)
    got = C.mix_overlap(a, b, C.tuning())
    print(got)
    assert got == {"hue": 0.0, "light": 1.0}


def test_half_and_half_against_a_flat_region_shares_half():
    # the mix holds the flat colour in one of two pixels, so min(0.5, 1) = 0.5 on hue, and the same on L
    # (50 and 30 against 50 and 50)
    mix = np.array([[50.0, 40.0, 40.0], [30.0, -40.0, -40.0]])
    flat = np.array([[50.0, 40.0, 40.0], [50.0, 40.0, 40.0]])
    got = C.mix_overlap(mix, flat, C.tuning())
    print(got)
    assert got == {"hue": 0.5, "light": 0.5}


def test_a_mix_that_meets_both_targets_is_ok():
    t = {"hue": 0.77, "light": 0.87}
    print(C.mix_ok({"hue": 0.9, "light": 0.95}, t), C.mix_ok({"hue": 0.9, "light": 0.8}, t))
    assert C.mix_ok({"hue": 0.9, "light": 0.95}, t) and not C.mix_ok({"hue": 0.9, "light": 0.8}, t)


def test_dark_share_counts_pixels_under_a_share_of_the_median():
    # grey 255 is Y 1, 128 is 0.2159, 50 is 0.0319. median 1.0, floor 0.15: 50 is under, 128 is not. 1 of 5
    img = grey_row(255, 255, 255, 128, 50)
    got = C.dark_share(img, np.ones((1, 5), bool), 0.15)
    print(got)
    assert got == 0.2


def test_dark_share_leaves_out_pixels_outside_the_mask():
    # 128, 128, 128 and 10 (Y 0.003): median 0.2159, floor 0.0324, the 10 is under, so 0.25. masked out, 0
    img = grey_row(128, 128, 128, 10)
    m = np.array([[True, True, True, True]])
    print(C.dark_share(img, m, 0.15), C.dark_share(img, m & np.array([[1, 1, 1, 0]], bool), 0.15))
    assert C.dark_share(img, m, 0.15) == 0.25
    assert C.dark_share(img, m & np.array([[1, 1, 1, 0]], bool), 0.15) == 0.0


# part h second run: the exposure sent, and the near and far bands

@pytest.mark.parametrize("ev,want", [(None, None), (0.0, 0.001), (-0.0, 0.001), (1e-9, 0.001), (-1e-9, 0.001),
                                     (0.5, 0.5), (-0.3, -0.3), (0.001, 0.001), (-0.001, -0.001)])
def test_ev_to_send(ev, want):
    # under the offset in size becomes the offset (the offset itself is not under it), else unchanged
    got = C.ev_to_send(ev)
    print(ev, got)
    assert got == want
    if got is not None:
        assert float(got or 0.0) != 0.0  # the kit's own read takes it as set


def test_bands_are_data_and_a_route_band_wins_for_near():
    t = C.tuning()
    assert t["bands_m"] == {"near": [4.0, 10.0], "far": [12.0, 20.0]}
    assert C.band_cm("near", t) == (400.0, 1000.0)
    assert C.band_cm("far", t) == (1200.0, 2000.0)
    assert C.band_cm("near", t, near=[5.0, 8.0]) == (500.0, 800.0)
    assert C.band_cm("far", t, near=[5.0, 8.0]) == (1200.0, 2000.0)


def _dist_strip():
    # one row of 10 pixels at 2, 4, 6, 10, 11, 12, 15, 20, 21, 30 m, in cm
    return np.array([[2, 4, 6, 10, 11, 12, 15, 20, 21, 30]], dtype=float) * 100


def test_the_two_bands_pick_the_right_pixels():
    d, t = _dist_strip(), C.tuning()
    near = C.band(d, *C.band_cm("near", t))
    far = C.band(d, *C.band_cm("far", t))
    assert near.nonzero()[1].tolist() == [1, 2, 3]  # 4, 6, 10 m
    assert far.nonzero()[1].tolist() == [5, 6, 7]  # 12, 15, 20 m


def test_far_stats_equal_the_stats_on_the_far_mask_and_thin_is_marked():
    d, t = _dist_strip(), C.tuning()
    rgb = np.linspace(0.05, 0.6, 30).reshape(1, 10, 3)
    got = C.far_stats(rgb, d, t)
    want = C.stats(rgb, C.band(d, 1200, 2000))
    assert {k: v for k, v in got.items() if k != "thin"} == want
    assert got["n"] == 3 and got["thin"] is True  # 3 pixels is under 500
    big = np.full((1, 600, 3), 0.3)
    assert C.far_stats(big, np.full((1, 600), 1500.0), t)["thin"] is False
    none = C.far_stats(rgb, d * 0 + 100.0, t)
    assert none == {"n": 0, "thin": True}


def test_judge_band_is_the_near_maths_on_the_far_mask():
    d, t = _dist_strip(), C.tuning()
    rng = np.random.default_rng(1)
    bare = rng.uniform(0.05, 0.5, (1, 10, 3))
    rgb = bare.copy()
    rgb[0, 5:8] *= 0.5  # the far pixels differ, the others do not
    far = C.judge_band(rgb, bare, C.band(d, 1200, 2000), t)
    near = C.judge_band(rgb, bare, C.band(d, 400, 1000), t)
    assert far["n"] == 3 and far["thin"] is True
    assert far["gap"] > 0 and far["cover"] == 1.0
    assert near["gap"] == 0 and near["cover"] == 0.0  # unchanged pixels
    assert far["gap"] == C.gap(C.stats(rgb, C.band(d, 1200, 2000)), C.stats(bare, C.band(d, 1200, 2000)))
    assert C.judge_band(rgb, bare, np.zeros((1, 10), bool), t) == {"n": 0, "thin": True}


def test_an_old_shape_result_is_unchanged():
    # the near read keeps its keys and values, the far numbers only add one sub key
    rgb = np.full((1, 4, 3), 0.2)
    near = C.stats(rgb, np.ones((1, 4), bool))
    assert set(near) == {"rgb", "lab", "spread", "n"}
