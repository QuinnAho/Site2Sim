"""lane tm: the tree mix. the weighted pick worked by hand, the band edges, the fallback, one row drawn as
before the mix, the mix by height, each bad mix named by its key, and a pack-only file giving the golden
site's trees.csv and build.json as they were before the grown row.

the pack oak's bounds heights: A 17.79, B 15.01, C 13.09, D 8.45 m. the grown oaks': V1 11.91, V2 13.92,
S3 16.22, S4 17.55, V5 19.56, V6 21.59, S7b 24.82, S8b 27.75 m.
"""

import copy
import json

import numpy as np
import pytest
from pkg_helpers import GOLDEN, golden_sites

from site2sim.process import crown_tuning, run_process
from site2sim.process import tree_assets as A
from site2sim.process import tree_place as P
from site2sim.process.land_use_rules import RulesError, default_rules, load_rules, rules_problems, use_rules
from site2sim.request import load_request

PACK = np.array([17.79, 15.01, 13.09, 8.45])
OLD_BAND = (0.75, 1.6)
PACK_ONLY = GOLDEN / "pack_only"


def old_choose(height_m, bounds_m, u):
    """the pick as it was before the mix, copied from main, band 0.75 to 1.6."""
    ratio = np.asarray(height_m, np.float64)[:, None] / np.asarray(bounds_m, np.float64)[None, :]
    cand = (ratio >= 0.75) & (ratio <= 1.6)
    count = cand.sum(axis=1)
    pick = np.minimum((u * count).astype(np.int64), np.maximum(count - 1, 0)) + 1
    drawn = np.argmax(cand & (np.cumsum(cand, axis=1) == pick[:, None]), axis=1)
    nearest = np.argmin(np.abs(np.log(ratio)), axis=1)
    return np.where(count > 0, drawn, nearest)


def default_mix():
    return [(m["below_m"], m["weights"]) for m in default_rules()["trees"]["mix"]]


def two_rows(w0, w1, n):
    # row 0 holds variants of 10 and 12 m, row 1 one of 11 m. an 11 m tree has ratios 1.1, 0.917 and 1.0,
    # all three inside 0.8 to 1.25
    return np.array([10.0, 12.0, 11.0]), np.array([0, 0, 1]), np.tile([w0, w1], (n, 1)).astype(float)


def test_two_rows_share_by_weight_and_split_evenly_over_their_candidates():
    # 1 to 1: row 0 gets 0.5, 0.25 each, row 1 gets 0.5. running sum 0.25, 0.5, 1.0
    u = np.array([0.0, 0.24, 0.26, 0.49, 0.51, 0.999])
    bounds, row_of, w = two_rows(1, 1, len(u))
    got = P.choose_variant(np.full(len(u), 11.0), bounds, u, (0.8, 1.25), row_of, w)
    print("1:1", got)
    assert got.tolist() == [0, 0, 1, 1, 2, 2]
    # 3 to 1: row 0 gets 0.75, 0.375 each, row 1 gets 0.25. running sum 0.375, 0.75, 1.0
    u = np.array([0.37, 0.38, 0.74, 0.76])
    bounds, row_of, w = two_rows(3, 1, len(u))
    got = P.choose_variant(np.full(len(u), 11.0), bounds, u, (0.8, 1.25), row_of, w)
    print("3:1", got)
    assert got.tolist() == [0, 1, 1, 2]


def test_the_shares_over_many_draws_match_the_weights():
    # 10,000 draws spread evenly over [0, 1): 3 to 1 gives 37.5, 37.5 and 25 percent
    u = (np.arange(10_000) + 0.5) / 10_000
    bounds, row_of, w = two_rows(3, 1, len(u))
    got = P.choose_variant(np.full(len(u), 11.0), bounds, u, (0.8, 1.25), row_of, w)
    share = np.bincount(got, minlength=3) / len(u)
    print("shares", share)
    assert np.allclose(share, [0.375, 0.375, 0.25], atol=1e-3)


def test_the_band_edges_are_inside_and_a_hair_past_them_is_not():
    # one 10 m variant and one 30 m one in a second row. 8 m is 0.8 and 12.5 m is 1.25 on the 10 m one, so it
    # is the only candidate. 7.99 m and 12.51 m have none and take the nearest by ratio, still the 10 m one
    bounds, row_of = np.array([10.0, 30.0]), np.array([0, 1])
    h = np.array([8.0, 12.5, 7.99, 12.51])
    w = np.ones((4, 2))
    got = P.choose_variant(h, bounds, np.full(4, 0.99), (0.8, 1.25), row_of, w)
    ratio = h / 10.0
    print("ratios", ratio, "picks", got)
    assert got.tolist() == [0, 0, 0, 0]
    assert ratio[0] == 0.8 and ratio[1] == 1.25
    # the 30 m one at 24 m (0.8) and 37.5 m (1.25) is the only candidate the same way
    got = P.choose_variant(np.array([24.0, 37.5]), bounds, np.zeros(2), (0.8, 1.25), row_of, np.ones((2, 2)))
    assert got.tolist() == [1, 1]


def test_with_no_candidate_the_nearest_comes_from_the_rows_with_a_weight():
    # a 40 m tree on 10 m (ratio 4) and 30 m (1.333): neither in the band. by ratio 30 m is nearer, but with
    # row 1's weight at 0 only the 10 m one is open
    bounds, row_of = np.array([10.0, 30.0]), np.array([0, 1])
    h, u = np.array([40.0]), np.zeros(1)
    both = P.choose_variant(h, bounds, u, (0.8, 1.25), row_of, np.array([[1.0, 1.0]]))
    one = P.choose_variant(h, bounds, u, (0.8, 1.25), row_of, np.array([[1.0, 0.0]]))
    print("both", both, "row 0 only", one)
    assert both.tolist() == [1] and one.tolist() == [0]


def test_one_row_with_candidates_is_drawn_exactly_as_before_the_mix():
    # 20,000 trees from 3 to 40 m with random draws. the pack row live and the grown row at 0, band 0.75 to
    # 1.6: the same pick as main's code on every tree
    rng = np.random.default_rng(5)
    h = rng.uniform(3.0, 40.0, 20_000)
    u = rng.random(20_000)
    grown = np.array([11.91, 13.92, 16.22, 17.55, 19.56, 21.59, 24.82, 27.75])
    bounds = np.concatenate([PACK, grown])
    row_of = np.array([0] * 4 + [1] * 8)
    w = np.tile([1.0, 0.0], (len(h), 1))
    got = P.choose_variant(h, bounds, u, OLD_BAND, row_of, w)
    want = old_choose(h, PACK, u)
    print("differ", int((got != want).sum()), "of", len(h))
    assert (got == want).all()


def test_both_rows_live_but_only_one_with_candidates_uses_the_old_formula():
    # 25 m under the default band: pack A is 1.405, out. grown S4 1.425 out, V5 1.278 out, V6 1.158, S7b
    # 1.007, S8b 0.901 in. three candidates of one row: floor(u * 3) picks V6, S7b, S8b in turn. with no
    # form term, which lane tl adds on top
    # a copy: default_rules is cached, and popping from it would leak into every later test
    rules = copy.deepcopy(default_rules())
    rules["trees"].pop("form_sigma")
    with use_rules(rules):
        p = P.place(np.full(3, 25.0), np.full(3, 5.0), ["oak"] * 3, np.zeros(3), np.zeros(3), 1,
                    lambda e, n: np.zeros_like(e))
        u, _ = P.draws(1, 3)
    order = ["grown_oak_v6", "grown_oak_s7b", "grown_oak_s8b"]
    want = [order[min(int(x * 3), 2)] for x in u]
    print("draws", u, "got", p.variant.tolist())
    assert p.variant.tolist() == want


def test_the_mix_changes_with_height_at_below_m():
    rules = copy.deepcopy(default_rules())
    rules["trees"]["mix"] = [{"below_m": 10.0, "weights": {"english_oak": 1.0}},
                             {"below_m": None, "weights": {"grown_oak": 2.0, "english_oak": 0.5}}]
    with use_rules(rules):
        w = A.row_weights(np.array([9.99, 10.0, 30.0]), ["oak", "oak", "pine"])
        rows = A.rows_in_use()
    print(w)
    # the stand-in rows (beech, maple, pine) have no weight in this mix, so they are 0 for every tree
    assert w.tolist() == [[1.0, 0.0, 0.0, 0.0, 0.0], [0.5, 2.0, 0.0, 0.0, 0.0], [0.5, 2.0, 0.0, 0.0, 0.0]]
    assert rows == ["english_oak", "grown_oak"]
    # back to the default after the block
    assert A.MIX == default_mix() and A.SCALE_BAND == (0.8, 1.25)


def test_a_row_at_weight_0_everywhere_is_left_out_of_build_json():
    rules = json.loads((PACK_ONLY / "rules.json").read_text(encoding="utf-8"))
    with use_rules(rules):
        block = A.assets_block()
        packs = A.packs_block(block)
    print([a["variant"] for a in block], [p["asset"] for p in packs])
    assert [a["asset"] for a in block] == ["english_oak"] * 4
    assert [p["asset"] for p in packs] == ["english_oak"]
    default = A.assets_block()
    assert len(default) == 24 and A.packs_block(default)[1]["date"] == "2026-11-29"


def bad(edit):
    d = copy.deepcopy(default_rules())
    edit(d["trees"])
    return rules_problems(d)


@pytest.mark.parametrize("edit, key", [
    (lambda t: t["mix"][0]["weights"].update(ghost=1.0), "trees.mix.0.weights.ghost"),
    (lambda t: t["mix"][0]["weights"].update(grown_oak=-1.0), "trees.mix.0.weights.grown_oak"),
    (lambda t: t["mix"][0].update(weights={"english_oak": 0.0, "grown_oak": 0.0}), "trees.mix.0.weights"),
    (lambda t: t["mix"].insert(0, {"below_m": 20.0, "weights": {"english_oak": 1.0}}) or
     t["mix"].insert(1, {"below_m": 15.0, "weights": {"english_oak": 1.0}}), "trees.mix.1.below_m"),
    (lambda t: t["mix"].insert(0, {"below_m": None, "weights": {"english_oak": 1.0}}), "trees.mix.0.below_m"),
    (lambda t: t["mix"][0].update(below_m=30.0), "trees.mix.0.below_m"),
    (lambda t: t.update(scale_band=[1.3, 0.9]), "trees.scale_band"),
    (lambda t: t["species"]["oak"].append("ghost"), "trees.species.oak.2"),
    (lambda t: t["species"].pop("pine"), "trees.species.pine"),
    (lambda t: t["species"].update(oak=["grown_oak"]) or t["mix"][0]["weights"].update(grown_oak=0.0),
     "trees.species.oak"),
])
def test_each_bad_mix_names_its_key(edit, key):
    got = bad(edit)
    print(key, got)
    assert any(k == key for k, _ in got)


def test_a_bad_mix_fails_at_load_with_the_file_and_the_key(tmp_path):
    d = copy.deepcopy(default_rules())
    d["trees"]["mix"][0]["weights"]["ghost"] = 1.0
    f = tmp_path / "ghost.json"
    f.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(RulesError, match=r"ghost\.json: trees\.mix\.0\.weights\.ghost") as e:
        load_rules(f)
    print(e.value)


def test_a_file_with_no_trees_section_takes_the_defaults():
    d = copy.deepcopy(default_rules())
    d.pop("trees")
    assert rules_problems(d) == []
    pack = json.loads((PACK_ONLY / "rules.json").read_text(encoding="utf-8"))
    with use_rules(pack):
        assert A.rows_in_use() == ["english_oak"]
        with use_rules(d):
            print(A.rows_in_use(), A.SCALE_BAND)
            assert A.rows_in_use() == list(A.ASSETS) and A.SCALE_BAND == (0.8, 1.25)


def strip(d, drop=("sha256", "data_sha256", "tools", "request_sha256")):
    if isinstance(d, dict):
        return {k: strip(v, drop) for k, v in d.items() if k not in drop}
    if isinstance(d, list):
        return [strip(v, drop) for v in d]
    return d


def test_a_pack_only_file_gives_the_golden_trees_and_build_as_before_the_mix(tmp_path, monkeypatch):
    # pack_only/ holds the golden site's trees.csv and build.json as main built them before lane tm, and the
    # pack-only rule file (english_oak 1, grown_oak 0, band 0.75 to 1.6). the
    # request's rules key changes request_sha256 by design, so that one field is left out of the build.
    # they were the tops and the fill, so the crown module is switched off (lane tc)
    monkeypatch.setattr(crown_tuning, "CROWNS_ON", False)
    req = json.loads((GOLDEN / "request.json").read_text(encoding="utf-8"))
    req["rules"] = str(PACK_ONLY / "rules.json")
    f = tmp_path / "request.json"
    f.write_text(json.dumps(req), encoding="utf-8")
    site = run_process(load_request(f), root=golden_sites(tmp_path)).site
    got_csv = (site / "unreal/trees.csv").read_bytes()
    want_csv = (PACK_ONLY / "trees.csv").read_bytes()
    got = json.loads((site / "unreal/build.json").read_text(encoding="utf-8"))
    want = json.loads((PACK_ONLY / "build.json").read_text(encoding="utf-8"))
    print("csv bytes", len(got_csv), len(want_csv), "csv sha", got["trees"]["sha256"][:12],
          want["trees"]["sha256"][:12])
    assert got_csv == want_csv
    assert got["trees"]["sha256"] == want["trees"]["sha256"]
    # the stored build.json is from before 0.8.0, so the wet and cover blocks and the version are left out
    got.pop("wet")
    got.pop("ground_cover")
    got["schema_version"] = want["schema_version"]
    assert strip(got) == strip(want)
