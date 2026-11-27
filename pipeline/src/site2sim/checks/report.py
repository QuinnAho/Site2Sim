"""the report: one json file per run, built from registry results. all pure.

the caller brings the header (run id, date, commit, subject, versions) so this stays free of
clocks and paths. the verdict line is the one line a script or a person reads first.
"""

from __future__ import annotations

from site2sim.checks.registry import SEVERITIES, Result, plain

REPORT_SCHEMA_VERSION = "0.1.0"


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
        "where": r.where,
        "evidence": r.evidence,
        "seconds": round(r.seconds, 4),
    }


def counts(results: list[Result]) -> dict:
    out = {s: {"passed": 0, "failed": 0, "not_run": 0} for s in SEVERITIES}
    for r in results:
        key = "not_run" if r.passed is None else ("passed" if r.passed else "failed")
        out[r.check.severity][key] += 1
    return out


def changed_since(previous: dict | None, results: list[Result]) -> list[dict]:
    """checks whose pass or fail differs from the last report, and checks that are new."""
    if not previous:
        return []
    was = {row["id"]: row["passed"] for row in previous.get("checks", [])}
    out = []
    for r in results:
        if r.check.id not in was:
            out.append({"id": r.check.id, "was": "new", "now": r.passed})
        elif was[r.check.id] != r.passed:
            out.append({"id": r.check.id, "was": was[r.check.id], "now": r.passed})
    return out


def verdict_line(verb: str, subject: str, results: list[Result], seconds: float) -> str:
    gating = [r.check.id for r in results if r.gates]
    other = [r.check.id for r in results if r.passed is False and not r.gates]
    ran = sum(r.passed is not None for r in results)
    note = f", not gating: {', '.join(other)}" if other else ""
    if gating:
        return f"FAIL {verb} {subject} - failed: {', '.join(gating)}{note} ({ran} checks, {seconds:.1f}s)"
    return f"PASS {verb} {subject} - {ran} checks, {ran - len(other)} passed{note} ({seconds:.1f}s)"


def build_report(verb: str, header: dict, results: list[Result], seconds: float,
                 not_verified: list[str], previous: dict | None = None) -> dict:
    line = verdict_line(verb, header["subject"], results, seconds)
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "header": header,
        "checks": [check_row(r) for r in results],
        "summary": {
            "verdict": line.split(" ", 1)[0],
            "line": line,
            "counts": counts(results),
            "gating_failed": [r.check.id for r in results if r.gates],
            "other_failed": [r.check.id for r in results if r.passed is False and not r.gates],
            "duration_s": round(seconds, 3),
            "changed_since_last": changed_since(previous, results),
            "not_verified": list(not_verified),
        },
    }


def exit_code(report: dict) -> int:
    return 0 if report["summary"]["verdict"] == "PASS" else 1
