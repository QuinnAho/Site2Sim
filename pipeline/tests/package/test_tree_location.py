"""lane tl: the tree mix follows the location. A, the form term: a candidate's share is times
exp(-(ln(r_v / r_t) / form_sigma)^2). B, preference groups: a species draws from its first group with a
candidate in the band, and with none in any group the nearest by scale across all of them.

measured in lane tl step 1 (bounds with foliage, height and mean width, m): pack oak B 15.01 / 5.43,
C 13.09 / 6.09, grown V1 11.91 / 5.49, V2 13.92 / 4.74, S3 16.22 / 6.71. beech A 26.22, B 20.76, C 7.94,
D 5.76. maple A 12.91, B 15.30, C 6.16, D 2.58. pine A 27.26, B 29.96, C 14.61, D 12.00.
"""

import copy
import json
import math

import numpy as np
import pytest

from site2sim.process import tree_assets as A
from site2sim.process import tree_place as P
from site2sim.process.land_use_rules import RulesError, default_rules, load_rules, rules_problems, use_rules

BAND = (0.8, 1.25)


def flat(e, n):
    return np.zeros_like(e)


def test_the_form_fit_is_1_on_a_match_and_falls_off_the_same_both_ways():
    # ln 2 / 0.25 = 2.7726, squared 7.6872, exp(-7.6872) = 4.586e-4, for twice and for half as wide
    got = P.form_fit(np.array([0.4]), np.array([0.4, 0.8, 0.2]), 0.25)
    print(got)
    assert got[0, 0] == 1.0
    assert math.isclose(got[0, 1], 4.586e-4, rel_tol=1e-3)
    assert math.isclose(got[0, 2], got[0, 1], rel_tol=1e-12)


def test_the_fit_scales_each_candidates_share():
    # one row, variants of 10 and 12 m, an 11 m tree: both in the band, 0.5 each. fit 1 and 3 gives 0.5 and
    # 1.5, so 0.25 and 0.75: u 0.24 takes the first, 0.26 and 0.99 the second. with no fit, floor(u * 2)
    bounds, u = np.array([10.0, 12.0]), np.array([0.24, 0.26, 0.99])
    fit = np.tile([1.0, 3.0], (3, 1))
    got = P.choose_variant(np.full(3, 11.0), bounds, u, BAND, fit=fit)
    plain = P.choose_variant(np.full(3, 11.0), bounds, u, BAND)
    print("fit", got, "plain", plain)
    assert got.tolist() == [0, 1, 1] and plain.tolist() == [0, 0, 1]


def test_the_first_group_with_a_candidate_wins_and_size_wins_when_none_has_one():
    # row 0 a 10 m variant, row 1 an 11 m one. rank [0, 1]: row 0 first
    bounds, row_of, w = np.array([10.0, 11.0]), np.array([0, 1]), np.ones((1, 2))
    first = np.array([[0, 1]])
    pick = lambda h, rank, u=0.0: int(P.choose_variant(  # noqa: E731
        np.array([h]), bounds, np.array([u]), BAND, row_of, w, rank)[0])
    # 11 m: 10 m at 1.1 is in group 0, so never the 11 m one whatever the draw
    assert pick(11.0, first, 0.0) == 0 and pick(11.0, first, 0.99) == 0
    # 13 m: 10 m at 1.3 is out, 11 m at 1.18 is in group 1
    assert pick(13.0, first) == 1
    # rank [1, 0], 9 m: 11 m at 0.818 is in the preferred group, though 10 m at 0.9 is nearer scale 1
    assert pick(9.0, np.array([[1, 0]])) == 1
    # 7 m: 0.7 and 0.636, none in the band. the nearest is the 10 m one, in the second group: size wins
    assert pick(7.0, np.array([[1, 0]])) == 0
    print("groups ok")


def test_a_group_whose_rows_weigh_0_is_passed_over():
    # rows as above, row 0 at weight 0: an 11 m tree with row 0 first takes the 11 m one
    got = P.choose_variant(np.array([11.0]), np.array([10.0, 11.0]), np.zeros(1), BAND, np.array([0, 1]),
                           np.array([[0.0, 1.0]]), np.array([[0, 1]]))
    assert got.tolist() == [1]


def species_draws(h, species, n=200, seed=3):
    p = P.place(np.full(n, h), np.full(n, 0.2 * h), [species] * n, np.zeros(n), np.zeros(n), seed, flat)
    return sorted(set(p.variant.tolist()))


def test_each_species_takes_its_own_stand_in_where_one_fits_and_the_oaks_where_none_does():
    # beech 22 m: beech B 1.060 and A 0.839 are in the band
    assert species_draws(22.0, "beech") == ["european_beech_a", "european_beech_b"]
    # pine 13 m: pine C 0.890 and D 1.083
    assert species_draws(13.0, "pine") == ["baltic_pine_c", "baltic_pine_d"]
    # maple 14 m: maple A 1.084 and B 0.915
    assert species_draws(14.0, "maple") == ["norway_maple_a", "norway_maple_b"]
    # maple 20 m: maple B 1.307 and A 1.549 are out, so the oaks: pack A 1.124, grown S4 1.140, V5 1.022,
    # V6 0.926, S3 1.233, S7b 0.806
    got = species_draws(20.0, "maple")
    print("maple 20 m", got)
    assert all(v.startswith(("english_oak", "grown_oak")) for v in got) and "grown_oak_v5" in got
    # oak and hickory never take a stand-in
    for s in ("oak", "hickory"):
        assert all(v.startswith(("english_oak", "grown_oak")) for v in species_draws(22.0, s)), s


def test_the_form_term_moves_the_draw_toward_the_trees_own_shape():
    # a 14 m oak: candidates pack B (r_v 5.43 / 15.01 = 0.362) and C (0.465) at 0.25 each, grown V1 (0.461),
    # V2 (0.341) and S3 (0.414) at 1/6 each. with crown width over height 0.30 the fits are about 0.571,
    # 0.046, 0.052, 0.774 and 0.192, so the shares are about B 0.441, C 0.036, V1 0.027, V2 0.398, S3 0.099
    n, h = 20_000, 14.0
    names = ["english_oak_b", "english_oak_c", "grown_oak_v1", "grown_oak_v2", "grown_oak_s3"]
    rv = np.array([5.43 / 15.01, 6.09 / 13.09, 5.49 / 11.91, 4.74 / 13.92, 6.71 / 16.22])
    base = np.array([0.25, 0.25, 1 / 6, 1 / 6, 1 / 6])

    def share(rt):
        p = base * np.exp(-((np.log(rv / rt) / 0.25) ** 2))
        return p / p.sum()

    for rt in (0.30, 0.45):
        crown = np.full(n, rt * h / 2)
        got = P.place(np.full(n, h), crown, ["oak"] * n, np.zeros(n), np.zeros(n), 1, flat).variant
        freq = np.array([np.mean(got == v) for v in names])
        print("r_t", rt, "want", share(rt).round(3), "got", freq.round(3))
        assert set(got.tolist()) <= set(names)
        assert np.allclose(freq, share(rt), atol=0.015)
    assert np.allclose(share(0.30), [0.441, 0.036, 0.027, 0.398, 0.099], atol=0.002)


def with_trees(edit):
    d = copy.deepcopy(default_rules())
    edit(d["trees"])
    return d


OAKS = ["english_oak", "grown_oak"]


@pytest.mark.parametrize("edit, key", [
    (lambda t: t["species"].update(maple=[["norway_maple", "english_oak"], OAKS]), "trees.species.maple.1.0"),
    (lambda t: t["species"].update(maple=[["norway_maple", "ghost"], OAKS]), "trees.species.maple.0.1"),
    (lambda t: t["assets"]["grown_oak"]["variants"]["grown_oak_v1"].pop("width_m"),
     "trees.assets.grown_oak.variants.grown_oak_v1.width_m"),
])
def test_each_bad_group_or_missing_width_names_its_key(edit, key):
    got = rules_problems(with_trees(edit))
    print(key, got)
    assert any(k == key for k, _ in got)


def test_the_default_file_is_clean_and_a_width_is_needed_only_with_form_sigma():
    assert rules_problems(default_rules()) == []

    def no_width_no_form(t):
        t["assets"]["grown_oak"]["variants"]["grown_oak_v1"].pop("width_m")
        t.pop("form_sigma")
    assert rules_problems(with_trees(no_width_no_form)) == []

    # a row at weight 0 everywhere is never drawn, so it needs no width
    def unused_without_width(t):
        t["assets"]["baltic_pine"]["variants"]["baltic_pine_a"].pop("width_m")
        t["species"]["pine"] = [OAKS]
        t["mix"][0]["weights"]["baltic_pine"] = 0.0
    assert rules_problems(with_trees(unused_without_width)) == []


def test_a_list_mixing_rows_and_groups_fails_at_load(tmp_path):
    d = with_trees(lambda t: t["species"].update(maple=["norway_maple", OAKS]))
    f = tmp_path / "mixed.json"
    f.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(RulesError, match=r"mixed\.json") as e:
        load_rules(f)
    print(e.value)


def test_a_plain_list_is_one_group_and_no_form_sigma_is_no_form_term():
    def plain(t):
        t["species"]["maple"] = ["norway_maple", "english_oak"]
        t.pop("form_sigma")
    with use_rules(with_trees(plain)):
        assert A.SPECIES_GROUPS["maple"] == [["english_oak", "norway_maple"]] and A.FORM_SIGMA is None
        ranks = A.row_ranks(["maple", "oak"])
    # rows in table order: english_oak, grown_oak, european_beech, norway_maple, baltic_pine. a row outside
    # the species is past its last group
    print(ranks)
    assert ranks.tolist() == [[0, 1, 1, 0, 1], [0, 0, 1, 1, 1]]
    assert A.FORM_SIGMA == 0.25
