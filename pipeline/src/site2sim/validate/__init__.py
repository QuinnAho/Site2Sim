"""validate: run the site package checks through the generic registry and write validation/report.json.

the glue gathers the header (run id, date, commit, versions), runs the registry, checks the
report against its own schema and writes it all or nothing.
"""

from __future__ import annotations

import os
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from site2sim.checks.report import build_report, exit_code
from site2sim.fetch import REPO_ROOT
from site2sim.package import REPORT, VALIDATION_DIR, read_json, write_json
from site2sim.package.manifest import tool_versions
from site2sim.package.schema import REPORT_SCHEMA, schema_errors
from site2sim.process.land_use_rules import RulesError, package_rules, use_rules

# isort: off
# each import registers its checks, so the order is the report's order: step 2's, step 3's, the rungs,
# then lane 2a's checkpoints
from site2sim.validate import layer_checks  # noqa: F401
from site2sim.validate import ground_checks  # noqa: F401
from site2sim.validate import tree_checks  # noqa: F401
from site2sim.validate import rung_checks  # noqa: F401
from site2sim.validate import complete_check  # noqa: F401
from site2sim.validate import checkpoint_checks  # noqa: F401
from site2sim.validate import surface_checks  # noqa: F401
from site2sim.validate import scatter_checks  # noqa: F401
from site2sim.validate import tree_place_checks  # noqa: F401
from site2sim.validate import score_checks  # noqa: F401
from site2sim.validate import wet_checks  # noqa: F401
from site2sim.validate import cover_checks  # noqa: F401
from site2sim.validate import field_checks  # noqa: F401
# isort: on
from site2sim.validate.package_checks import REGISTRY
from site2sim.validate.rung_report import rung_sections
from site2sim.validate.subject import SitePackage

VERB = "validate"

# what passing this validator does not prove. the report carries it so nobody reads more into a pass
NOT_VERIFIED = [
    "the accuracy of the heights: rung V1 compares open ground with a coarser 30 m surface model, so it "
    "catches gross errors only (a datum, feet, a shift of a cell). it does not gate, and on an all-forest "
    "site it has no result",
    "registration between layers: canopy, water, roads and streams against their partners are measured "
    "but none gates yet, and the top-down render is not run (rung V2)",
    "vector coordinates left in lon/lat would pass the geometry check, since they fall inside the square",
    "how the engine imports the files: rung L3, nothing on the unreal side runs here",
    "whether the ground masks are right: no labelled points exist yet (rung V3), so the checks prove "
    "only that "
    "the weights are well formed and follow their rules",
    "filled trees are placed, not found: their density target is a general forestry figure, not a measure of "
    "this site",
]


def git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True,
                             timeout=10, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def header(pkg: SitePackage) -> dict:
    try:
        m = pkg.manifest
        subject = m.get("site_id") or pkg.folder.name
        data = {lay["id"]: lay["source"].get("release") for lay in m.get("layers", [])}
    except Exception:  # noqa: BLE001 - a broken manifest is a check's job to report, not the header's
        subject, data = pkg.folder.name, {}
    return {
        "run_id": uuid.uuid4().hex,
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git_commit(),
        "subject": str(subject),
        "data_versions": data,
        "tool_versions": tool_versions(),
    }


def run_validate(folder: Path) -> dict:
    pkg = SitePackage(folder)
    out = Path(folder) / REPORT
    previous = None
    if out.exists():
        try:
            previous = read_json(out)
        except ValueError:
            previous = None
    t0 = time.perf_counter()
    # judge the package by the rules it was built with. a missing or changed copy is left to files.hashes,
    # which names the file, and the other checks then run on the default tables
    try:
        rules = package_rules(pkg.folder, pkg.manifest.get("land_use_rules"))
    except (RulesError, KeyError, OSError):
        rules = None
    with use_rules(rules):
        results = REGISTRY.run(pkg)
    report = build_report(VERB, header(pkg), results, time.perf_counter() - t0, NOT_VERIFIED, previous,
                          rung_sections(results))
    errs = schema_errors(report, REPORT_SCHEMA)
    if errs:
        raise RuntimeError(f"the report breaks its own schema: {errs[:3]}")
    (Path(folder) / VALIDATION_DIR).mkdir(exist_ok=True)
    tmp = out.with_suffix(".json.partial")
    write_json(tmp, report)
    os.replace(tmp, out)
    return report


__all__ = ["NOT_VERIFIED", "REGISTRY", "VERB", "exit_code", "run_validate"]
