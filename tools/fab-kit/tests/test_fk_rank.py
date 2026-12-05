"""hard filters, the score and the rank. every number below was worked out by hand first."""
import copy

import fkrank
import pytest
from fkrank import hard_filter, rank, score
from fkscan import parse_scan_area

# the weights and region words the hand work used, not the ones in tuning.json
T = {"free_sellers": ["Quixel Megascans"], "tier_px": {"mid": 2048, "high": 4096}, "texel_ref_px_per_m": 512.0,
     "weights": {"wanted_tag": 2.0, "region_up": 1.0, "region_down": 1.0, "unwanted_tag": 3.0,
                 "category": 1.5, "texel": 1.0},
     "regions": {"t": {"up": ["temperate", "damp"], "down": ["desert", "tropical", "jungle"]}}}
NEED = {"listing_type": "material", "wanted": ["leaves", "fallen", "forest"], "unwanted": [],
        "region_family": "t", "categories": ["Vegetation"], "tier": "mid", "min_scan_m": 2.0}


def test_a_good_listing_passes(details):
    assert hard_filter(details["forest_floor_a"], NEED, T) == (True, "")


@pytest.mark.parametrize("change,reason", [
    ({"free": False}, "not free"),
    ({"licenses": [{"name": "Personal", "free": True}, {"name": "Professional", "free": False}]},
     "not free on every license"),
    ({"licenses": []}, "not free on every license"),
    ({"limitedTimeFree": True}, "limited time offer"),
    ({"aiGenerated": True}, "AI generated"),
    ({"seller": "Someone Else"}, "seller Someone Else"),
    ({"listingType": "3d-model"}, "listing type 3d-model, need material"),
    ({"description": "<p>no area here</p>"}, "no scan area in the description"),
    ({"description": "Scan Area: 1x1 m"}, "scan 1 m under 2 m"),
])
def test_each_hard_filter_has_a_true_fail(details, change, reason):
    d = {**copy.deepcopy(details["forest_floor_a"]), **change}
    assert hard_filter(d, NEED, T) == (False, reason)


def test_a_need_with_no_least_size_ignores_the_scan_area(details):
    d = {**details["forest_floor_a"], "description": "none"}
    assert hard_filter(d, {**NEED, "min_scan_m": 0}, T)[0]


def test_score_by_hand(details):
    # forest floor a: tags and title hold leaves, fallen, forest: 3 x 2 = +6. jungle is a region word to avoid: -1.
    # no wanted region word. category Vegetation +1.5. 2048 px over 4 m is 512 px/m, the reference, so +1
    value, why = score(details["forest_floor_a"], NEED, T, parse_scan_area(details["forest_floor_a"]["description"]))
    assert value == 7.5
    assert why == ["wanted fallen+forest+leaves +6", "region down jungle -1", "category Vegetation +1.5",
                   "texel 512 px/m +1"]


def test_score_unwanted_and_region_up_by_hand(details):
    # bare soil c: wanted forest, leaves +4. region up damp +1. unwanted word mud -3. category Mud is not wanted.
    # 2048 px over 2 m is 1024 px/m, past the reference, so the texel term stops at +1. 4 + 1 - 3 + 1 = 3
    need = {**NEED, "unwanted": ["mud"]}
    d = details["bare_soil_c"]
    assert score(d, need, T, 2.0)[0] == 3.0


def test_need_weights_override_the_defaults(details):
    need = {**NEED, "weights": {"wanted_tag": 10.0}}
    assert score(details["forest_floor_a"], need, T, 4.0)[0] == 31.5


def test_rank_order_ties_and_rejects(details):
    r = rank(list(details.values()), NEED, T)
    # a and b tie on 7.5, the title breaks it. soil 6, rock 4, gravel 1. grass is 1 m, so it is rejected
    assert [(x["title"], x["score"]) for x in r["ranked"]] == [
        ("Fallen Oak Leaves", 7.5), ("Forest Floor", 7.5), ("Soil Mud", 6.0), ("Rock Cliff", 4.0),
        ("Gravel Floor", 1.0)]
    assert [(x["title"], x["reason"]) for x in r["rejected"]] == [("Uncut Grass", "scan 1 m under 2 m")]


def test_rank_of_nothing_is_empty():
    assert rank([], NEED, T) == {"ranked": [], "rejected": []}


def test_the_real_tuning_names_every_weight_and_region(tuning):
    assert set(tuning["weights"]) == {"wanted_tag", "wanted_title", "region_up", "region_down", "unwanted_tag",
                                      "category", "texel"}
    assert set(tuning["tier_px"]) == {"raw", "high", "mid", "low"}
    assert tuning["regions"]["eastern_forest"]["up"]


def test_prerank_puts_wanted_titles_first_and_unwanted_last(tuning):
    need = {"wanted": ["forest"], "unwanted": ["desert"], "region_family": "eastern_forest", "categories": ["Soil"]}
    res = [{"listingId": "a", "title": "Desert Sand", "category": "Soil"},
           {"listingId": "b", "title": "Plain Dirt", "category": "Soil"},
           {"listingId": "c", "title": "Forest Floor", "category": "Soil"}]
    assert fkrank.prerank(res, need, tuning) == ["c", "b", "a"]


def test_a_listing_the_kit_cannot_install_is_rejected(tuning):
    need = {"listing_type": "3d-model", "tier": "mid", "min_scan_m": 0}
    d = {"listingType": "3d-model", "free": True, "licenses": [{"free": True}], "seller": "Quixel Megaplants",
         "assetFormats": ["unreal-engine"]}
    ok, why = hard_filter(d, need, tuning)
    assert not ok and "unreal-engine" in why
    assert hard_filter({**d, "assetFormats": ["gltf", "texture-set"]}, need, tuning)[0]


def test_a_wanted_word_in_the_title_beats_the_same_word_only_in_tags(tuning):
    need = {"wanted": ["sorrel"], "tier": "mid", "region_family": None}
    a = {"title": "Wood Sorrel", "tags": []}
    b = {"title": "Bilberry", "tags": ["Sorrel"]}
    assert score(a, need, tuning)[0] > score(b, need, tuning)[0]
