"""the ground scatter, held to the scatter table, the paint layers and the manifest's record of the assets.

a package whose build.json has no scatter block (before 0.5.0, or a site with no scatter) gives no result.
"""

from __future__ import annotations

from site2sim.checks.registry import Outcome, no_result
from site2sim.package.manifest import scatter_assets_block
from site2sim.process import scatter_tuning
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage


def _range_problem(name: str, field: str, r, lo_ok, hi_ok=None) -> str | None:
    if not (isinstance(r, list) and len(r) == 2 and r[0] < r[1]):
        return f"{name}: {field} {r}, want a min under a max"
    if not (lo_ok(r[0]) and (hi_ok or lo_ok)(r[1])):
        return f"{name}: {field} {r} is out of range"
    return None


def scatter_problems(scatter: dict, paint_names: list[str], table: dict,
                     manifest_block: list | None) -> list[str]:
    """pure: what is wrong between build.json's scatter block, its paint layers, the scatter table and
    the manifest block."""
    out = []
    classes = scatter.get("classes", [])
    got_names = [c["class"] for c in classes]
    for name in table:
        if name not in got_names:
            out.append(f"{name}: in the scatter table, missing from build.json")
    for c in classes:
        n = c["class"]
        for layer in c["layers"]:
            if layer not in paint_names:
                out.append(f"{n}: layer {layer} is not a paint layer")
        if c["branch"] not in scatter_tuning.ALL_BRANCHES:
            out.append(f"{n}: branch {c['branch']} is not one of {', '.join(scatter_tuning.ALL_BRANCHES)}")
        if c["density_param"] not in scatter_tuning.DENSITY_PARAMS:
            out.append(f"{n}: density parameter {c['density_param']} is not one of the eight")
        if not c["density_per_m2"] > 0:
            out.append(f"{n}: density {c['density_per_m2']} per m2, want above 0")
        for field, ok in (("scale", lambda v: v > 0), ("weight", lambda v: 0 <= v <= 1),
                          ("cull_m", lambda v: v > 0)):
            p = _range_problem(n, field, c[field], ok)
            if p:
                out.append(p)
        if not 0 < c["slope_max_deg"] <= 90:
            out.append(f"{n}: slope limit {c['slope_max_deg']} deg, want 0 to 90")
        want = table.get(n)
        if want is not None:
            for field, value in want.items():
                if c.get(field) != value:
                    out.append(f"{n}: {field} {c.get(field)}, the table gives {value}")
    for b in scatter.get("branches", []):
        if b not in scatter_tuning.BRANCHES:
            out.append(f"branch {b} is not a known branch")
    missing = [k for k in scatter_tuning.PARAMETERS if k not in scatter.get("parameters", {})]
    if missing:
        out.append(f"parameters missing: {', '.join(missing)}")
    patch = scatter.get("patch")
    if patch and not (patch["x_min_cm"] < patch["x_max_cm"] and patch["y_min_cm"] < patch["y_max_cm"]):
        out.append("the patch's bounds have a min over a max")
    if manifest_block is None:
        out.append("site.json has no scatter_assets block")
    else:
        if manifest_block != scatter_assets_block(scatter):
            out.append("site.json's scatter_assets do not match build.json's classes")
        for m in manifest_block:
            for k in ("source", "date", "license"):
                if not str(m.get(k) or "").strip():
                    out.append(f"{m.get('class')}: site.json has no {k}")
    return out


@REGISTRY.check(
    "unreal.scatter",
    "every scatter class in build.json sits on paint layers that exist, names a known branch, keeps its "
    "numbers in range and matches the scatter table, and site.json records the source, date and license "
    "of each",
    stage="gating", threshold=0, unit="problems",
)
def scatter(pkg: SitePackage) -> Outcome:
    block = pkg.build.get("scatter")
    if not block:
        return no_result("no result: build.json has no scatter block, before schema 0.5.0 or no scatter")
    names = [p["name"] for p in pkg.build.get("paint_layers", [])]
    table = {c["class"]: {k: v for k, v in c.items() if k != "class"} for c in scatter_tuning.classes_block()}
    problems = scatter_problems(block, names, table, pkg.manifest.get("scatter_assets"))
    n = len(block["classes"])
    ok = f"{n} scatter classes on {len(names)} paint layers, {len(block['branches'])} branches"
    return Outcome(not problems, len(problems), _first(problems, ok), "unreal/build.json")
