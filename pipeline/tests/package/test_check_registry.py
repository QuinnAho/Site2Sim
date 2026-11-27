"""the generic check registry and report: stages, severities, the verdict line and the schema."""

import json

import pytest
from pkg_helpers import small_request, write_raw

from site2sim.checks.registry import Check, Outcome, Registry, Result, no_result
from site2sim.checks.report import build_report, exit_code
from site2sim.cli import main
from site2sim.package.schema import REPORT_SCHEMA, schema_errors
from site2sim.process import run_process

HEADER = {"run_id": "r1", "date": "2026-01-01T00:00:00+00:00", "commit": None, "subject": "thing",
          "data_versions": {}, "tool_versions": {}}


def registry() -> Registry:
    r = Registry()
    r.check("a.ok", "always passes", stage="gating", threshold=1.0, unit="m")(lambda s: Outcome(True, 0.5))
    r.check("b.gate", "fails and gates", stage="gating")(lambda s: Outcome(False, 3, "three"))
    r.check("c.measured", "fails but is only measured")(lambda s: Outcome(False, 9))
    r.check("d.raises", "raises", stage="gating")(lambda s: 1 / 0)
    r.check("e.later", "not written yet", stage="proposed")(lambda s: Outcome(True))
    return r


def test_verdict_names_the_gating_failures_only():
    res = registry().run(subject=None)
    rep = build_report("check", HEADER, res, 0.0, ["nothing"])
    line = rep["summary"]["line"]
    print(line)
    assert line.startswith("FAIL check thing - failed: b.gate, d.raises, over their starting value "
                           "(not gating): c.measured (4 checks")
    assert exit_code(rep) == 1
    raised = next(r for r in rep["checks"] if r["id"] == "d.raises")
    assert raised["passed"] is False and "ZeroDivisionError" in raised["evidence"]
    later = next(r for r in rep["checks"] if r["id"] == "e.later")
    assert later["passed"] is None
    # 5 checks, all errors: 1 passed, 3 failed, 1 not run
    assert rep["summary"]["counts"]["error"] == {"passed": 1, "failed": 3, "no_result": 0, "not_run": 1}


def test_a_measured_failure_does_not_fail_the_run():
    r = Registry()
    r.check("a.ok", "passes", stage="gating")(lambda s: Outcome(True, 1))
    r.check("c.measured", "fails, only measured")(lambda s: Outcome(False, 9))
    rep = build_report("check", HEADER, r.run(None), 0.0, [])
    print(rep["summary"]["line"])
    assert rep["summary"]["line"] == ("PASS check thing - 2 checks, 1 passed, over their starting value "
                                      "(not gating): c.measured (0.0s)")
    assert exit_code(rep) == 0


def four_outcomes() -> Registry:
    r = Registry()
    r.check("a.pass", "passes", stage="gating")(lambda s: Outcome(True, 1))
    r.check("b.fail", "over its starting value, only measured")(lambda s: Outcome(False, 9))
    r.check("c.none", "too weak to trust", stage="gating")(lambda s: no_result("no result: sharpness 1.9"))
    r.check("d.later", "not written yet", stage="proposed")(lambda s: Outcome(True))
    return r


def test_each_outcome_reads_as_its_own_result():
    rep = build_report("check", HEADER, four_outcomes().run(None), 0.0, [])
    rows = {row["id"]: row for row in rep["checks"]}
    for k, row in rows.items():
        print(k, row["result"], row["passed"], row["evidence"])
    # passed keeps its meaning: true, false, or null for a check that never ran. no result did not pass
    assert [(rows[k]["result"], rows[k]["passed"]) for k in rows] == [
        ("pass", True), ("fail", False), ("no_result", False), ("not_run", None)]


def test_no_result_never_gates_and_never_counts_as_passed():
    rep = build_report("check", HEADER, four_outcomes().run(None), 0.0, [])
    s = rep["summary"]
    print(s["line"], s["counts"]["error"])
    # c.none is gating and did not pass, yet it is no result, so the run passes. 3 ran, 1 passed
    assert exit_code(rep) == 0
    assert s["gating_failed"] == [] and s["other_failed"] == ["b.fail"] and s["no_result"] == ["c.none"]
    assert s["counts"]["error"] == {"passed": 1, "failed": 1, "no_result": 1, "not_run": 1}
    assert s["line"] == ("PASS check thing - 3 checks, 1 passed, over their starting value (not gating): "
                         "b.fail, no result: c.none (0.0s)")
    assert schema_errors(rep, REPORT_SCHEMA) == []


def test_the_line_leaves_out_an_empty_group():
    r = Registry()
    r.check("a.pass", "passes")(lambda s: Outcome(True))
    r.check("c.none", "nothing to compare")(lambda s: no_result("no result: 3 cells"))
    only_none = build_report("check", HEADER, r.run(None), 1.25, [])["summary"]["line"]
    r2 = Registry()
    r2.check("a.pass", "passes")(lambda s: Outcome(True))
    clean = build_report("check", HEADER, r2.run(None), 1.25, [])["summary"]["line"]
    print(only_none)
    print(clean)
    assert only_none == "PASS check thing - 2 checks, 1 passed, no result: c.none (1.2s)"
    assert clean == "PASS check thing - 1 checks, 1 passed (1.2s)"


def test_a_gating_fail_line_names_both_other_groups():
    r = four_outcomes()
    r.check("e.gate", "fails and gates", stage="gating")(lambda s: Outcome(False, 3))
    rep = build_report("check", HEADER, r.run(None), 0.0, [])
    print(rep["summary"]["line"])
    assert rep["summary"]["line"] == ("FAIL check thing - failed: e.gate, over their starting value "
                                      "(not gating): b.fail, no result: c.none (4 checks, 0.0s)")
    assert exit_code(rep) == 1


def test_a_result_cannot_be_a_passed_no_result():
    c = Check("x", "rule", "error", "measured", lambda s: Outcome(True))
    with pytest.raises(ValueError, match="never counts as passed"):
        Result(c, True, None, "", None, 0.0, "no_result")


def test_an_older_report_is_compared_by_passed_and_a_new_one_by_result():
    res = four_outcomes().run(None)
    now = build_report("check", HEADER, res, 0.0, [])
    old = build_report("check", HEADER, res, 0.0, [])
    for row in old["checks"]:
        row.pop("result")  # a 0.1 report
    old["checks"][2]["passed"] = True  # c.none passed back then
    newer = build_report("check", HEADER, res, 0.0, [])
    newer["checks"][2]["result"] = "fail"  # same passed, another result
    a = build_report("check", HEADER, res, 0.0, [], previous=old)["summary"]["changed_since_last"]
    b = build_report("check", HEADER, res, 0.0, [], previous=newer)["summary"]["changed_since_last"]
    print(a)
    print(b)
    assert a == [{"id": "c.none", "was": True, "now": False}]
    assert b == [{"id": "c.none", "was": False, "now": False, "was_result": "fail",
                  "now_result": "no_result"}]
    assert now["schema_version"] == "0.2.0"


def test_report_fits_its_schema_and_tracks_changes():
    res = registry().run(None)
    prev = build_report("check", HEADER, res, 0.0, [])
    prev["checks"][0]["passed"] = False  # pretend a.ok failed last time
    rep = build_report("check", HEADER, res, 0.0, [], previous=prev)
    print(rep["summary"]["changed_since_last"])
    assert schema_errors(rep, REPORT_SCHEMA) == []
    assert rep["summary"]["changed_since_last"] == [
        {"id": "a.ok", "was": False, "now": True, "was_result": "pass", "now_result": "pass"}]


def test_registry_refuses_bad_checks():
    r = Registry()
    r.check("x", "rule")(lambda s: Outcome(True))
    with pytest.raises(ValueError, match="twice"):
        r.check("x", "rule")(lambda s: Outcome(True))
    with pytest.raises(ValueError, match="stage"):
        Check("y", "rule", "error", "shipped", lambda s: Outcome(True))
    with pytest.raises(ValueError, match="severity"):
        Check("y", "rule", "fatal", "measured", lambda s: Outcome(True))


def test_validate_verb_writes_the_report(tmp_path, capsys):
    req = small_request()
    write_raw(tmp_path, req)
    site = run_process(req, root=tmp_path).site
    code = main(["validate", str(site)])
    out = capsys.readouterr().out
    print(out)
    rep = json.loads((site / "validation" / "report.json").read_text(encoding="utf-8"))
    assert code == 0
    assert out.strip().splitlines()[-1].startswith("PASS validate test_site")
    assert schema_errors(rep, REPORT_SCHEMA) == []


def test_validate_verb_fails_on_a_folder_with_no_package(tmp_path, capsys):
    code = main(["validate", str(tmp_path)])
    out = capsys.readouterr().out
    print(out)
    assert code == 1 and out.startswith("FAIL validate")
