"""the generic check registry and report: stages, severities, the verdict line and the schema."""

import json

import pytest
from pkg_helpers import small_request, write_raw

from site2sim.checks.registry import Check, Outcome, Registry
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
    assert line.startswith("FAIL check thing - failed: b.gate, d.raises, not gating: c.measured")
    assert exit_code(rep) == 1
    raised = next(r for r in rep["checks"] if r["id"] == "d.raises")
    assert raised["passed"] is False and "ZeroDivisionError" in raised["evidence"]
    later = next(r for r in rep["checks"] if r["id"] == "e.later")
    assert later["passed"] is None
    # 5 checks, all errors: 1 passed, 3 failed, 1 not run
    assert rep["summary"]["counts"]["error"] == {"passed": 1, "failed": 3, "not_run": 1}


def test_a_measured_failure_does_not_fail_the_run():
    r = Registry()
    r.check("a.ok", "passes", stage="gating")(lambda s: Outcome(True, 1))
    r.check("c.measured", "fails, only measured")(lambda s: Outcome(False, 9))
    rep = build_report("check", HEADER, r.run(None), 0.0, [])
    print(rep["summary"]["line"])
    assert rep["summary"]["line"].startswith("PASS check thing - 2 checks, 1 passed, not gating: c.measured")
    assert exit_code(rep) == 0


def test_report_fits_its_schema_and_tracks_changes():
    res = registry().run(None)
    prev = build_report("check", HEADER, res, 0.0, [])
    prev["checks"][0]["passed"] = False  # pretend a.ok failed last time
    rep = build_report("check", HEADER, res, 0.0, [], previous=prev)
    print(rep["summary"]["changed_since_last"])
    assert schema_errors(rep, REPORT_SCHEMA) == []
    assert rep["summary"]["changed_since_last"] == [{"id": "a.ok", "was": False, "now": True}]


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
