"""lane gp step 4 part 1: the two terrain fields, cliff_foot and channel, worked out by hand on tiny grids,
the named field factors of the cover model, and the four new groups' rows."""

import copy

import numpy as np
import pytest

from site2sim.process import ground_cover as C
from site2sim.process import ground_cover_tuning as T
from site2sim.process import score_channel as CH
from site2sim.process import score_cliff_foot as CF
from site2sim.process.land_use_rules import RulesError, check_rules, default_rules
from site2sim.process.moisture import mfd_accumulation
from site2sim.validate import field_checks as FC

# the seven groups of step 3 part 1, by name
OLD = ("lawn", "rough_grass", "floor_fern", "floor_forb", "ridge_heath", "wet_edge", "moss")


def cliff_profile():
    """a profile across x, rows alike. plateau 10 m high at x 0..2, one cliff cell at x 3 (6 m), ground at 2 m
    from x 4 to 8. pitch 1 m."""
    h = np.tile(np.array([10, 10, 10, 6, 2, 2, 2, 2, 2], float), (3, 1))
    steep = np.ones((3, 9), np.uint8)
    steep[:, 3] = 3
    return steep, h


def test_cliff_foot_by_hand_ground_below_scores_and_above_is_zero():
    steep, h = cliff_profile()
    got = CF.cliff_foot(steep, h, 1.0, reach_m=4.0)
    print(np.round(got[1], 3))
    # above the wall (x 0..2) is higher than the cliff cell: 0. the cliff cell itself: 0.
    # below: distance 1, 2, 3, 4, 5 gives 1 - d/4 = 0.75, 0.5, 0.25, 0, 0
    assert np.allclose(got[1], [0, 0, 0, 0, 0.75, 0.5, 0.25, 0, 0])
    assert got.dtype == np.float32


def test_cliff_foot_no_cliff_is_all_zero():
    steep = np.ones((3, 3), np.uint8)
    assert not CF.cliff_foot(steep, np.zeros((3, 3)), 1.0).any()


def test_cliff_foot_uses_the_pitch():
    steep, h = cliff_profile()
    # a 2 m pitch doubles every distance: 2, 4, 6 m of a 4 m reach give 0.5, 0, 0
    got = CF.cliff_foot(steep, h, 2.0, reach_m=4.0)
    assert np.allclose(got[1, 4:7], [0.5, 0.0, 0.0])


def test_cliff_foot_check_passes_the_field_and_fails_a_value_above_the_wall():
    steep, h = cliff_profile()
    good = CF.cliff_foot(steep, h, 1.0, reach_m=4.0)
    assert FC.cliff_foot_problems(good, steep, h, 1.0, reach_m=4.0) == []
    bad = good.copy()
    bad[1, 1] = 0.8  # above the wall
    out = FC.cliff_foot_problems(bad, steep, h, 1.0, reach_m=4.0)
    print(out)
    assert len(out) == 1 and "not lower" in out[0]
    far = good.copy()
    far[1, 8] = 0.2  # 5 m out, past the 4 m reach
    assert any("or more from a cliff" in p for p in FC.cliff_foot_problems(far, steep, h, 1.0, reach_m=4.0))


def v_valley(rows=6, cols=5):
    """a tilted V: z = |c - 2| + 0.5 * (rows - 1 - r), so it falls 0.5 m a row to the south and 1 m a column
    away from the floor at column 2. cell 1 m."""
    r, c = np.mgrid[0:rows, 0:cols]
    return np.abs(c - 2) + 0.5 * (rows - 1 - r)


def test_mfd_on_the_v_valley_by_hand():
    # a cross section: each side cell has one lower neighbour, the floor, so it sends all of its one cell
    assert np.allclose(mfd_accumulation(np.array([[1.0, 0.0, 1.0]]), 1.0, 1.1), [[1, 3, 1]])
    z = v_valley()
    acc = mfd_accumulation(z, 1.0, 1.1)
    print(np.round(acc, 3))
    # the one lowest cell, the floor at the south end, is where all 30 cells of water end
    assert acc[-1, 2] == pytest.approx(30.0)
    # the floor collects more than the sides in every row, and the field is a mirror image
    assert (acc[:, 2] > acc[:, 0]).all()
    assert np.allclose(acc, acc[:, ::-1])


def test_channel_cells_follow_the_floor_and_are_mirror_symmetric():
    z = v_valley()
    # 12 cells of catchment at 1 m a side is 12 m2 = 0.0012 ha
    cells = CH.channel_cells(z, 1.0, area_ha=0.0012)
    print(cells.astype(int))
    assert cells[:, 2].any() and cells[-1, 2]
    assert not cells[:, 0].any() and not cells[:, 4].any()
    assert np.array_equal(cells, cells[:, ::-1])
    # tilt it the other way and the water runs north: the channel's most downstream cell moves to row 0
    up = CH.channel_cells(z[::-1], 1.0, area_ha=0.0012)
    assert up[0, 2] and np.array_equal(up, cells[::-1])


def test_falloff_is_one_on_the_cells_and_falls_to_zero():
    cells = np.zeros((1, 9), bool)
    cells[0, 0] = True
    f = CH.falloff(cells, 1.0, falloff_m=4.0)
    assert np.allclose(f[0], [1, 0.75, 0.5, 0.25, 0, 0, 0, 0, 0])


def test_channel_is_zero_outside_the_bound_and_all_zero_with_no_lines():
    z = np.repeat(v_valley(8, 8)[::1], 2, axis=0).repeat(2, axis=1)  # 16 x 16 at 1 m, 2 m cells of the same V
    zone = np.zeros(z.shape, bool)
    zone[:, :8] = True
    got = CH.channel(z, 1.0, zone)
    assert got.dtype == np.float32
    assert not got[:, 8:].any()
    assert CH.channel(z, 1.0, None).max() == 0.0
    assert FC.channel_problems(got, zone) == []
    assert any("outside the bound" in p for p in FC.channel_problems(np.ones_like(got), zone))


def test_mean_offset_by_hand():
    ch = np.zeros((1, 10), bool)
    ch[0, [2, 4]] = True
    line = np.zeros((1, 10), bool)
    line[0, 0] = True
    assert FC.mean_offset_m(ch, line, 1.0) == pytest.approx(3.0)  # 2 and 4 m
    assert FC.mean_offset_m(ch, np.zeros_like(line), 1.0) is None


# the named field factors of the model

def tiny(fields):
    w = {"a": np.full((1, 5), 255, np.uint8)}
    z = np.zeros((1, 5))
    codes = np.zeros((1, 5), np.uint8)
    row = {"route": "pcg", "layers": ["a"], "light": [1, 1, 1], "wet": [1, 1, 1], "steep": [1, 1, 1, 1],
           "fields": {"cliff_foot": [0.0, 0.3, 1.0]}}
    return row, w, z, codes, fields


def test_field_factor_is_linear_between_0_half_and_1_by_hand():
    got = C.field_factor(np.array([0.0, 0.25, 0.5, 0.75, 1.0]), [0.0, 0.3, 1.0])
    # 0, halfway to 0.3, 0.3, halfway from 0.3 to 1, 1
    assert np.allclose(got, [0.0, 0.15, 0.3, 0.65, 1.0])


def test_a_group_with_a_field_is_multiplied_by_it():
    row, w, z, codes, _ = tiny(None)
    f = {"cliff_foot": np.array([[0.0, 0.25, 0.5, 0.75, 1.0]])}
    got = C.group_cover(row, w, codes, z, codes, None, f)
    assert np.allclose(got, [[0.0, 0.15, 0.3, 0.65, 1.0]])


def test_a_named_field_that_is_missing_is_an_error_not_a_one():
    row, w, z, codes, _ = tiny(None)
    with pytest.raises(ValueError, match="cliff_foot"):
        C.group_cover(row, w, codes, z, codes, None, {"channel": np.zeros((1, 5))})
    with pytest.raises(ValueError):
        C.group_cover(row, w, codes, z, codes, None, None)


def test_a_group_with_no_field_is_exactly_as_before_whatever_fields_are_given():
    groups = {g: T.GROUPS[g] for g in OLD}
    assert not any("fields" in r for r in groups.values())
    rng = np.random.default_rng(3)
    shape = (30, 30)
    weights = {n: rng.integers(0, 256, shape).astype(np.uint8)
               for n in ("grass", "forest_floor", "rock", "bare_soil", "water_bed")}
    light, steep = rng.integers(0, 3, shape), rng.integers(0, 4, shape)
    wet, op = rng.random(shape), rng.integers(0, 5, shape)
    # the step 3 formula written out here, with nothing about fields in it
    for g, row in groups.items():
        bound = np.clip(sum(weights[n].astype(float) for n in row["layers"]) / 255, 0, 1)
        want = bound * np.asarray(row["light"])[light] * np.interp(wet, (0, 0.5, 1), row["wet"]) \
            * np.asarray(row["steep"])[steep]
        if "open" in row:
            has = op > 0
            want = want * np.where(has, np.asarray(row["open"])[np.clip(op - 1, 0, 3)], 1.0)
        want = np.where(bound > 0, np.clip(want, 0, 1), 0.0)
        fields = {"cliff_foot": rng.random(shape), "channel": rng.random(shape)}
        a = C.to_8bit(C.group_cover(row, weights, light, wet, steep, op))
        b = C.to_8bit(C.group_cover(row, weights, light, wet, steep, op, fields))
        assert np.array_equal(a, C.to_8bit(want)), g
        assert np.array_equal(a, b), g


def test_the_rule_file_has_the_four_groups_after_the_old_seven():
    order = list(T.GROUPS)
    assert tuple(order[:7]) == OLD
    assert order[7:] == ["talus_near", "talus_apron", "stream_stones", "litter", "leaf_litter"]
    assert T.files_needed() == 3 and T.channel_of("litter") == (2, "b")
    assert T.GROUPS["talus_near"]["fields"] == {"cliff_foot": [0.0, 0.3, 1.0]}
    assert T.GROUPS["stream_stones"]["fields"] == {"channel": [0.0, 0.6, 1.0]}
    assert "fields" not in T.GROUPS["litter"]
    assert all(T.GROUPS[g]["route"] == "pcg" for g in order[7:11])
    # the leaf litter moved to its own grass type group, leaf_litter, in lane gp step 3 part 2
    assert T.GROUPS["leaf_litter"]["route"] == "grass_type"
    assert T.CLASSES["litter_leaves"]["branch"] == "grass"
    for n in ("talus_boulder", "talus_rubble", "apron_rubble", "apron_mossy_stones", "apron_pebbles",
              "stream_pebbles", "stream_mossy_stones", "litter_branches"):
        c = T.CLASSES[n]
        assert c["enabled"] and c["scan_id"] and c["branch"] == "ground_plants"
        assert c["group"] in order[7:]


def test_the_schema_takes_the_rules_and_refuses_an_unknown_field():
    check_rules(default_rules(), "test")
    bad = copy.deepcopy(default_rules())  # the default is shared, never edited in place
    bad["ground_cover"]["groups"]["talus_near"]["fields"]["rain"] = [0, 0.5, 1]
    with pytest.raises(RulesError):
        check_rules(bad, "test")
