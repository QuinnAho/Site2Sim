"""registration: a layer shifted by a known amount must come back as that shift."""

import numpy as np
import pytest

from site2sim.validate.registration import best_shift, box_mean, highpass, ndvi, parabola_offset, weak_reason


def blobs(n: int = 120, seed: int = 3) -> np.ndarray:
    # smooth random texture, like crowns: white noise averaged over 5 x 5 boxes
    rng = np.random.default_rng(seed)
    return box_mean(rng.random((n, n)).astype(np.float32), 5)


def test_a_layer_moved_2_cells_south_and_1_east_reads_that_shift():
    ref = blobs()
    # mov's content sits 2 rows down (south) and 1 column right (east) of ref's
    mov = np.roll(np.roll(ref, 2, axis=0), 1, axis=1)
    r = best_shift(ref, mov, 4)
    print(r)
    assert (r["dy_cells"], r["dx_cells"]) == (2, 1)
    assert r["peak_r"] == pytest.approx(1.0, abs=1e-6)
    assert r["dy_sub_cells"] == pytest.approx(2.0, abs=0.05)
    # a perfect match on 5-cell blobs: r falls off over about 5 cells, so the sidelobes stay high.
    # measured 4.0 here, against 1.7 on the first real site
    assert r["sharpness_psr"] > 3
    assert not r["peak_on_search_edge"]


def test_two_cells_east_only():
    ref = blobs(seed=11)
    mov = np.roll(ref, 2, axis=1)
    r = best_shift(highpass(ref, 9), highpass(mov, 9), 5)
    print(r)
    assert (r["dy_cells"], r["dx_cells"]) == (0, 2)


def test_unrelated_layers_give_a_flat_surface():
    r = best_shift(blobs(seed=1), blobs(seed=2), 3)
    print(r)
    # no true match: the best r is small and does not stand out
    assert r["peak_r"] < 0.3


def test_parabola_and_ndvi_by_hand():
    # values 1, 3, 2 around the peak: vertex at 0.5 * (1 - 2) / (1 - 6 + 2) = 1/6
    assert parabola_offset(1.0, 3.0, 2.0) == pytest.approx(1 / 6)
    # red 20, nir 60: 40 / 80 = 0.5. both 0: 0
    v = ndvi(np.array([20, 0], np.uint8), np.array([60, 0], np.uint8))
    print(v)
    assert v.tolist() == [0.5, 0.0]
    # a 3 x 3 mean of a constant is the constant, edges included
    assert np.allclose(box_mean(np.full((4, 5), 7.0), 3), 7.0)


def test_one_weak_rule_for_every_pair_by_hand():
    # the canopy pair and the v2 pairs share it: an edge peak may lie beyond the search, and under 3.0
    # sharpness the peak does not stand out. 1.75 is the canopy pair's value on the example site
    cases = [
        ({"peak_on_search_edge": True, "sharpness_psr": 9.0}, "peak on the search edge"),
        ({"peak_on_search_edge": False, "sharpness_psr": None}, "sharpness None under 3.0"),
        ({"peak_on_search_edge": False, "sharpness_psr": 1.75}, "sharpness 1.75 under 3.0"),
        ({"peak_on_search_edge": False, "sharpness_psr": 3.0}, ""),
        ({"peak_on_search_edge": False, "sharpness_psr": 5.52}, ""),
    ]
    for r, want in cases:
        print(r, repr(weak_reason(r, 3.0)))
        assert weak_reason(r, 3.0) == want
