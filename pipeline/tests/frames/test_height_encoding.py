"""height encoding: metres to landscape uint16 and back, and the z scale rule."""

import numpy as np
import pytest

from site2sim.frames.height_encoding import (
    HeightEncoding,
    encoding_for_relief,
    z_scale_for_relief,
)


@pytest.mark.parametrize(
    "relief_m, want_scale, want_step_cm",
    [
        # worked by hand: relief * 100 / 512, times 1.1, up to a multiple of 5. step is scale / 128.
        (100.0, 25, 0.195),  # 19.53 * 1.1 = 21.48 -> 25, 25 / 128 = 0.1953
        (600.0, 130, 1.02),  # 117.19 * 1.1 = 128.91 -> 130, 130 / 128 = 1.0156
        (2000.0, 430, 3.36),  # 390.63 * 1.1 = 429.69 -> 430, 430 / 128 = 3.359
    ],
)
def test_z_scale_rule(relief_m, want_scale, want_step_cm):
    scale = z_scale_for_relief(relief_m)
    step = HeightEncoding(0.0, scale).step_cm
    print(f"relief {relief_m} m -> scale {scale}, step {step:.4f} cm")
    assert scale == want_scale
    assert step == pytest.approx(want_step_cm, abs=0.005)


def test_z_scale_never_under_5():
    # worked by hand: 0 m and 10 m (1.95 * 1.1 = 2.15) both fall under 5, so 5
    print(z_scale_for_relief(0.0), z_scale_for_relief(10.0))
    assert z_scale_for_relief(0.0) == 5
    assert z_scale_for_relief(10.0) == 5


def test_z_scale_exact_multiple_does_not_jump():
    # worked by hand: relief 512 * 25 / 110 = 116.3636 m gives 116.36 * 100 / 512 * 1.1 = 25.0 exactly,
    # which must stay 25 and not round up to 30 on float noise
    relief = 512 * 25 / 110
    print(z_scale_for_relief(relief))
    assert z_scale_for_relief(relief) == 25


def test_centre_height_is_32768():
    # worked by hand: h = z0 gives 32768 + 0
    enc = HeightEncoding(1234.5, 100)
    print(enc.encode(1234.5))
    assert enc.encode(1234.5) == 32768


def test_hand_worked_values():
    # worked by hand with z0 = 1000 m, scale 100: one metre is 100 cm * 128 / 100 = 128 steps.
    # 1001 m -> 32896, 999 m -> 32640, 1000 - 256 m -> 0, 1000 + 255.99 m -> 65535 (32768 + 32767).
    enc = HeightEncoding(1000.0, 100)
    got = [enc.encode(h) for h in (1001.0, 999.0, 744.0, 1000.0 + 32767 / 128)]
    print(got)
    assert got == [32896, 32640, 0, 65535]


def test_out_of_range_clamps():
    # worked by hand: 1000 + 256 m is 65536, one past the top, and anything below 744 m is under 0
    enc = HeightEncoding(1000.0, 100)
    got = [enc.encode(h) for h in (1256.0, 5000.0, 743.0, -100.0)]
    print(got)
    assert got == [65535, 65535, 0, 0]


def test_decode_hand_worked():
    # worked by hand: 32896 is 128 steps up, 128 * 100 / 128 = 100 cm, so 1001 m
    enc = HeightEncoding(1000.0, 100)
    print(enc.decode(32896), enc.decode(0))
    assert enc.decode(32896) == pytest.approx(1001.0)
    assert enc.decode(0) == pytest.approx(744.0)


def test_round_trip_within_half_a_step():
    # worked by hand: rounding to the nearest step is off by at most step / 2 = 130 / 128 / 2 = 0.508 cm
    enc = HeightEncoding(500.0, 130)
    lo, hi = enc.range_m
    h = np.linspace(lo, hi, 200_001)
    back = enc.decode(enc.encode(h))
    worst_cm = float(np.max(np.abs(back - h))) * 100
    print(f"range {lo:.3f}..{hi:.3f} m, worst {worst_cm:.4f} cm, half step {enc.step_cm / 2:.4f} cm")
    assert enc.encode(h).dtype == np.uint16
    assert worst_cm <= enc.step_cm / 2 + 1e-9


def test_range_hand_worked():
    # worked by hand: z0 = 500 m, scale 130 -> bottom 500 - 256 * 130 / 100 = 167.2 m,
    # top is value 65535: 500 + 32767 * 130 / 128 / 100 = 832.789 m
    enc = HeightEncoding(500.0, 130)
    print(enc.range_m)
    assert enc.range_m == pytest.approx((167.2, 832.789), abs=1e-3)


def test_encoding_for_relief_centres_on_mid_relief():
    # worked by hand: 400..1000 m is 600 m relief -> scale 130, z0 at mid 700 m
    enc = encoding_for_relief(400.0, 1000.0)
    print(enc)
    assert enc == HeightEncoding(700.0, 130)
    lo, hi = enc.range_m
    assert lo <= 400.0 and hi >= 1000.0


def test_bad_scale_is_refused():
    with pytest.raises(ValueError):
        HeightEncoding(0.0, 0)
    with pytest.raises(ValueError):
        encoding_for_relief(10.0, 5.0)
