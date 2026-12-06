"""the command line: the last line, the exit code, the run record and the two --dry verbs."""
import json
import os
import re
import shutil

import fabkit
import pytest
from conftest import ASSETS
from fkfakes import FakeSession

LINE = re.compile(r"^(PASS|FAIL) fabkit (pull|scout) \(\d+\.\ds\) - .+$")


def run(argv, factory=None):
    lines = []
    code = fabkit.main(argv, session_factory=factory, out=lines.append)
    return code, lines


def seed_content(tmp, rows):
    from fkplan import KIND_DIR
    for r in rows:
        (tmp / "Fab" / "Megascans" / KIND_DIR[r["kind"]] / r["folder"]).mkdir(parents=True)


def test_dry_pull_on_a_full_project_plans_nothing(tmp_path):
    rows = json.loads((ASSETS / "catalogue.json").read_text(encoding="utf-8"))["rows"]
    content, runs = tmp_path / "Content", tmp_path / "runs"
    seed_content(content, rows)
    code, lines = run(["pull", "--dry", "--content", str(content), "--runs", str(runs)])
    assert code == 0 and LINE.match(lines[-1]) and "0 installs planned" in lines[-1]
    rec = json.loads(next(runs.glob("*-fabkit-pull/record.json")).read_text())
    assert rec["ok"] and rec["dry"] and rec["counts"]["planned"] == 0 and rec["notVerified"]


def test_dry_pull_with_one_folder_gone_plans_exactly_one(tmp_path):
    rows = json.loads((ASSETS / "catalogue.json").read_text(encoding="utf-8"))["rows"]
    content = tmp_path / "Content"
    seed_content(content, rows)
    shutil.rmtree(content / "Fab" / "Megascans" / "Surfaces" / "grass_b_oilpq0")
    code, lines = run(["pull", "--dry", "--content", str(content), "--runs", str(tmp_path / "runs")])
    assert code == 0 and "1 installs planned" in lines[-1]
    assert "would install grass_b (surface, mid)" in "\n".join(lines)
    assert not (content / "Fab" / "Megascans" / "Surfaces" / "grass_b_oilpq0").exists()  # a dry run touches nothing


def test_the_owners_project_has_every_catalogue_scan(tmp_path):
    # set S2S_PROJECT_CONTENT to a Content folder that holds every pack, read only. skipped when it is not set
    content = os.environ.get("S2S_PROJECT_CONTENT")
    if not content or not os.path.isdir(os.path.join(content, "Fab", "Megascans")):
        pytest.skip("S2S_PROJECT_CONTENT is not set to a Content folder with the packs")
    code, lines = run(["pull", "--dry", "--content", content, "--runs", str(tmp_path)])
    assert code == 0 and "0 installs planned" in lines[-1]


def test_pull_on_a_broken_catalogue_fails(tmp_path):
    doc = json.loads((ASSETS / "catalogue.json").read_text(encoding="utf-8"))
    doc["rows"][0]["license"] = ""
    cat = tmp_path / "c.json"
    cat.write_text(json.dumps(doc))
    code, lines = run(["pull", "--dry", "--catalogue", str(cat), "--content", str(tmp_path), "--runs", str(tmp_path)])
    assert code == 1 and LINE.match(lines[-1]) and lines[-1].startswith("FAIL") and "no license" in lines[-1]


def test_pull_for_real_with_a_fake_session(tmp_path, install_first):
    rows = json.loads((ASSETS / "catalogue.json").read_text(encoding="utf-8"))["rows"][:1]
    cat = tmp_path / "c.json"
    cat.write_text(json.dumps({"rows": rows}))
    content = tmp_path / "Content"
    content.mkdir()
    s = FakeSession(content, install_first=install_first)
    code, lines = run(["pull", "--catalogue", str(cat), "--content", str(content), "--runs", str(tmp_path / "r")],
                      lambda rec: s)
    assert code == 0 and "1 done" in lines[-1] and "new top folders ['Fab']" in lines[-1]


def test_a_session_error_ends_on_a_fail_line(tmp_path, install_first):
    rows = json.loads((ASSETS / "catalogue.json").read_text(encoding="utf-8"))["rows"][:1]
    cat = tmp_path / "c.json"
    cat.write_text(json.dumps({"rows": rows}))

    def factory(rec):
        raise RuntimeError("no editor answers on the MCP port, open one first")
    code, lines = run(["pull", "--catalogue", str(cat), "--content", str(tmp_path), "--runs", str(tmp_path / "r")], factory)
    assert code == 1 and LINE.match(lines[-1]) and "no editor answers" in lines[-1]


def test_scout_dry_lists_the_needs_and_calls_nothing(tmp_path):
    code, lines = run(["scout", "--dry", "--runs", str(tmp_path)], lambda rec: pytest.fail("a session was opened"))
    assert code == 0 and LINE.match(lines[-1])
    assert "14 needs" in lines[-1] and "no editor call made" in lines[-1]
    assert any("need ferns:" in x for x in lines)


def test_scout_writes_its_tables_to_the_run_folder(tmp_path, details, install_first):
    needs = json.loads((ASSETS / "needs_hocking_hills_ground.json").read_text(encoding="utf-8"))
    need = next(n for n in needs["needs"] if n["id"] == "mossy_forest_floor")
    f = tmp_path / "needs.json"
    f.write_text(json.dumps({"needs": [need]}))
    content = tmp_path / "Content"
    content.mkdir()
    s = FakeSession(content, details={d["listingId"]: d for d in details.values()}, install_first=install_first)
    code, lines = run(["scout", str(f), "--content", str(content), "--runs", str(tmp_path / "r"), "--no-install"],
                      lambda rec: s)
    assert code == 0 and "1 needs ranked" in lines[-1]
    d = next((tmp_path / "r").glob("*-fabkit-scout"))
    assert (d / "scout.md").read_text().startswith("## mossy_forest_floor")
    assert json.loads((d / "catalogue_new.json").read_text()) == []


def test_saved_raw_replies_replay_to_the_same_table_with_no_editor(tmp_path, details, install_first):
    needs = json.loads((ASSETS / "needs_hocking_hills_ground.json").read_text(encoding="utf-8"))
    need = next(n for n in needs["needs"] if n["id"] == "mossy_forest_floor")
    f = tmp_path / "needs.json"
    f.write_text(json.dumps({"needs": [need]}))
    content = tmp_path / "Content"
    content.mkdir()
    s = FakeSession(content, details={d["listingId"]: d for d in details.values()}, install_first=install_first)
    raw = tmp_path / "raw"
    base = ["scout", str(f), "--content", str(content)]
    code, _ = run([*base, "--runs", str(tmp_path / "r1"), "--no-install", "--save-raw", str(raw)], lambda rec: s)
    assert code == 0 and (raw / "index.json").is_file() and list((raw / "details").glob("*.json"))

    def boom(rec):
        raise AssertionError("a replay must not open a session")
    code, _ = run([*base, "--runs", str(tmp_path / "r2"), "--replay", str(raw)], boom)
    assert code == 0
    a = next((tmp_path / "r1").glob("*/scout.md")).read_text()
    b = next((tmp_path / "r2").glob("*/scout.md")).read_text()
    assert a == b and "mossy_forest_floor" in a


def test_a_replay_with_nothing_saved_fails(tmp_path):
    f = tmp_path / "needs.json"
    f.write_text(json.dumps({"needs": []}))
    code, lines = run(["scout", str(f), "--runs", str(tmp_path / "r"), "--replay", str(tmp_path / "nope")], None)
    assert code == 1 and lines[-1].startswith("FAIL")


def test_a_replay_ranks_only_listings_whose_details_were_saved(tmp_path):
    from fkraw import Replay, search_key
    (tmp_path / "details").mkdir()
    (tmp_path / "search").mkdir()
    (tmp_path / "details" / "a.json").write_text("{}")
    (tmp_path / "search" / "0.json").write_text(json.dumps({"results": [{"listingId": "a"}, {"listingId": "b"}]}))
    (tmp_path / "index.json").write_text(json.dumps([{"key": search_key({"k": 1}), "file": "search/0.json"}]))
    assert [r["listingId"] for r in Replay(tmp_path).search({"k": 1})["results"]] == ["a"]


def test_only_picks_needs_and_an_unknown_one_fails(tmp_path, details, install_first):
    needs = json.loads((ASSETS / "needs_hocking_hills_ground.json").read_text(encoding="utf-8"))
    f = tmp_path / "needs.json"
    f.write_text(json.dumps(needs))
    code, lines = run(["scout", str(f), "--dry", "--only", "ferns,sedge", "--runs", str(tmp_path / "r")])
    assert code == 0 and "2 needs" in lines[-1]
    code, lines = run(["scout", str(f), "--dry", "--only", "nope", "--runs", str(tmp_path / "r")])
    assert code == 1 and "unknown needs" in lines[-1]


def test_a_later_need_sees_what_an_earlier_one_installed(tmp_path, details, install_first):
    needs = json.loads((ASSETS / "needs_hocking_hills_ground.json").read_text(encoding="utf-8"))
    need = next(n for n in needs["needs"] if n["id"] == "mossy_forest_floor")
    f = tmp_path / "needs.json"
    f.write_text(json.dumps({"needs": [need, {**need, "id": "again"}]}))
    content = tmp_path / "Content"
    content.mkdir()
    s = FakeSession(content, details={d["listingId"]: d for d in details.values()}, install_first=install_first)
    code, _ = run(["scout", str(f), "--content", str(content), "--runs", str(tmp_path / "r")], lambda rec: s)
    assert code == 0
    new = json.loads(next((tmp_path / "r").glob("*/catalogue_new.json")).read_text())
    assert len({r["listing_id"] for r in new}) == len(new)  # no listing installed twice
