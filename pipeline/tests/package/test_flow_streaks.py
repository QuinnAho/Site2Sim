"""the streak measure and the multiple flow direction, worked by hand first, then d8 against mfd on a noisy
plane (the true fail and the true pass of the measure)."""

import numpy as np
import pytest

from site2sim.process import flow_streaks as FS
from site2sim.process import moisture as M
from site2sim.process import nature_tuning as N


def fall_south(rows=8, cols=8):
    """a plane falling south at 0.5 m per cell of 1 m, 26.6 degrees."""
    return np.repeat((100.0 - 0.5 * np.arange(rows))[:, None], cols, axis=1)


def test_pure_stripes_down_the_slope_are_all_cross():
    z = fall_south()
    f = np.tile((np.arange(8) % 2).astype(float), (8, 1))  # 0 1 0 1 ... along each row, same down the slope
    s = FS.measure(f, z, 1.0)
    # inside a column the second difference across is +-2, the two edge columns read 1 (the edge repeats).
    # (6 * 2 + 2 * 1) / 8 = 1.75. down the slope the field never changes, so along is 0
    print("stripes", s)
    assert s.cross == pytest.approx(1.75) and s.along == 0.0 and s.share == 1.0 and s.cells == 64


def test_stripes_across_the_slope_are_all_along():
    z = fall_south()
    f = np.tile((np.arange(8) % 2).astype(float)[:, None], (1, 8))  # changes down the slope only
    s = FS.measure(f, z, 1.0)
    print("bands", s)
    assert s.cross == 0.0 and s.along == pytest.approx(1.75) and s.share == 0.0


def test_flat_ground_has_no_cells():
    s = FS.measure(np.random.default_rng(0).random((8, 8)), np.zeros((8, 8)), 1.0)
    assert s.cells == 0 and s.share == 0.0


def test_mfd_weights_on_a_plane_falling_east():
    z = np.tile(-np.arange(5.0), (5, 1))
    w = M.mfd_weights(z, 1.0, 1.0)[:, 2, 2]
    # lower neighbours: east drops 1, north-east and south-east drop 1 over root 2 = 0.7071.
    # sum 2.4142, so east 0.41421 and each diagonal 0.29289, the rest 0
    print("weights", np.round(w, 5))
    assert w == pytest.approx([0, 0, 0.292893, 0, 0.414214, 0, 0, 0.292893], abs=1e-5)


def test_mfd_accumulation_worked_by_hand():
    z = np.tile(-np.arange(3.0), (3, 1))  # falls east on a 3 x 3
    acc = M.mfd_accumulation(z, 1.0, 1.0)
    # column 0 (1 each) sends: corners 0.5858 east and 0.4142 diagonal in, the middle 0.2929, 0.4142, 0.2929.
    # column 1: top 1 + 0.5858 + 0.2929 = 1.8787, middle 1 + 3 * 0.4142 = 2.2426, bottom 1.8787. sum 6
    # the rim column holds all 9 cells
    print("acc", np.round(acc, 4).tolist())
    assert acc[:, 1] == pytest.approx([1.87868, 2.24264, 1.87868], abs=1e-4)
    assert acc[:, 2].sum() == pytest.approx(9.0)


def test_cubic_reads_a_ramp_and_stays_in_range():
    c = np.tile(np.arange(40.0), (40, 1))
    out = M.upsample_cubic(c, (160, 160), 4)
    # fine column 80 sits at coarse position 80.5 / 4 - 0.5 = 19.625
    assert out[80, 80] == pytest.approx(19.625, abs=1e-6)
    sharp = np.zeros((6, 6))
    sharp[2:4, 2:4] = 100.0
    o = M.upsample_cubic(sharp, (24, 24), 4)
    assert o.min() >= 0.0 and o.max() <= 100.0


def noisy_plane(n=60, seed=3):
    rng = np.random.default_rng(seed)
    a = np.radians(20)  # falls 20 degrees off south, not along a grid axis
    r, c = np.mgrid[0:n, 0:n]
    return 500.0 - 3.0 * (r * np.cos(a) + c * np.sin(a)) + rng.normal(0, 0.05, (n, n))


def test_d8_streaks_on_a_noisy_plane_and_mfd_does_not():
    z = M.fill_shallow_sinks(noisy_plane(), N.N2_SINK_MAX_M, N.N2_FLAT_EPS_M)
    d8 = FS.measure(np.log(M.d8_accumulation(z, 10.0)), z, 10.0)
    mfd = FS.measure(np.log(M.mfd_accumulation(z, 10.0, 1.1)), z, 10.0)
    print("d8", d8, "mfd", mfd)
    assert d8.cross > 3 * mfd.cross
    assert d8.share > mfd.share


def test_kink_ratio_bilinear_bends_at_centres_and_cubic_does_not():
    c = np.random.default_rng(1).random((12, 12)) * 100
    bil = M.upsample_bilinear(c, (120, 120), 10)
    cub = M.upsample_cubic(c, (120, 120), 10)
    print("kink bilinear", FS.kink_ratio(bil, 10), "cubic", FS.kink_ratio(cub, 10))
    assert FS.kink_ratio(bil, 10) > 100 and FS.kink_ratio(cub, 10) < 3
