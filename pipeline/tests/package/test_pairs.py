"""rung v2's pairs on synthetic fields: a known shift comes back, a pair with nothing in common is weak,
and a turn about the centre shows as quarters that disagree."""

import numpy as np
import pytest

from site2sim.validate.pairs import block_mean, flat, lowness, match, site_and_quarters, water_index
from site2sim.validate.registration import box_mean


def lines_field(n=240, seed=5):
    # a handful of straight 5-cell ribbons at random angles, like roads or streams on a grid
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(float)
    out = np.zeros((n, n), np.float32)
    for _ in range(14):
        a = rng.uniform(0, np.pi)
        x0, y0 = rng.uniform(0, n, 2)
        d = np.abs((x - x0) * np.sin(a) - (y - y0) * np.cos(a))
        out[d <= 2.5] = 1
    return out


def blobs(n=240, seed=3):
    rng = np.random.default_rng(seed)
    return box_mean(rng.random((n, n)).astype(np.float32), 7)


def test_the_field_rules_by_hand():
    # green 60, nir 20: 40 / 80 = 0.5, dark water. both 0: 0
    assert water_index(np.array([60, 0], np.uint8), np.array([20, 0], np.uint8)).tolist() == [0.5, 0.0]
    assert flat(np.array([0.5, 1.0, 2.0]), 1.0).tolist() == [1.0, 1.0, 0.0]
    # a 1 m deep notch in flat ground: a 3 x 3 box mean there is 8 / 9 below 0, so it sits 8/9 under it.
    # its neighbours are 1/9 above their mean
    h = np.zeros((5, 5))
    h[2, 2] = -1
    low = lowness(h, 3)
    print(low)
    assert low[2, 2] == pytest.approx(8 / 9) and low[2, 1] == pytest.approx(-1 / 9)
    # 2 x 2 blocks of 0..15: the top left block holds 0, 1, 4, 5, mean 2.5. the ragged fifth row is cut
    assert block_mean(np.arange(20.0).reshape(5, 4), 2).tolist() == [[2.5, 4.5], [10.5, 12.5]]


def test_ribbons_moved_3_cells_east_and_2_north_read_that_shift():
    ref = lines_field()
    # mov's content sits 3 columns east and 2 rows north (up) of ref's
    mov = np.roll(np.roll(ref, 3, axis=1), -2, axis=0)
    r = match(ref, mov, 8, 1.0, 3.0, 50)
    print(r)
    assert r["east_m"] == pytest.approx(3.0, abs=0.2) and r["north_m"] == pytest.approx(2.0, abs=0.2)
    assert not r["weak"]


def test_a_pair_with_nothing_in_common_is_weak_not_a_confident_zero():
    r = match(blobs(seed=1), lines_field(seed=9), 8, 1.0, 3.0, 50)
    print(r)
    assert r["weak"]
    # and an empty mapped layer is no result too
    e = match(blobs(), np.zeros((240, 240), np.float32), 8, 1.0, 3.0, 50)
    print(e)
    assert e["weak"] and "fewer than 50" in e["why"]


def test_a_turn_about_the_centre_shows_as_quarters_that_disagree():
    n = 400
    ref = lines_field(n, seed=21)
    y, x = np.mgrid[0:n, 0:n].astype(float)
    # turn mov 2 degrees about the centre: a quarter centre 141 cells out moves about 4.9 cells
    a = np.radians(2.0)
    cx = cy = n / 2
    xs = cx + (x - cx) * np.cos(a) + (y - cy) * np.sin(a)
    ys = cy - (x - cx) * np.sin(a) + (y - cy) * np.cos(a)
    xi, yi = np.clip(np.round(xs).astype(int), 0, n - 1), np.clip(np.round(ys).astype(int), 0, n - 1)
    mov = ref[yi, xi]
    same = site_and_quarters(ref, ref.copy(), 8, 1.0, 3.0, 50)
    turned = site_and_quarters(ref, mov, 8, 1.0, 3.0, 50)
    for k in ("nw", "ne", "sw", "se"):
        print(k, {j: turned[k].get(j) for j in ("east_m", "north_m", "sharpness_psr", "weak")})
    print("spread", same["quarter_spread_m"], turned["quarter_spread_all_m"], turned["quarters_trusted"])
    # worked by hand: a point 100 cells right and 100 up of the centre moves 2 degrees, 141 * 0.0349 = 4.9
    # cells along the turn, so opposite quarters sit about 9.9 cells apart. the true pair agrees, to the
    # millimetres the sub-cell parabola leaves
    assert same["quarter_spread_m"] < 0.05 and same["quarters_trusted"] == 4
    assert turned["quarter_spread_all_m"] > 5.0
    # and the turn smears every match, so the site reads as weak: no result, not a pass
    assert turned["site"]["weak"] or turned["quarters_trusted"] < 4
