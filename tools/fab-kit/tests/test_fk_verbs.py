"""pull and scout against a fake session. nothing here touches an editor."""
import copy

import fkplan
import fkverbs as v
import pytest
from fkfakes import FakeSession

ROW = {"listing_id": "ef487f44-ccdf-4fa0-a2a2-b0a02e0ac9bc", "title": "Fallen Oak Leaves", "seller": "Quixel Megascans",
       "scan_id": "ulzoadon", "folder": "forest_floor_a_ulzoadon", "kind": "surface", "tier": "mid"}


def rows(n=1):
    return [{**ROW, "listing_id": f"L{i}", "scan_id": "ulzoadon", "folder": f"t{i}_ulzoadon"} for i in range(n)]


def calls(s, name):
    return [a for n, a in s.calls if n == name]


def test_pull_installs_what_is_missing_and_a_second_run_changes_nothing(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first=install_first)
    out = v.pull(s, [ROW], tmp_path, tuning)
    assert out["planned"] == 1 and out["installed"] == 1
    first, second = calls(s, "install")
    assert first == {"listingId": ROW["listing_id"], "assetFormat": "gltf", "title": "forest_floor_a"}
    assert second["fileId"] == "7e96cfce0ff249c49ea86b2edbf27247"  # the mid tier, not the high one
    assert len(calls(s, "wait")) == 1 and len(calls(s, "save")) == 2  # saved twice
    assert out["new_top_folders"] == ["Fab"]
    again = FakeSession(tmp_path, install_first=install_first)
    assert v.pull(again, [ROW], tmp_path, tuning)["planned"] == 0
    assert again.calls == []  # nothing asked of the editor


def test_dry_pull_makes_no_call_and_no_folder(tmp_path, tuning):
    s = FakeSession(tmp_path)
    out = v.pull(s, [ROW], tmp_path, tuning, dry=True)
    assert out["planned"] == 1 and out["installed"] == 0
    assert s.calls == [] and list(tmp_path.iterdir()) == []


def test_pull_batches_pause_between(tmp_path, tuning, install_first):
    tuning = {**tuning, "batch": {"size": 2, "pause_sec": 7}}
    r = [{**ROW, "listing_id": f"L{i}", "scan_id": f"s{i}", "folder": f"t{i}_s{i}"} for i in range(5)]
    s = FakeSession(tmp_path, install_first=install_first)

    def install(args):
        s.calls.append(("install", args))
        if "fileId" not in args:
            i = args["listingId"][1:]
            return {**install_first, "files": [{"fileId": "f" + i, "fileName": f"x_s{i}_2k_ue_mid.zip"}]}
        return {"status": "handed-to-editor"}

    def wait_done(listing_id, scan_id, kind, timeout):
        (tmp_path / "Fab" / "Megascans" / "Surfaces" / f"t{listing_id[1:]}_{scan_id}").mkdir(parents=True)
        return "log"
    s.install, s.wait_done = install, wait_done
    out = v.pull(s, r, tmp_path, tuning)
    assert out["installed"] == 5
    assert s.slept == [7, 7]  # batches of 2, 2 and 1: two pauses
    assert len(calls(s, "save")) == 6  # twice per batch


def test_pull_backs_off_on_too_many_requests_then_goes_on(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first=install_first, throttle=2)
    out = v.pull(s, [ROW], tmp_path, tuning)
    assert out["installed"] == 1 and s.slept == [30, 30]
    assert out["log"] == ["too many requests (1 of 3)", "too many requests (2 of 3)"]


def test_pull_stops_on_the_third_too_many_requests_in_a_row(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first=install_first, throttle=9)
    with pytest.raises(v.Fail, match="3 times in a row"):
        v.pull(s, [ROW], tmp_path, tuning)
    assert s.slept == [30, 30]


def test_pull_fails_on_a_missing_tier_a_wrong_scan_and_a_timeout(tmp_path, tuning, install_first):
    no_mid = {**install_first, "files": [f for f in install_first["files"] if "_mid" not in f["fileName"]]}
    with pytest.raises(v.Fail, match="no mid file"):
        v.pull(FakeSession(tmp_path, install_first=no_mid), [ROW], tmp_path, tuning)
    with pytest.raises(v.Fail, match="file is scan ulzoadon, the catalogue says other"):
        v.pull(FakeSession(tmp_path, install_first=install_first), [{**ROW, "scan_id": "other", "folder": "x_other"}],
               tmp_path, tuning)
    with pytest.raises(v.Fail, match="did not finish"):
        v.pull(FakeSession(tmp_path, install_first=install_first, done="timeout"), [ROW], tmp_path, tuning)


def test_pull_fails_when_the_folder_is_not_there_after(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first=install_first)
    s.wait_done = lambda *a: "log"  # the editor says done but nothing lands on disk
    with pytest.raises(v.Fail, match="still not on disk"):
        v.pull(s, [ROW], tmp_path, tuning)


def test_pull_fails_when_the_editor_answers_oddly(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first={**install_first, "status": "sign-in"})
    with pytest.raises(v.Fail, match="install answered 'sign-in'"):
        v.pull(s, [ROW], tmp_path, tuning)


NEED = {"id": "forest_floor", "serves": "x", "kind": "surface", "listing_type": "material", "query": ["fallen leaves"],
        "categories": ["Vegetation"], "wanted": ["leaves", "fallen", "forest"], "unwanted": [],
        "region_family": "eastern_forest", "min_scan_m": 2.0, "albedo_band": None, "tier": "mid", "install_count": 2}


def test_search_reads_every_page_and_keeps_only_free(tmp_path, tuning):
    page = [{"listingId": f"p{i}", "free": i != 3} for i in range(24)]
    s = FakeSession(tmp_path, pages=[{"results": page, "nextCursor": "c1"},
                                     {"results": [{"listingId": "q", "free": True}]}])
    got = v.search_need(s, NEED, tuning, [])
    assert len(got) == 24 and "p3" not in got  # 23 free of the first page, plus q
    a, b = calls(s, "search")
    assert a == {"keywords": "fallen leaves", "listingTypes": "material", "bFreeOnly": True,
                 "sellers": "o-cbf5bbfdb340d6a839b5520cb31328", "count": 24}
    assert b["cursor"] == "c1"


def test_scout_ranks_and_installs_the_top_two(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    s = FakeSession(tmp_path, details=by_id, install_first=install_first)
    res = v.scout(s, NEED, [], tmp_path, tuning, "2026-12-05")
    assert [r["title"] for r in res["rows"]] == ["Fallen Oak Leaves", "Forest Floor"]
    assert [r["installed"] for r in res["rows"]] == [True, True]
    assert res["rows"][0]["catalogue_row"]["license"] == v.LICENSE and res["rows"][0]["catalogue_row"]["pulled"] == "2026-12-05"
    assert res["rows"][0]["catalogue_row"]["folder"].endswith("_ulzoadon")
    assert [r["title"] for r in res["rejected"]] == ["Uncut Grass"]
    assert len(calls(s, "details")) == 6 and len(calls(s, "save")) == 4
    assert "Fallen Oak Leaves" in v.table(res)


def test_scout_without_install_downloads_nothing(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    s = FakeSession(tmp_path, details=by_id, install_first=install_first)
    res = v.scout(s, NEED, [], tmp_path, tuning, "2026-12-05", install=False)
    assert len(res["rows"]) == 2 and not any(r["installed"] for r in res["rows"])
    assert all("fileId" not in a for a in calls(s, "install")) and calls(s, "save") == []
    assert res["rows"][0]["tiers"] == ["high", "low", "mid", "raw"]


def test_scout_skips_the_install_of_a_listing_the_catalogue_has(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    have = [{**ROW, "listing_id": details["forest_floor_a"]["listingId"]}]
    s = FakeSession(tmp_path, details=by_id, install_first=install_first)
    res = v.scout(s, NEED, have, tmp_path, tuning, "2026-12-05")
    assert [(r["title"], r["in_catalogue"], r["installed"]) for r in res["rows"]] == [
        ("Fallen Oak Leaves", True, False), ("Forest Floor", False, True)]


def test_kind_of():
    assert v.kind_of({"listingType": "material"}) == "surface"
    assert v.kind_of({"listingType": "3d-model", "category": "Plants"}) == "plant"
    assert v.kind_of({"listingType": "3d-model", "category": "Rocks & Stones"}) == "3d"


def test_on_disk_after_pull_matches_the_plan(tmp_path, tuning, install_first):
    s = FakeSession(tmp_path, install_first=install_first)
    v.pull(s, [ROW], tmp_path, tuning)
    assert fkplan.plan_installs([ROW], fkplan.on_disk(tmp_path)) == []
    assert copy.deepcopy(ROW) == ROW


def test_search_asks_once_per_seller(tmp_path, tuning):
    tuning = {**tuning, "seller_ids": ["o-a", "o-b"]}
    s = FakeSession(tmp_path, pages=[{"results": [{"listingId": "x", "free": True}]},
                                     {"results": [{"listingId": "y", "free": True}]}])
    got = v.search_need(s, NEED, tuning, [])
    assert sorted(got) == ["x", "y"] and [a["sellers"] for a in calls(s, "search")] == ["o-a", "o-b"]


def test_scout_cuts_to_the_details_cap_after_ranking(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    best = details["forest_floor_a"]["listingId"]
    junk = {f"j{i}": {"listingId": f"j{i}", "title": f"Desert Sand {i}", "category": "Soil", "free": True} for i in range(5)}
    s = FakeSession(tmp_path, details=by_id, install_first=install_first,
                    pages=[{"results": [{**j} for j in junk.values()] + [{"listingId": best, "title": "Fallen Oak Leaves",
                                                                            "category": "Vegetation", "free": True}]}])
    tuning = {**tuning, "search": {**tuning["search"], "details_cap": 1}}
    res = v.scout(s, {**NEED, "unwanted": ["desert"]}, [], tmp_path, tuning, "2026-12-05", install=False)
    assert calls(s, "details") == [best] and res["detailed"] == 1  # the cap kept the good one, not the first


def test_scout_names_the_install_from_the_listing_title(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    s = FakeSession(tmp_path, details=by_id, install_first=install_first)
    res = v.scout(s, NEED, [], tmp_path, tuning, "2026-12-05")
    assert calls(s, "install")[0]["title"] == "fallen_oak_leaves"
    assert res["rows"][0]["folder"] == "fallen_oak_leaves_ulzoadon"


def test_measure_reads_an_exported_png(tmp_path, tuning):
    import numpy as np
    from PIL import Image
    p = tmp_path / "b.png"
    Image.fromarray(np.full((64, 64, 3), 128, dtype=np.uint8)).save(p)
    h = tmp_path / "h.png"
    Image.fromarray((np.arange(64 * 64).reshape(64, 64) * 16).astype("uint16")).save(h)
    s = FakeSession(tmp_path)
    s.export_base_color = lambda kind, folder: str(p)
    s.export_height = lambda kind, folder: str(h)
    m = v.measure(s, {**NEED, "albedo_band": [0.1, 0.3]}, "surface", "f", tuning)
    assert m["albedo_in_band"] is True and m["tiling"] == 0.0 and len(m["mean_lab"]) == 3
    assert m["height_p5_p95"][0] < m["height_p5_p95"][1]
    s.export_base_color = lambda kind, folder: None
    assert v.measure(s, NEED, "surface", "f", tuning) == {}


def test_a_listing_the_account_cannot_download_is_a_row_not_a_stop(tmp_path, tuning, details, install_first):
    by_id = {d["listingId"]: d for d in details.values()}
    s = FakeSession(tmp_path, details=by_id, install_first=install_first)
    real = s.install

    def install(args):
        if args["listingId"] == details["forest_floor_a"]["listingId"]:
            raise RuntimeError("tool error: Fab has no such download. Not found.")
        return real(args)
    s.install = install
    res = v.scout(s, NEED, [], tmp_path, tuning, "2026-12-05")
    assert [r["installed"] for r in res["rows"]] == [False, True]
    assert "Not found" in res["rows"][0]["error"] and "INSTALL CALL FAILED" in v.table(res)
