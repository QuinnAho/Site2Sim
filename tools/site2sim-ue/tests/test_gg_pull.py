"""part h, the hue pull: its rule, the shader's maths and the pick of k. no unreal. expected values worked by
hand in each test's comment."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_colour as C  # noqa: E402

W = [0.2126, 0.7152, 0.0722]
# the recipe lives with the build since block 3 prep
PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
TILE = json.loads((PLUGIN / "site2sim_build" / "gg_tile.json").read_text(encoding="utf-8"))
TARGETS = {"hue": 0.7672, "light": 0.8688}


def test_rule_on_round_numbers():
    # Ys = 0.2 * 0.2126 + 0.1 * 0.7152 + 0.1 * 0.0722 = 0.12126, Yt = 0.1
    # unit = 0.2 / 0.12126 = 1.6493, 0.1 / 0.12126 = 0.8247, gain = 0.12126 / 0.1 = 1.2126
    got = C.pull_rule([0.2, 0.1, 0.1], [0.1, 0.1, 0.1], W)
    print(got)
    assert got == {"target": [0.2, 0.1, 0.1], "unit": [1.6493, 0.8247, 0.8247], "gain": 1.2126}


def test_rule_on_the_measured_means():
    # surface 0.20641, 0.15391, 0.09256: Ys = 0.043883 + 0.110076 + 0.006683 = 0.160642
    # tile 0.17495, 0.14248, 0.05762: Yt = 0.037194 + 0.101902 + 0.004160 = 0.143256
    # unit = 1.2849, 0.9581, 0.5762, gain = 0.160642 / 0.143256 = 1.1214
    got = C.pull_rule([0.20641, 0.15391, 0.09256], [0.17495, 0.14248, 0.05762], W)
    print(got)
    assert got["unit"] == [1.2849, 0.9581, 0.5762]
    assert got["gain"] == 1.1214


def test_the_data_holds_the_rules_numbers():
    p = TILE["pull"]
    got = C.pull_rule(p["surface_mean_linear_rgb"], p["tile_mean_linear_rgb"], p["luma_w"])
    print(got, p["unit"], p["gain"])
    assert got["unit"] == p["unit"] and got["gain"] == p["gain"]


def test_k_zero_and_gain_one_leave_the_leaf_as_it_is():
    base = np.array([[0.3, 0.2, 0.05], [0.1, 0.15, 0.02]])
    got = C.pull(base, 0.0, [1.2849, 0.9581, 0.5762], 1.0, W)
    print(got)
    assert np.allclose(got, base)


def test_half_a_pull_of_pure_red_toward_grey():
    # Y of (1, 0, 0) is 0.2126, the grey of that Y is (0.2126, 0.2126, 0.2126), halfway is
    # (0.6063, 0.1063, 0.1063), and gain 2 doubles it
    got = C.pull(np.array([1.0, 0.0, 0.0]), 0.5, [1.0, 1.0, 1.0], 2.0, W)
    print(got)
    assert got == pytest.approx([1.2126, 0.2126, 0.2126])


def test_every_k_keeps_each_leafs_luminance_times_the_gain():
    # unit has luminance 1, so Y * unit has the leaf's own Y, and so has any lerp of the two: out Y = Y * gain
    unit = C.pull_rule([0.20641, 0.15391, 0.09256], [0.17495, 0.14248, 0.05762], W)["unit"]
    base = np.array([[0.3, 0.2, 0.05], [0.05, 0.12, 0.01], [0.2, 0.1, 0.15]])
    for k in (0.25, 0.5, 1.0):
        out = C.pull(base, k, unit, 1.1214, W)
        print(k, out @ W, base @ W * 1.1214)
        assert out @ W == pytest.approx(base @ W * 1.1214, rel=2e-4)


def test_a_full_pull_lands_every_leaf_on_one_hue():
    # k 1: every leaf is Y * unit * gain, so all share the surface's ratios 0.20641 : 0.15391 : 0.09256
    unit = [1.2849, 0.9581, 0.5762]
    out = C.pull(np.array([[0.3, 0.2, 0.05], [0.05, 0.12, 0.01]]), 1.0, unit, 1.0, W)
    ratios = out / out[:, :1]
    print(ratios)
    assert np.allclose(ratios, [1.0, 0.15391 / 0.20641, 0.09256 / 0.20641], atol=1e-3)


def row(k, *reads):
    return {"k": k, "reads": {f"p{i}": {"gap": g, "mix": {"hue": h, "light": li}}
                              for i, (g, h, li) in enumerate(reads)}}


def test_the_lowest_k_that_passes_every_pose_is_the_pick():
    # 0.5 fails hue at the second pose, 0.75 and 1.0 pass both, so 0.75. the one extra try is 0.625
    rows = [row(0.5, (3.0, 0.8, 0.9), (3.0, 0.7, 0.9)), row(0.75, (2.0, 0.8, 0.9), (2.5, 0.78, 0.88)),
            row(1.0, (1.0, 0.9, 0.9), (1.0, 0.9, 0.9))]
    pick = C.pick_k(rows, TARGETS, 5.0)
    print(pick, C.between_k(rows, pick))
    assert pick == 0.75
    assert C.between_k(rows, pick) == 0.625


def test_a_gap_over_the_limit_fails_a_k_whose_mix_passes():
    # 0.5 has the mix but a gap of 5.5, so 1.0 is the pick, and the extra try is 0.75
    rows = [row(0.5, (5.5, 0.9, 0.9)), row(1.0, (4.0, 0.9, 0.9))]
    pick = C.pick_k(rows, TARGETS, 5.0)
    print(pick, C.between_k(rows, pick))
    assert pick == 1.0 and C.between_k(rows, pick) == 0.75


def test_no_pick_when_light_fails_everywhere():
    rows = [row(k, (1.0, 0.9, 0.8)) for k in (0.5, 0.75, 1.0)]
    print(C.pick_k(rows, TARGETS, 5.0))
    assert C.pick_k(rows, TARGETS, 5.0) is None
    assert C.between_k(rows, None) is None


def test_no_extra_try_when_the_lowest_k_already_passes():
    rows = [row(0.5, (1.0, 0.9, 0.9)), row(1.0, (1.0, 0.9, 0.9))]
    print(C.between_k(rows, C.pick_k(rows, TARGETS, 5.0)))
    assert C.between_k(rows, C.pick_k(rows, TARGETS, 5.0)) is None


def test_distance_k_ramps_from_near_to_far():
    # near 800 cm, far 1600 cm, k 1: worked by hand, 400 -> 0, 800 -> 0, 1200 -> 0.5, 1400 -> 0.75, 2000 -> 1
    got = C.distance_k([400.0, 800.0, 1200.0, 1400.0, 2000.0], 800.0, 1600.0, 1.0)
    print(got)
    assert np.allclose(got, [0.0, 0.0, 0.5, 0.75, 1.0])
    # k 0.6 scales the whole ramp: 1200 -> 0.3
    assert C.distance_k(1200.0, 800.0, 1600.0, 0.6) == pytest.approx(0.3)


def test_distance_k_refuses_far_before_near():
    with pytest.raises(ValueError) as e:
        C.distance_k(1000.0, 1600.0, 800.0, 1.0)
    print("refused:", e.value)
