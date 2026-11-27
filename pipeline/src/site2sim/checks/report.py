"""the report: one json file per run, built from registry results. all pure.

the caller brings the header (run id, date, commit, subject, versions) so this stays free of
clocks and paths. the verdict line is the one line a script or a person reads first.
"""

from __future__ import annotations

from site2sim.checks.registry import SEVERITIES, Result, plain

# 0.2.0 adds each row's result, the no_result count, the summary's no_result list and the rung
# sections, all optional
REPORT_SCHEMA_VERSION = "0.2.0"


def check_row(r: Result) -> dict:
    c = r.check
    return {
        "id": c.id,
        "rule": c.rule,
        "severity": c.severity,
        "stage": c.stage,
        "measured": r.measured,
        "threshold": plain(c.threshold),
        "unit": c.unit,
        "passed": r.passed,
        "result": r.result,
        "where": r.where,
        "evidence": r.evidence,
        "seconds": round(r.seconds, 4),
    }


COUNT_KEYS = {"pass": "passed", "fail": "failed", "no_result": "no_result", "not_run": "not_run"}


def counts(results: list[Result]) -> dict:
    out = {s: {k: 0 for k in COUNT_KEYS.values()} for s in SEVERITIES}
    for r in results:
        out[r.check.severity][COUNT_KEYS[r.result]] += 1
    return out


def other_failed(results: list[Result]) -> list[str]:
    """checks that failed but do not gate: measured or proven ones over their starting value."""
    return [r.check.id for r in results if r.result == "fail" and not r.gates]


def no_results(results: list[Result]) -> list[str]:
    return [r.check.id for r in results if r.result == "no_result"]


def changed_since(previous: dict | None, results: list[Result]) -> list[dict]:
    """checks whose result differs from the last report, and checks that are new.

    a 0.1 report has no result field, so its rows are compared by passed alone.
    """
    if not previous:
        return []
    old = {row["id"]: row for row in previous.get("checks", [])}
    out = []
    for r in results:
        row = old.get(r.check.id)
        if row is None:
            out.append({"id": r.check.id, "was": "new", "now": r.passed, "now_result": r.result})
        elif row["passed"] != r.passed or row.get("result", r.result) != r.result:
            change = {"id": r.check.id, "was": row["passed"], "now": r.passed}
            if "result" in row:
                change.update(was_result=row["result"], now_result=r.result)
            out.append(change)
    return out


def verdict_line(verb: str, subject: str, results: list[Result], seconds: float) -> str:
    """one line: the gating failures, then the two groups that do not gate, each left out when empty."""
    gating = [r.check.id for r in results if r.gates]
    other, none = other_failed(results), no_results(results)
    ran = sum(r.result != "not_run" for r in results)
    passed = sum(r.result == "pass" for r in results)
    note = (f", over their starting value (not gating): {', '.join(other)}" if other else "") + (
        f", no result: {', '.join(none)}" if none else "")
    if gating:
        return f"FAIL {verb} {subject} - failed: {', '.join(gating)}{note} ({ran} checks, {seconds:.1f}s)"
    return f"PASS {verb} {subject} - {ran} checks, {passed} passed{note} ({seconds:.1f}s)"


def build_report(verb: str, header: dict, results: list[Result], seconds: float,
                 not_verified: list[str], previous: dict | None = None,
                 sections: list[dict] | None = None) -> dict:
    """sections: optional blocks the caller words about its checks, such as one per rung."""
    line = verdict_line(verb, header["subject"], results, seconds)
    out = {
        "schema_version": REPORT_SCHEMA_VERSION,
        "header": header,
        "checks": [check_row(r) for r in results],
        "summary": {
            "verdict": line.split(" ", 1)[0],
            "line": line,
            "counts": counts(results),
            "gating_failed": [r.check.id for r in results if r.gates],
            "other_failed": other_failed(results),
            "no_result": no_results(results),
            "duration_s": round(seconds, 3),
            "changed_since_last": changed_since(previous, results),
            "not_verified": list(not_verified),
        },
    }
    if sections:
        out["rungs"] = plain(sections)
    return out


def exit_code(report: dict) -> int:
    return 0 if report["summary"]["verdict"] == "PASS" else 1
