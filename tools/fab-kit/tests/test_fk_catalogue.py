"""the seeded catalogue and the needs file: whole rows, every scan the rule file names, one true fail each."""
import copy
import json

import fkcatalogue as c
import pytest
from conftest import ASSETS, KIT

RULES = KIT.parents[1] / "pipeline" / "src" / "site2sim" / "rules" / "land_use.json"


@pytest.fixture
def rows():
    return c.load(ASSETS / "catalogue.json")["rows"]


def test_the_seed_catalogue_is_whole(rows):
    assert len([r for r in rows if r.get("used_by", True)]) == 20  # the seed rows, those the build uses
    assert len(rows) >= 20
    assert c.check_catalogue(rows) == []


@pytest.mark.parametrize("key", ["source", "license", "published", "listing_id", "scan_id"])
def test_a_row_without_source_date_or_license_fails(rows, key):
    bad = copy.deepcopy(rows)
    bad[3][key] = ""
    problems = c.check_catalogue(bad)
    assert problems and key in problems[0]


def test_other_ways_a_row_fails(rows):
    bad = copy.deepcopy(rows)
    bad[0]["folder"] = "C:/Users/someone/ue/Content/x_" + bad[0]["scan_id"]
    bad[1]["kind"] = "decal"
    bad[2]["folder"] = "wrong_name"
    bad[4]["listing_id"] = bad[5]["listing_id"]
    text = " | ".join(c.check_catalogue(bad))
    for part in ("holds a local path", "is not one of", "does not end in the scan id", "twice"):
        assert part in text


def test_the_catalogue_names_every_scan_the_rule_file_names(rows):
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    named = {**rules["ground_material"]["layers"], **rules["scatter"]["classes"]}
    assert len(named) == 20
    by_scan = {r["scan_id"]: r for r in rows}
    for name, v in named.items():
        r = by_scan[v["scan_id"]]
        assert v["listing"].endswith(r["listing_id"]), name
        assert r["published"] == v["published"], name


def test_the_needs_file_is_whole(tuning):
    doc = c.load(ASSETS / "needs_hocking_hills_ground.json")
    assert c.check_needs(doc["needs"], tuning) == []
    ids = [n["id"] for n in doc["needs"]]
    for want in ("ferns", "wood_sorrel", "sedge", "moss_clusters", "wild_grass", "leaf_twig_litter",
                 "sandstone_talus_small", "sandstone_talus_medium", "sandstone_talus_large", "stream_cobbles",
                 "mossy_forest_floor", "damp_mud", "dirt_trail"):
        assert want in ids
    assert max(n["install_count"] for n in doc["needs"]) <= 3


def test_a_bad_need_fails(tuning):
    doc = c.load(ASSETS / "needs_hocking_hills_ground.json")
    bad = copy.deepcopy(doc["needs"][:3])
    bad[0]["install_count"] = 4
    bad[1]["tier"] = "huge"
    del bad[2]["query"]
    text = " | ".join(c.check_needs(bad, tuning))
    assert "install_count over the cap" in text and "tier 'huge'" in text and "no query" in text
