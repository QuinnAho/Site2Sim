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


# rung v2's two faults on a small synthetic site, through the roads pair's own tuning (3 m blocks, a
# 30 m search, 3 m ribbons each side). the gorge maps no road, so this is where the gate sees the
# measure move under its own fault. the faults are the ones in faults.py: the image rolled 3 cells east
# on its grid, and every mapped line turned 2 degrees about the site centre


def road_site(half=360.0, seed=11):
    import shapely
    from rasterio.features import rasterize
    from rasterio.transform import Affine

    from site2sim.validate import tuning as T

    rng = np.random.default_rng(seed)
    lines = []
    for _ in range(40):
        a = rng.uniform(0, np.pi)
        x0, y0 = rng.uniform(-half, half, 2)
        d = np.array([np.cos(a), np.sin(a)]) * 2 * half
        lines.append(shapely.LineString([(x0 - d[0], y0 - d[1]), (x0 + d[0], y0 + d[1])]))
    n = int(2 * half)
    tr = Affine(1.0, 0, -half, 0, -1.0, half)

    def draw(geoms):
        shapes = [(g.buffer(T.V2_RIBBON_HALF_M), 1) for g in geoms]
        return rasterize(shapes, out_shape=(n, n), transform=tr, fill=0, dtype="uint8").astype(np.float32)

    # the image's bare ribbons are the roads plus some unrelated texture, as real ground has
    bare = draw(lines) + 0.3 * blobs(n, seed=seed + 1)
    return bare, lines, draw


def roads_pair(bare, mov):
    from site2sim.validate import tuning as T

    k = T.V2_BLOCK_CELLS["roads"]
    s = max(1, int(round(T.V2_SEARCH_M["roads"] / k)))
    return site_and_quarters(block_mean(bare, k), block_mean(mov, k), s, float(k), T.REG_MIN_PSR,
                             T.V2_MIN_LIT_BLOCKS)


def test_the_image_moved_3_cells_moves_the_roads_shift_3_cells():
    bare, lines, draw = road_site()
    mov = draw(lines)
    true = roads_pair(bare, mov)
    moved = roads_pair(np.roll(bare, 3, axis=-1), mov)  # imagery_moved_3_cells
    t, m = true["site"], moved["site"]
    print("true", {k: t.get(k) for k in ("east_m", "north_m", "sharpness_psr", "weak")})
    print("moved", {k: m.get(k) for k in ("east_m", "north_m", "sharpness_psr", "weak")})
    # worked by hand: the image's content goes 3 m east, so the roads now sit 3 m west of it: east
    # falls from about 0 to about -3 m, one 3 m block, and north stays put. both matches are trusted
    assert not t["weak"] and not m["weak"]
    assert abs(t["east_m"]) < 0.5 and abs(t["north_m"]) < 0.5
    assert m["east_m"] - t["east_m"] == pytest.approx(-3.0, abs=0.5)
    assert m["north_m"] - t["north_m"] == pytest.approx(0.0, abs=0.5)
    # and the 1.5 cell limit at 1 m is 1.5 m, so the moved site reads over its starting value
    assert np.hypot(m["east_m"], m["north_m"]) > 1.5


def test_the_vectors_turned_2_degrees_make_the_quarters_disagree():
    from shapely import affinity

    bare, lines, draw = road_site()
    true = roads_pair(bare, draw(lines))
    turned = roads_pair(bare, draw([affinity.rotate(g, 2.0, origin=(0.0, 0.0)) for g in lines]))
    for q in ("nw", "ne", "sw", "se"):
        print(q, {k: turned[q].get(k) for k in ("east_m", "north_m", "sharpness_psr", "weak")})
    print("spread true", true["quarter_spread_all_m"], "turned", turned["quarter_spread_all_m"],
          "trusted", turned["quarters_trusted"])
    # worked by hand: a quarter centre sits 180 m east and 180 m north of the site centre, 255 m out. a 2
    # degree turn moves it 255 * 0.0349 = 8.9 m along the turn, and the opposite quarter the other way, so
    # their peaks sit about 17.8 m apart. stated amount: over 10 m (V2_QUARTER_SPREAD_MAX_M). the true
    # pair agrees to under a block
    from site2sim.validate import tuning as T

    assert true["quarter_spread_all_m"] < 3.0
    assert turned["quarter_spread_all_m"] > T.V2_QUARTER_SPREAD_MAX_M
    # on this site every quarter is still sharp, so the trusted spread alone is over the limit too
    assert turned["quarters_trusted"] == 4 and turned["quarter_spread_m"] > T.V2_QUARTER_SPREAD_MAX_M
