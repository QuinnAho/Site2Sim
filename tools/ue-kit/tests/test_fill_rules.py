"""the sky fill's pure parts: the shade over sun judgment of the sky fixture, and the check that a
screenshot the engine writes after the draw is whole. expected values worked out by hand in the comments."""
import pytest
from test_verify_rules import make_png
from verify_kit import rules

RANGE = (1 / 11, 1 / 3)  # open shade 1.5 to 3.5 stops under sunlit ground
LIMITS = (0.02, 0.2)
CLEAN = {"white": 0.0, "black": 0.0}


def case(shade_lum, sun_lum, stats=CLEAN):
    return ({"stats": stats, "region": {"luminance": shade_lum}},
            {"stats": stats, "region": {"luminance": sun_lum}})


@pytest.mark.parametrize("shade, sun, want", [
    (0.05, 0.40, 0.125),  # the main view on the fixture measured about 1/8.5, three stops
    (0.04, 0.40, 0.1),  # 1/10, inside
    (0.13, 0.40, 0.325),  # 1/3.1, inside
])
def test_fill_passes_inside_the_range(shade, sun, want):
    fails, ratio = rules.fill_fails(*case(shade, sun), RANGE, *LIMITS)
    print(shade, sun, ratio, fails)
    assert fails == [] and ratio == pytest.approx(want)


@pytest.mark.parametrize("shade, sun, why", [
    (0.004, 0.40, "1/100.0"),  # the view_state route measured about 1/106: a stale, dim sky capture
    (0.0125, 0.40, "1/32.0"),  # the brief's "1/32 or worse"
    (0.30, 0.40, "1/1.3"),  # shade nearly as bright as sun: no shadow at all
    (0.0, 0.40, "1/inf"),  # shade pure black
])
def test_fill_fails_outside_the_range(shade, sun, why):
    fails, ratio = rules.fill_fails(*case(shade, sun), RANGE, *LIMITS)
    print(fails)
    assert any(why in f and "want 1/3 to 1/11" in f for f in fails)


def test_fill_fails_a_clipped_frame_even_inside_the_range():
    # 5% pure white is over the 2% limit, whatever the ratio
    fails, _ = rules.fill_fails(*case(0.05, 0.40, {"white": 0.05, "black": 0.0}), RANGE, *LIMITS)
    print(fails)
    assert len(fails) == 1 and "pure white" in fails[0]


def test_fill_with_a_black_sun_region_is_a_fail_not_a_crash():
    fails, ratio = rules.fill_fails(*case(0.05, 0.0), RANGE, *LIMITS)
    print(ratio, fails)
    assert ratio == 0.0 and fails


def test_png_complete_wants_signature_and_iend():
    png = make_png([bytearray([0, 0, 0])], 1, 2, [0])
    print(len(png), png[-12:])
    assert rules.png_complete(png)
    assert not rules.png_complete(png[:-1])  # cut short while the engine still writes it
    assert not rules.png_complete(png[:-12])  # no IEND chunk yet
    assert not rules.png_complete(b"")
    assert not rules.png_complete(b"GIF89a" + png[8:])  # not a png
