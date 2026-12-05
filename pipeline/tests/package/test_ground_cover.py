"""lane gp step 3 part 1: the cover model on a 4 x 4 example worked out by hand, the rule rows, and the
8-bit and patch helpers."""

import numpy as np
import pytest

from site2sim.process import ground_cover as C
from site2sim.process import ground_cover_tuning as T
from site2sim.process.land_use_rules import RulesError, check_rules, default_rules

ROW = {"route": "pcg", "layers": ["a", "b"], "light": [1.0, 0.5, 0.25], "wet": [0.2, 0.6, 1.0],
       "steep": [1.0, 0.8, 0.2, 0.0], "open": [1.0, 0.5, 0.25, 0.0]}


def example():
    """a 4 x 4 site. the group sits on layers a and b. cells not named below have bound 0."""
    a = np.zeros((4, 4), np.uint8)
    b = np.zeros((4, 4), np.uint8)
    a[0, 0], a[0, 2], b[0, 2] = 255, 128, 127   # bound 1 and 1 (two layers add)
    a[2, 0], a[2, 1] = 255, 255                  # bound 1, 1
    a[3, 0] = 51                                 # bound 0.2
    a[3, 3], b[3, 3] = 102, 153                  # bound 1
    light = np.zeros((4, 4), np.uint8)
    wet = np.zeros((4, 4))
    steep = np.zeros((4, 4), np.uint8)
    op = np.zeros((4, 4), np.uint8)
    light[0, 2], wet[0, 2] = 2, 1.0                                   # closed, wettest
    light[0, 1], wet[0, 1], steep[0, 1] = 0, 1.0, 0                   # bound 0, every factor 1
    light[2, 0], wet[2, 0], steep[2, 0], op[2, 0] = 1, 0.5, 1, 1      # edge, mid, slope, open grass
    light[2, 1], wet[2, 1], steep[2, 1] = 0, 0.25, 3                  # cliff
    wet[3, 0], steep[3, 0], op[3, 0] = 0.75, 2, 2                     # talus, bare
    light[3, 3], wet[3, 3], op[3, 3] = 1, 1.0, 4                      # water
    return {"a": a, "b": b}, light, wet, steep, op


# by hand, cover = bound * light * wet * steep * open
WANT = np.zeros((4, 4))
WANT[0, 0] = 1 * 1.0 * 0.2 * 1.0 * 1.0        # gap, dry
WANT[0, 2] = 1 * 0.25 * 1.0 * 1.0 * 1.0       # closed, wet 1
WANT[2, 0] = 1 * 0.5 * 0.6 * 0.8 * 1.0        # edge, wet 0.5, slope, open grass 1 = 0.24
WANT[2, 1] = 1 * 1.0 * 0.4 * 0.0 * 1.0        # wet 0.25 is 0.4, cliff gives 0
WANT[3, 0] = 0.2 * 1.0 * 0.8 * 0.2 * 0.5      # bound 0.2, wet 0.75 is 0.8, talus, open bare = 0.016
WANT[3, 3] = 1 * 0.5 * 1.0 * 1.0 * 0.0        # water 0


def test_the_example_cover_by_hand():
    w, light, wet, steep, op = example()
    got = C.group_cover(ROW, w, light, wet, steep, op)
    print(np.round(got, 4))
    assert np.allclose(got, WANT, atol=1e-12)
    assert abs(got[2, 0] - 0.24) < 1e-12 and abs(got[3, 0] - 0.016) < 1e-12


def test_cover_is_exactly_zero_where_bound_is_zero():
    w, light, wet, steep, op = example()
    got = C.group_cover(ROW, w, light, wet, steep, op)
    bound = C.bound_of(w, ROW["layers"])
    assert (got[bound == 0] == 0.0).all()
    assert bound[0, 1] == 0 and got[0, 1] == 0.0  # every factor 1 there, still 0
    # the loudest factors everywhere do not lift it
    big = {**ROW, "light": [1, 1, 1], "wet": [1, 1, 1], "steep": [1, 1, 1, 1], "open": [1, 1, 1, 1]}
    assert (C.group_cover(big, w, light, wet, steep, op)[bound == 0] == 0.0).all()
    assert (C.group_cover(big, w, light, wet, steep, op) <= bound + 1e-12).all()


def test_open_is_optional_and_only_where_a_cell_has_a_class():
    w, light, wet, steep, op = example()
    no_open = {k: v for k, v in ROW.items() if k != "open"}
    got = C.group_cover(no_open, w, light, wet, steep, op)
    assert abs(got[3, 0] - 0.2 * 0.8 * 0.2) < 1e-12 and abs(got[3, 3] - 0.5) < 1e-12
    # no open map given: the same
    assert np.allclose(C.group_cover(ROW, w, light, wet, steep, None), got)
    # code 0 is no data and leaves the cover alone
    assert abs(C.group_cover(ROW, w, light, wet, steep, op)[0, 0] - 0.2) < 1e-12


def test_a_class_code_outside_the_table_is_an_error():
    with pytest.raises(ValueError):
        C.class_factor(np.array([0, 3]), [1.0, 0.5, 0.25])
    with pytest.raises(ValueError):
        C.open_factor(np.array([5]), [1, 1, 1, 1])


def test_wet_is_a_straight_line_and_nan_is_dry():
    f = C.wet_factor(np.array([0.0, 0.25, 0.5, 0.75, 1.0, np.nan, 2.0]), [0.2, 0.6, 1.0])
    assert np.allclose(f, [0.2, 0.4, 0.6, 0.8, 1.0, 0.2, 1.0])


def test_8bit_round_trip_and_stats():
    c = np.array([[0.0, 0.2, 0.5], [0.51, 1.0, 0.016]])
    img = C.to_8bit(c)
    assert img.dtype == np.uint8 and img.tolist() == [[0, 51, 128], [130, 255, 4]]
    assert np.abs(C.from_8bit(img) - c).max() <= 0.5 / 255 + 1e-12
    s = C.group_stats(img)
    # 128/255 = 0.502 is over a half, 51 is not
    assert s["share_over_half"] == pytest.approx(3 / 6)
    assert s["mean_cover"] == pytest.approx(C.from_8bit(img).mean())


def test_expected_counts_and_the_patch_mask():
    img = np.full((4, 4), 255, np.uint8)
    # 16 cells of 2 m, cover 1, 0.5 per m2: 16 * 4 * 0.5 = 32
    assert C.expected_counts(img, 0.5, 2.0) == pytest.approx(32.0)
    # the patch holds columns 1 and 2 and rows 0 to 2 (x 100 to 300 cm, y 0 to 300 cm), half open
    patch = {"x_min_cm": 100.0, "x_max_cm": 300.0, "y_min_cm": 0.0, "y_max_cm": 300.0}
    m = C.patch_mask((4, 4), (0.0, 0.0), 100.0, patch)
    assert m.sum() == 6 and m[:3, 1:3].all()
    assert C.expected_counts(img, 1.0, 1.0, m) == pytest.approx(6.0)
    assert C.patch_mask((4, 4), (0.0, 0.0), 100.0, None).all()


def test_the_default_rows():
    assert list(T.GROUPS) == ["lawn", "rough_grass", "floor_fern", "floor_forb", "ridge_heath", "wet_edge",
                              "moss", "talus_near", "talus_apron", "stream_stones", "litter", "leaf_litter"]
    assert T.files_needed() == 3
    assert T.channel_of("floor_forb") == (0, "a") and T.channel_of("moss") == (1, "b")
    for name, g in T.GROUPS.items():
        assert all(0 <= x <= 1 for k in ("light", "wet", "steep", "open") for x in g.get(k, [])), name
    for name, c in T.CLASSES.items():
        assert c["group"] in T.GROUPS, name
        if c["scan_id"] is None:
            assert not c["enabled"], name
        if c["enabled"]:
            assert c["published"] and c["listing"] and c["source"] and c["license"], name
    assert not T.CLASSES["clover"]["enabled"]
    assert {n for n, c in T.CLASSES.items() if c["kind"] == "megaplant"} == {"wood_anemone", "bilberry",
                                                                               "small_balsam"}


def _with(mut):
    import copy

    d = copy.deepcopy(default_rules())
    mut(d["ground_cover"])
    return d


def test_the_loader_says_which_key_broke():
    check_rules(default_rules(), "default")
    cases = [
        (lambda c: c["groups"]["lawn"].update(layers=["moss_bed"]), "ground_cover.groups.lawn.layers.0"),
        (lambda c: c["classes"]["lady_fern"].update(group="nope"), "ground_cover.classes.lady_fern.group"),
        (lambda c: c["classes"]["violet_wood_sorrel"].update(enabled=True),
         "ground_cover.classes.violet_wood_sorrel.enabled"),
        (lambda c: c["classes"]["bilberry"].update(branch="grass"), "ground_cover.classes.bilberry.branch"),
        (lambda c: c["groups"]["lawn"].update(light=[1.0, 2.0, 0.5]), "ground_cover.groups.lawn.light.1"),
        (lambda c: c["classes"]["tall_grass"].update(cull_m=[100.0, 50.0]),
         "ground_cover.classes.tall_grass.cull_m"),
    ]
    for mut, key in cases:
        with pytest.raises(RulesError) as e:
            check_rules(_with(mut), "x")
        print(key, "->", e.value)
        assert key in str(e.value)
