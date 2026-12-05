"""what to install, and in what batches."""
import fkplan
import pytest
from fkplan import batch, plan_installs


def row(n, kind="surface", scan="abc", folder=None):
    return {"listing_id": f"L{n}", "scan_id": scan, "kind": kind, "tier": "mid",
            "folder": folder or f"thing_{n}_{scan}"}


def test_nothing_missing_plans_nothing():
    rows = [row(1, scan="aaa"), row(2, "3d", "bbb")]
    disk = {"surface": {"thing_1_aaa"}, "3d": {"thing_2_bbb"}, "plant": set()}
    assert plan_installs(rows, disk) == []


def test_a_missing_folder_is_planned_with_its_title():
    rows = [row(1, scan="aaa"), row(2, "3d", "bbb")]
    disk = {"surface": {"thing_1_aaa"}, "3d": set(), "plant": set()}
    got = plan_installs(rows, disk)
    assert got == [{"listing_id": "L2", "title": "thing_2", "kind": "3d", "scan_id": "bbb", "tier": "mid",
                    "folder": "thing_2_bbb"}]


def test_a_scan_is_found_by_its_id_in_either_case_and_under_any_name():
    rows = [row(1, "plant", "rbDjZ", "grass_clover_rbDjZ")]
    assert plan_installs(rows, {"plant": {"anything_rbdjz"}}) == []
    assert plan_installs(rows, {"plant": {"anything_rbdjz_x"}}) != []


def test_a_folder_of_the_wrong_kind_does_not_count():
    assert len(plan_installs([row(1, "3d", "aaa")], {"surface": {"x_aaa"}, "3d": set()})) == 1


def test_one_listing_is_planned_once():
    assert len(plan_installs([row(1), row(1)], {})) == 1


@pytest.mark.parametrize("count,sizes,pauses", [
    (0, [], []), (1, [1], [0]), (15, [15], [0]), (16, [15, 1], [0, 30]), (35, [15, 15, 5], [0, 30, 30])])
def test_batch(count, sizes, pauses):
    got = batch(list(range(count)), 15, 30)
    assert [len(b["items"]) for b in got] == sizes
    assert [b["pause_before_sec"] for b in got] == pauses
    assert [i for b in got for i in b["items"]] == list(range(count))


def test_on_disk_lists_the_three_kind_folders(tmp_path):
    for sub, name in (("Surfaces", "a_x"), ("3D", "b_y"), ("Plants", "c_z")):
        (tmp_path / "Fab" / "Megascans" / sub / name).mkdir(parents=True)
    (tmp_path / "Fab" / "Megascans" / "Surfaces" / "file.uasset").write_text("x")
    assert fkplan.on_disk(tmp_path) == {"surface": {"a_x"}, "3d": {"b_y"}, "plant": {"c_z"}}
    assert fkplan.on_disk(tmp_path / "nowhere") == {"surface": set(), "3d": set(), "plant": set()}


def test_slug_makes_a_folder_prefix_from_a_title():
    assert fkplan.slug("Silvery Glade Fern!") == "silvery_glade_fern"
    assert fkplan.slug("A " + "word " * 20, limit=12) == "a_word_word"
    assert fkplan.slug("***") == ""
