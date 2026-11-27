"""rung v1's pure rules on hand-made grids: open ground, the block average, the stats, the shift."""

import numpy as np
import pytest

from site2sim.validate.terrain import (
    best_offset,
    block_stats,
    compared_cells,
    difference_stats,
    open_ground,
    sample_bilinear,
)


def test_open_ground_needs_low_canopy_gentle_slope_and_no_water():
    canopy = np.array([0.0, 1.0, 5.0, 0.0])
    slope = np.array([2.0, 20.0, 2.0, 2.0])
    water = np.array([False, False, False, True])
    got = open_ground(canopy, slope, water, 2.0, 10.0)
    print(got)
    # worked by hand: open, too steep, too much canopy, water
    assert got.tolist() == [True, False, False, False]


def test_block_stats_average_four_package_cells_per_reference_cell():
    # a 4 x 4 package grid, each reference pixel holding 2 x 2 package cells, values row * 4 + col
    r, c = np.mgrid[0:4, 0:4]
    v = (r * 4 + c).astype(float)
    n, means = block_stats((c + 0.5) / 2, (r + 0.5) / 2, {"h": v}, (2, 2))
    print(n, means["h"])
    # worked by hand: top left holds 0, 1, 4, 5, mean 2.5. bottom right 10, 11, 14, 15, mean 12.5
    assert n.tolist() == [[4, 4], [4, 4]]
    assert means["h"].tolist() == [[2.5, 4.5], [10.5, 12.5]]
    # a cell outside the reference grid is dropped, not wrapped
    n2, _ = block_stats(np.array([-0.1, 2.1]), np.array([0.5, 0.5]), {"h": np.zeros(2)}, (2, 2))
    assert n2.sum() == 0


def test_compared_cells_are_full_and_open():
    count = np.array([4, 4, 2, 4])
    share = np.array([1.0, 0.5, 1.0, 0.95])
    got = compared_cells(count, share, 4, 0.9, 0.9)
    print(got)
    # worked by hand: full and open, half open, a partial cell at the edge, full and 95% open
    assert got.tolist() == [True, False, False, True]


def test_difference_stats_by_hand():
    ref = np.array([10.0, 12.0, 14.0])
    pkg = np.array([9.0, 10.0, 12.0])
    s = difference_stats(ref, pkg, 0.5)
    print(s)
    # worked by hand: d = 1, 2, 2, bias 5 / 3. less the 0.5 m gap: 0.5, 1.5, 1.5, mean 3.5 / 3,
    # rmse sqrt((0.25 + 2.25 + 2.25) / 3) = sqrt(1.58333) = 1.25831
    assert s["cells"] == 3
    assert s["bias_m"] == pytest.approx(5 / 3)
    assert s["residual_bias_m"] == pytest.approx(3.5 / 3)
    assert s["rmse_m"] == pytest.approx(1.25831, abs=1e-5)
    assert difference_stats(np.array([]), np.array([]), 0.0)["bias_m"] is None


def test_sample_bilinear_by_hand():
    g = np.array([[0.0, 1.0], [2.0, 3.0]])
    got = sample_bilinear(g, np.array([0.5, 1.0, 1.5, 0.2]), np.array([0.5, 1.0, 1.5, 1.0]))
    print(got)
    # worked by hand: the first centre is 0, halfway between all four is 1.5, the last centre is 3,
    # and x 0.2 is outside the centres
    assert got[:3].tolist() == [0.0, 1.5, 3.0]
    assert np.isnan(got[3])


def hills(n=24):
    # a smooth surface with texture at the pixel scale, so a slide of one pixel shows
    y, x = np.mgrid[0:n, 0:n].astype(float)
    return 50 + 5 * np.sin(x / 2.0) + 4 * np.cos(y / 2.5) + 0.3 * x


def test_a_known_shift_is_found():
    ref = hills()
    cy, cx = np.mgrid[6:18, 6:18].astype(float) + 0.5
    cx, cy = cx.ravel(), cy.ravel()
    # the package's cell means are the reference one pixel west and half a pixel south, plus 3 m: the
    # shift search should land on (-1, +0.5) with the vertical part left to the bias
    pkg = sample_bilinear(ref, cx - 1.0, cy + 0.5) - 3.0
    r = best_offset(ref, cx, cy, pkg, 2.0, 0.1)
    print(r)
    assert r["dx_cells"] == pytest.approx(-1.0) and r["dy_cells"] == pytest.approx(0.5)
    assert r["std_best_m"] == pytest.approx(0.0, abs=1e-9)
    assert r["rise_m"] > 1.0
    assert not r["on_search_edge"]


def test_flat_ground_gives_no_rise():
    ref = np.full((24, 24), 100.0)
    cy, cx = np.mgrid[6:18, 6:18].astype(float) + 0.5
    r = best_offset(ref, cx.ravel(), cy.ravel(), np.full(144, 99.0), 2.0, 0.5)
    print(r)
    # every shift fits as well as any other: the rise is 0, so a shift found here means nothing
    assert r["rise_m"] == pytest.approx(0.0)


def test_a_search_that_runs_off_the_window_reports_nothing():
    ref = hills(8)
    r = best_offset(ref, np.array([0.6]), np.array([0.6]), np.array([50.0]), 2.0, 0.5)
    print(r)
    assert r["dx_cells"] is None
