"""the three measures, each with a true pass and a true fail. numbers worked by hand."""
import fkmeasure as m
import numpy as np
import pytest


def test_srgb_curve():
    # sRGB 128: ((128/255 + 0.055) / 1.055) ** 2.4 = 0.21586
    assert m.srgb_to_linear(128 / 255) == pytest.approx(0.21586, abs=1e-5)
    assert m.srgb_to_linear(1.0) == pytest.approx(1.0)
    assert m.srgb_to_linear(0.0) == 0.0


def test_mean_albedo_is_linear_not_the_mean_of_the_codes():
    grey = np.full((4, 4, 3), 128, dtype=np.uint8)
    assert m.mean_albedo(grey) == pytest.approx(0.21586, abs=1e-5)
    # half black, half white: linear mean 0.5. the mean of the codes (127.5) would read 0.2140
    bw = np.zeros((4, 4, 3), dtype=np.uint8)
    bw[:2] = 255
    assert m.mean_albedo(bw) == pytest.approx(0.5)
    assert abs(m.mean_albedo(bw) - 0.2140) > 0.28  # the true fail: the naive answer is far off


def test_mean_albedo_takes_floats_alpha_and_one_channel():
    assert m.mean_albedo(np.ones((2, 2, 4))) == pytest.approx(1.0)
    assert m.mean_albedo(np.zeros((2, 2))) == 0.0


def test_lab_of_white_and_mid_grey():
    # white is L 100. sRGB 128 has Y = 0.21586, L = 116 * Y^(1/3) - 16 = 53.585, the known value
    assert m.linear_rgb_to_lab([1, 1, 1]) == pytest.approx([100, 0, 0], abs=1e-3)
    assert m.linear_rgb_to_lab(m.srgb_to_linear([128 / 255] * 3)) == pytest.approx([53.585, 0, 0], abs=1e-3)


# Sharma, Wu and Dalal (2005), published test pairs: Lab1, Lab2, CIEDE2000
SHARMA = [
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
    ((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485), 3.4412),
    ((50.0, -1.3802, -84.2814), (50.0, 0.0, -82.7485), 1.0000),
    ((50.0, 2.5, 0.0), (50.0, 0.0, -2.5), 4.3065),
    ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
    ((50.0, 2.5, 0.0), (61.0, -5.0, 29.0), 22.8977),
    ((50.0, 2.5, 0.0), (56.0, -27.0, -3.0), 31.9030),
    ((50.0, 2.5, 0.0), (58.0, 24.0, 15.0), 19.4535),
    ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
    ((63.0109, -31.0961, -5.8663), (62.8187, -29.7946, -4.0864), 1.2630),
    ((61.2901, 3.7196, -5.3901), (61.4292, 2.2480, -4.9620), 1.8731),
    ((35.0831, -44.1164, 3.7933), (35.0232, -40.0716, 1.5901), 1.8645),
    ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
    ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082),
]


@pytest.mark.parametrize("a,b,want", SHARMA)
def test_delta_e_matches_the_published_pairs(a, b, want):
    assert m.delta_e(a, b) == pytest.approx(want, abs=1e-4)
    assert m.delta_e(b, a) == pytest.approx(want, abs=1e-4)  # symmetric


def test_delta_e_of_the_same_colour_is_zero_and_a_wrong_pair_is_not_the_published_value():
    assert m.delta_e((50, 10, 10), (50, 10, 10)) == 0.0
    assert m.delta_e((50.0, 2.5, 0.0), (73.0, 25.0, -18.0)) != pytest.approx(19.4535, abs=1e-2)


def square_tile(n=64, period=16, side=8):
    t = np.zeros((n, n))
    for y in range(0, n, period):
        for x in range(0, n, period):
            t[y:y + side, x:x + side] = 1.0
    return t


def test_tiling_flat_grey_is_zero():
    assert m.tiling_score(np.full((64, 64), 0.5), 0.05) == 0.0


def test_tiling_repeated_square_is_one():
    # period 16 inside a 64 tile: the autocorrelation at lag 16 equals the one at lag 0, so 1.0
    assert m.tiling_score(square_tile(), 0.05) == pytest.approx(1.0)


def test_tiling_noise_is_low():
    noise = np.random.default_rng(0).random((64, 64))
    assert m.tiling_score(noise, 0.05) < 0.15


def test_tiling_ignores_the_zero_lag_window():
    # one 8 px square in a 64 tile: lags within 3 px are cut. lag 4 still overlaps half, so the peak is
    # (32 - 2 + 1) / 63 = 31/63, the area of overlap less the mean terms over the variance sum
    t = np.zeros((64, 64))
    t[:8, :8] = 1.0
    assert m.tiling_score(t, 0.05) == pytest.approx(31 / 63)
    # a window of 20 percent (12 px) cuts every overlapping lag, and what is left is negative or small
    assert m.tiling_score(t, 0.2) < 0.0


def test_tiling_reads_colour_images():
    rgb = (np.stack([square_tile()] * 3, axis=-1) * 255).astype(np.uint8)
    assert m.tiling_score(rgb, 0.05) == pytest.approx(1.0)


def test_mean_lab_of_grey_has_no_chroma():
    import numpy as np
    lab = m.mean_lab(np.full((8, 8, 3), 255, dtype=np.uint8))
    assert abs(lab[0] - 100) < 0.01 and abs(lab[1]) < 0.01 and abs(lab[2]) < 0.01
    assert m.mean_lab(np.zeros((8, 8, 3), dtype=np.uint8))[0] < 0.01
