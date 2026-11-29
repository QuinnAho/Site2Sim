"""the lit capture's pure parts: exposure maths, pixel regions and clipping, and the three fixture
judgments. expected values worked out by hand in the comments."""
import math

import pytest
from test_verify_rules import make_png
from verify_kit import pixels, rules


def test_shutter_for_ev100_is_the_engines_formula():
    # ev100 = log2(f^2 * shutter * 100 / iso): f 8, iso 100 gives shutter = 2^ev / 64
    print(rules.shutter_for_ev100(15, 8, 100), rules.shutter_for_ev100(13, 8, 100))
    assert rules.shutter_for_ev100(15, 8, 100) == 512.0
    assert rules.shutter_for_ev100(13, 8, 100) == 128.0
    assert rules.ev100_of(8, 512, 100) == 15.0
    # the research note's example: f 16, iso 100, 1/125 is 14.97
    assert round(rules.ev100_of(16, 125, 100), 2) == 14.97
    with pytest.raises(ValueError):
        rules.shutter_for_ev100(15, 0, 100)


def test_stats_counts_pure_white_and_black_ignoring_alpha():
    # rgba 4x1: white with alpha 0, near white, black, grey. one of four each
    row = bytearray([255, 255, 255, 0, 255, 255, 254, 255, 0, 0, 0, 255, 9, 9, 9, 255])
    s = pixels.stats(make_png([row], 4, 6, [0]))
    print(s)
    assert (s["white"], s["black"]) == (0.25, 0.25)


def test_region_means_by_hand():
    # 4x2 rgb: left half pure red (255, 0, 0), right half black
    row = bytearray([255, 0, 0] * 2 + [0, 0, 0] * 2)
    png = make_png([row, bytearray(row)], 4, 2, [1, 4])
    whole = pixels.region(png)
    left = pixels.region(png, (0.0, 0.0, 0.5, 1.0))
    print(whole, left)
    assert whole["code"] == [127.5, 0.0, 0.0] and whole["linear"] == [0.5, 0.0, 0.0]
    assert whole["luminance"] == round(0.2126 * 0.5, 6) and whole["pixels"] == 8
    assert left["linear"] == [1.0, 0.0, 0.0] and left["luminance"] == 0.2126
    with pytest.raises(ValueError, match="empty or outside"):
        pixels.region(png, (0.5, 0.0, 0.5, 1.0))


def test_srgb_decode():
    # srgb code 128 is 0.50196, ((0.50196 + 0.055) / 1.055) ^ 2.4 = 0.21586; code 10 is on the linear toe
    assert round(pixels.LINEAR[128], 5) == 0.21586
    assert pixels.LINEAR[10] == 10 / 255 / 12.92
    assert pixels.LINEAR[0] == 0.0 and pixels.LINEAR[255] == 1.0


def test_mean_abs_diff_by_hand():
    # 2x1 rgb: black then white, against white then white. 3 values off by 255 of 6, so 0.5
    a = make_png([bytearray([0, 0, 0, 255, 255, 255])], 2, 2, [0])
    b = make_png([bytearray([255] * 6)], 2, 2, [2])
    assert pixels.mean_abs_diff(a, b) == 0.5
    assert pixels.mean_abs_diff(a, a) == 0.0
    with pytest.raises(ValueError, match="differ in shape"):
        pixels.mean_abs_diff(a, make_png([bytearray([0] * 3)], 1, 2, [0]))


CLEAN = {"white": 0.0, "black": 0.0}


def test_clip_fails_by_limit():
    assert rules.clip_fails("f", {"white": 0.02, "black": 0.2}, 0.02, 0.2) == []
    fails = rules.clip_fails("f", {"white": 0.5, "black": 0.3}, 0.02, 0.2)
    print(fails)
    assert fails == ["f: 50.0% of pixels pure white, the limit is 2%",
                     "f: 30.0% of pixels pure black, the limit is 20%"]


def test_exposure_held_and_its_fails():
    # two stops apart is a factor 4 in linear light
    bright = {"stats": CLEAN, "region": {"luminance": 0.4}}
    dark = {"stats": CLEAN, "region": {"luminance": 0.1}}
    fails, ratio = rules.exposure_fails(bright, dark, (2.5, 5.0), 0.02, 0.2)
    assert fails == [] and ratio == pytest.approx(4.0)
    # the old route: the same white frame twice
    white = {"stats": {"white": 0.92, "black": 0.0}, "region": {"luminance": 1.0}}
    fails, ratio = rules.exposure_fails(white, white, (2.5, 5.0), 0.02, 0.2)
    print(fails)
    assert ratio == 1.0 and len(fails) == 3
    black = {"stats": CLEAN, "region": {"luminance": 0.0}}
    _, ratio = rules.exposure_fails(bright, black, (2.5, 5), 0.02, 0.2)
    assert ratio == math.inf


def test_bounce_shown_and_its_fails():
    on = {"linear": [0.03, 0.005, 0.005], "luminance": 0.01}
    off = {"linear": [0.0001, 0.0001, 0.0001], "luminance": 0.0001}
    fails, facts = rules.bounce_fails(on, off, 4.0, 0.5, 0.0005)
    print(facts)
    # 0.01 / 0.0001 = 100x, red over green 6 against a dark (neutral) 1
    assert fails == [] and facts["gain"] == pytest.approx(100.0)
    assert facts["redness_on"] == pytest.approx(6.0) and facts["redness_off"] == 1.0
    fails, _ = rules.bounce_fails(off, off, 4.0, 0.5, 0.0005)
    assert len(fails) == 2
    grey = {"linear": [0.02, 0.02, 0.02], "luminance": 0.02}
    fails, _ = rules.bounce_fails(grey, off, 4.0, 0.5, 0.0005)
    assert fails == ["red over green is 1.00 on and 1.00 off, want at least 0.5 more"]


def test_settle_fails_at_the_limit():
    assert rules.settle_fails(0.0099, 0.01) == []
    assert rules.settle_fails(0.022, 0.01) == ["two captures in a row differ by 2.20%, the limit is 1%"]


def test_route_name():
    assert rules.route_name("view_state") == "view_state"
    for bad in ("", "../x", "View", "a-b", None):
        with pytest.raises(ValueError):
            rules.route_name(bad)
