"""scan area, scan id and tier files, read from the fixture replies."""
import pytest
from fkscan import parse_scan_area, scan_id_from_filename, tier_files


@pytest.mark.parametrize("text,want", [
    ("<p><strong>Scan Area:</strong> 2x2 m</p>", 2.0),
    ("<p><strong>Scan Area:</strong> 4x2 m</p>", 2.0),  # the shorter side
    ("<p><strong>Scan Area:</strong> 0.42x0.42 m</p>", 0.42),
    ("Scan Area: 1x1", 1.0),  # one listing left the unit off
    ("Scan Area: 2.5 x 3 m", 2.5),
    ("Scan Area: 50x50 cm", 0.5),
    ("<p><strong>Texel density:</strong> 512 px/m</p>", None),
    ("", None),
    (None, None),
])
def test_parse_scan_area(text, want):
    assert parse_scan_area(text) == want


def test_fixture_scan_areas(details):
    got = {k: parse_scan_area(v["description"]) for k, v in details.items()}
    assert got == {"forest_floor_a": 4.0, "forest_floor_b": 2.0, "grass_b": 1.0, "bare_soil_c": 2.0,
                   "rock_b": 2.0, "gravel_b": 2.0}


@pytest.mark.parametrize("name,want", [
    ("fallen_oak_leaves_ulzoadon_4k_ue_high.zip", "ulzoadon"),  # surface, with a resolution
    ("oak_tree_branch_wd0pcgibw_ue_mid.zip", "wd0pcgibw"),  # scan, none
    ("clovers_rbdjz_ue_low.zip", "rbdjz"),  # the id is lower case in the name, the folder says rbDjZ
    ("forest_american_tree_stump_mixed_medium_01_wcvtcea_ue_raw.zip", "wcvtcea"),
    ("readme.txt", None),
    ("", None),
])
def test_scan_id_from_filename(name, want):
    assert scan_id_from_filename(name) == want


def test_tier_files_from_the_first_install_call(install_first):
    t = tier_files(install_first["files"])
    assert sorted(t) == ["high", "low", "mid", "raw"]
    assert t["high"]["fileId"] == "dd8eda8d8e1b460baf7f3bebc579ff7c"
    assert t["high"]["res"] == "4k" and t["raw"]["res"] == "8k"
    assert {v["scan_id"] for v in t.values()} == {"ulzoadon"}


def test_tier_files_skips_names_it_cannot_read():
    t = tier_files([{"fileId": "1", "fileName": "notes.txt"},
                    {"fileId": "2", "fileName": "oak_tree_branch_wd0pcgibw_ue_mid.zip"}])
    assert list(t) == ["mid"]
    assert tier_files(None) == {}
