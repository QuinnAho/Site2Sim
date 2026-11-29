"""the placement of the trees (lane 2e), held to the tree table, the heights and the manifest's record.

a package whose build.json has no trees.assets (before 0.6.0, or no tree table) gives no result.
"""

from __future__ import annotations

import csv
import io

import numpy as np

from site2sim.checks.registry import Outcome, no_result
from site2sim.process import tree_assets as A
from site2sim.process import tree_place as place
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import site_grid
from site2sim.process.trees import TREES_CSV, columns_for
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

PLACE_COLUMNS = ("variant", "yaw_deg", "scale", "base_z_cm")


def asset_problems(assets: list[dict], bounds, manifest_block: list | None) -> list[str]:
    """pure: what is wrong between build.json's tree variants, the asset table and the manifest's record."""
    out = []
    got = {a["variant"]: a for a in assets}
    for want in A.assets_block():
        a = got.get(want["variant"])
        if a is None:
            out.append(f"{want['variant']}: in the asset table, missing from build.json")
        elif a != want:
            out.append(f"{want['variant']}: build.json gives {a}, the table gives {want}")
    for v in got:
        if v not in {w["variant"] for w in A.assets_block()}:
            out.append(f"{v}: in build.json, not in the asset table")
    if bounds and not (bounds["x_min_cm"] < bounds["x_max_cm"] and bounds["y_min_cm"] < bounds["y_max_cm"]):
        out.append("the bounds have a min over a max")
    if manifest_block is None:
        out.append("site.json has no tree_assets block")
    else:
        if all(a["asset"] in A.ASSETS for a in assets) and manifest_block != A.packs_block(assets):
            out.append("site.json's tree_assets do not match build.json's assets")
        for m in manifest_block:
            for k in ("source", "date", "license"):
                if not str(m.get(k) or "").strip():
                    out.append(f"{m.get('asset')}: site.json has no {k}")
    return out


def row_problems(variant, height_cm, scale, base_cm, ground_cm, assets: list[dict]) -> list[str]:
    """pure: per-row rules on arrays. a variant is a name in build.json, a scale is the row's height over
    the variant's bounds height to SCALE_REL_TOL, each base is at or under the ground at the tree's centre and
    no more than BASE_UNDER_MAX_CM under it."""
    out = []
    bounds = {a["variant"]: a["bounds_height_m"] for a in assets}
    known = np.array([v in bounds for v in variant], dtype=bool)
    if not known.all():
        i = int(np.argmin(known))
        out.append(f"{int((~known).sum())} rows name a variant build.json does not list, first row {i}: "
                   f"{variant[i]!r}")
    b = np.array([bounds.get(v, np.nan) for v in variant], dtype=np.float64)
    want = np.asarray(height_cm, np.float64) / 100.0 / b
    bad = known & ~(np.abs(scale - want) <= T.SCALE_REL_TOL * want)
    if bad.any():
        i = int(np.argmax(bad))
        out.append(f"{int(bad.sum())} scales are not height over bounds height, first row {i}: scale "
                   f"{scale[i]:.4f}, want {want[i]:.4f}")
    over = base_cm - ground_cm
    up = ~(over <= 0.0)
    if up.any():
        i = int(np.argmax(up))
        out.append(f"{int(up.sum())} bases are above the ground at their tree's centre, first row {i}: "
                   f"{over[i] / 100:.2f} m above")
    down = ~(over >= -T.BASE_UNDER_MAX_CM)
    if down.any():
        i = int(np.argmax(down))
        out.append(f"{int(down.sum())} bases are more than {T.BASE_UNDER_MAX_CM / 100:g} m under the ground, "
                   f"first row {i}: {-over[i] / 100:.2f} m under")
    return out


@REGISTRY.check(
    "unreal.trees",
    "every row of trees.csv names a variant in build.json, its scale is its height over that variant's "
    "bounds height, its base is at or under the ground at its centre and no more than 3 m under it, "
    "and site.json records the source, date and license of each tree asset",
    stage="gating", threshold=0, unit="problems",
)
def trees(pkg: SitePackage) -> Outcome:
    block = pkg.build.get("trees", {})
    if "assets" not in block:
        return no_result("no result: build.json has no tree assets, before schema 0.6.0 or no tree table")
    problems = asset_problems(block["assets"], block.get("bounds"), pkg.manifest.get("tree_assets"))
    rows = list(csv.reader(io.StringIO(pkg.path(TREES_CSV).read_text(encoding="utf-8"))))
    want_cols = columns_for(pkg.build)
    if not rows or tuple(rows[0]) != want_cols:
        problems.append(f"the csv header is {rows[0] if rows else None}, want {list(want_cols)}")
        return Outcome(False, len(problems), _first(problems, ""), TREES_CSV)
    body = rows[1:]
    if body:
        col = {c: i for i, c in enumerate(rows[0])}
        num = lambda name: np.array([float(r[col[name]]) for r in body])  # noqa: E731
        east, north = num("x_cm") / 100.0, -num("y_cm") / 100.0
        ground = place.triangles_clamped(pkg.height().astype(np.float64), site_grid(pkg.request).transform,
                                         east, north) * 100.0
        problems += row_problems([r[col["variant"]] for r in body], num("height_cm"), num("scale"),
                                 num("base_z_cm"), ground, block["assets"])
    n_var = len({r[rows[0].index("variant")] for r in body})
    ok = f"{len(body)} trees on {n_var} variants, {len(block['assets'])} variants in build.json"
    return Outcome(not problems, len(problems), _first(problems, ok), TREES_CSV)
