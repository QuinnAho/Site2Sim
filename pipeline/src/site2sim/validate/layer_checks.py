"""the checks of lane 1c step 2: each layer's values, the vectors, the attribution file, and the first
registration measure (rung v2). registered in the same registry, after the step 1 checks.

a check on a layer the package does not have passes with "no ... layer" in its evidence: a site
whose request names no canopy has nothing to check there.
"""

from __future__ import annotations

import numpy as np
import pyproj
import shapely

from site2sim.checks.registry import Outcome, no_result
from site2sim.package import ATTRIBUTION, read_json
from site2sim.package.attribution import attribution_md
from site2sim.process.site_grid import site_grid
from site2sim.process.slope import slope_deg as horn_slope_deg
from site2sim.process.vector_grid import read_site_vector
from site2sim.validate import tuning as T
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.registration import best_shift, highpass, ndvi, weak_reason
from site2sim.validate.subject import SitePackage


def range_problems(name: str, a: np.ndarray, lo: float, hi: float, stats: dict, unit: str) -> list[str]:
    """empty cells, values outside lo .. hi, and listed stats that are not the layer's."""
    problems = []
    empty = ~np.isfinite(a)
    if empty.any():
        r, c = np.argwhere(empty)[0]
        problems.append(f"{name}: {int(empty.sum())} empty cells, first at row {r}, col {c}")
    good = a[~empty]
    if not good.size:
        return problems
    amin, amax = float(good.min()), float(good.max())
    if amin < lo or amax > hi:
        problems.append(f"{name}: {amin:.3f} .. {amax:.3f} {unit} is outside {lo} .. {hi}")
    if stats.get("min") != amin or stats.get("max") != amax:
        listed = f"{stats.get('min')} .. {stats.get('max')}"
        problems.append(f"{name}: site.json says {listed}, the layer is {amin} .. {amax}")
    return problems


@REGISTRY.check(
    "canopy.values",
    "canopy heights are finite, with no empty cell, between 0 and 100 m, and match the listed stats",
    stage="gating", threshold=[T.CANOPY_MIN_M, T.CANOPY_MAX_M], unit="m",
)
def canopy_values(pkg: SitePackage) -> Outcome:
    if not pkg.has_layer("canopy"):
        return no_result("no result: no canopy layer in this package, nothing to check")
    a = pkg.rasters["canopy"][0]
    problems = range_problems("canopy", a, T.CANOPY_MIN_M, T.CANOPY_MAX_M, pkg.layer("canopy")["stats"], "m")
    measured = {"min_m": float(np.nanmin(a)), "max_m": float(np.nanmax(a))}
    ok = f"{measured['min_m']:.2f} .. {measured['max_m']:.2f} m"
    return Outcome(not problems, measured, _first(problems, ok))


@REGISTRY.check(
    "slope.values",
    "slope is finite, between 0 and 90 degrees, and is what horn's rule gives from the height layer",
    stage="gating", threshold=T.SLOPE_RECOMPUTE_TOL_DEG, unit="deg",
)
def slope_values(pkg: SitePackage) -> Outcome:
    if not pkg.has_layer("slope"):
        return no_result("no result: no slope layer in this package, nothing to check")
    a = pkg.rasters["slope"][0]
    stats = pkg.layer("slope")["stats"]
    problems = range_problems("slope", a, T.SLOPE_MIN_DEG, T.SLOPE_MAX_DEG, stats, "deg")
    want = horn_slope_deg(pkg.height(), pkg.request.pitch_m)
    worst = float(np.nanmax(np.abs(a.astype(np.float64) - want)))
    if not worst <= T.SLOPE_RECOMPUTE_TOL_DEG:
        problems.append(f"slope differs from the height layer's own slope by up to {worst:.4f} deg")
    return Outcome(not problems, worst, _first(problems, f"up to {float(np.nanmax(a)):.2f} deg, recomputed"))


@REGISTRY.check(
    "imagery.values",
    "the imagery layer has 4 named uint8 bands (red, green, blue, near infrared) and none is blank",
    stage="gating", threshold=T.IMAGERY_MIN_STD_DN, unit="dn",
)
def imagery_values(pkg: SitePackage) -> Outcome:
    if not pkg.has_layer("imagery"):
        return no_result("no result: no imagery layer in this package, nothing to check")
    names = list(pkg.layer("imagery").get("bands", []))
    a = pkg.bands("imagery")
    problems = []
    if a.dtype != np.uint8:
        problems.append(f"imagery is {a.dtype}, want uint8")
    if names != list(T.IMAGERY_BANDS) or a.shape[0] != len(T.IMAGERY_BANDS):
        problems.append(f"imagery has {a.shape[0]} bands named {names}, want {list(T.IMAGERY_BANDS)}")
    stds = [float(b.std(dtype=np.float64)) for b in a]
    for i, sd in enumerate(stds):
        if sd < T.IMAGERY_MIN_STD_DN:
            problems.append(f"band {i + 1} is blank, std {sd:.3f} dn")
    measured = {"bands": int(a.shape[0]), "std_dn": stds}
    ok = f"{a.shape[0]} bands, std {min(stds):.1f} dn at least"
    return Outcome(not problems, measured, _first(problems, ok))


@REGISTRY.check(
    "classes.codes", "every class layer's codes are in its code table, and the table is the raw one",
    stage="gating", threshold=0, unit="codes",
)
def classes_codes(pkg: SitePackage) -> Outcome:
    problems, seen = [], {}
    for lay in pkg.manifest["layers"]:
        if "classes" not in lay:
            continue
        table = read_json(pkg.path(lay["classes"]["file"]))
        raw_table = read_json(pkg.path(lay["raw"]["record"]).parent / "classes.json")
        if table != raw_table:
            problems.append(f"{lay['id']}: the code table is not the raw one")
        known = {int(k) for k in table.get("classes", {})}
        codes = {int(v) for v in np.unique(pkg.rasters[lay["id"]][0])}
        unknown = sorted(codes - known)
        if unknown:
            problems.append(f"{lay['id']}: codes {unknown[:5]} are not in its table")
        seen[lay["id"]] = len(codes)
    ok = f"codes used per layer {seen}, all in their tables"
    return Outcome(not problems, len(problems), _first(problems, ok))


@REGISTRY.check(
    "vectors.geometry", "every vector file is geoparquet in the site frame, its features valid, not empty, "
    "inside the site square, and as many as site.json lists",
    stage="gating", threshold=T.VECTOR_EDGE_TOL_M, unit="m",
)
def vectors_geometry(pkg: SitePackage) -> Outcome:
    half, (ce, cn) = pkg.request.site_half_m, pkg.request.centre_m
    site_crs = pyproj.CRS.from_user_input(site_grid(pkg.request).crs)
    problems, worst, total = [], 0.0, 0
    for v in pkg.vectors:
        _, geoms, meta = read_site_vector(pkg.path(v["file"]))
        crs = meta.get("columns", {}).get(meta.get("primary_column", ""), {}).get("crs")
        if crs is None or not pyproj.CRS.from_json_dict(crs).equals(site_crs):
            problems.append(f"{v['id']}: the geo metadata does not name the site frame")
        if len(geoms) != v["features"]["kept"]:
            problems.append(f"{v['id']}: {len(geoms)} features, site.json lists {v['features']['kept']}")
        total += len(geoms)
        for i, g in enumerate(geoms):
            if g is None or g.is_empty:
                problems.append(f"{v['id']} row {i}: empty geometry")
                continue
            if not g.is_valid:
                problems.append(f"{v['id']} row {i}: invalid, {shapely.is_valid_reason(g)}")
            out = float(np.max(np.abs(shapely.bounds(g) - (ce, cn, ce, cn)))) - half
            worst = max(worst, out)
            if out > T.VECTOR_EDGE_TOL_M:
                problems.append(f"{v['id']} row {i}: reaches {out:.3f} m outside the square")
    ok = f"{len(pkg.vectors)} files, {total} features inside the square"
    return Outcome(not problems, max(worst, 0.0), _first(problems, ok))


@REGISTRY.check(
    "attribution.file",
    "ATTRIBUTION.md is exactly what the layers' source blocks give: every source, its license and its "
    "credit line",
    stage="gating", threshold=0, unit="problems",
)
def attribution_file(pkg: SitePackage) -> Outcome:
    p = pkg.path(ATTRIBUTION)
    if not p.exists():
        return Outcome(False, 1, f"no {ATTRIBUTION}", ATTRIBUTION)
    credits = [(lay["id"], lay["source"]) for lay in [*pkg.manifest["layers"], *pkg.vectors]]
    got = p.read_text(encoding="utf-8")
    problems = [f"names no source, license or credit for {lid} ({src.get('name')})" for lid, src in credits
                if not all(str(src.get(k, "")) in got for k in ("name", "license", "credit"))]
    if not problems and got != attribution_md(credits):
        problems.append("differs from the text the source blocks give")
    ok = f"{len(credits)} layers credited"
    return Outcome(not problems, len(problems), _first(problems, ok), ATTRIBUTION)


@REGISTRY.check(
    "registration.canopy_ndvi", "the shift that lines the canopy layer up best with the imagery's vegetation "
    "index, in metres east and north, is under 1.5 cells, and a match too weak to trust is no result "
    "(rung v2)",
    stage="measured", threshold=T.REG_THRESHOLD_CELLS, unit="cells",
)
def registration_canopy_ndvi(pkg: SitePackage) -> Outcome:
    if not (pkg.has_layer("canopy") and pkg.has_layer("imagery")):
        return no_result("no result: nothing to compare, needs the canopy and imagery layers")
    names = pkg.layer("imagery")["bands"]
    img = pkg.bands("imagery")
    v = ndvi(img[names.index("red")], img[names.index("nir")])
    canopy = pkg.rasters["canopy"][0]
    pitch = pkg.request.pitch_m
    s = max(1, int(round(T.REG_MAX_SHIFT_M / pitch)))
    r = best_shift(highpass(v, T.REG_HIGHPASS_CELLS), highpass(canopy, T.REG_HIGHPASS_CELLS), s)
    # a peak dy rows down means the canopy's content sits south of the imagery's
    east, north = r["dx_sub_cells"] * pitch, -r["dy_sub_cells"] * pitch
    cells = float(np.hypot(r["dx_sub_cells"], r["dy_sub_cells"]))
    measured = {"east_m": east, "north_m": north, "shift_cells": cells, "search_m": s * pitch, **r}
    psr = r["sharpness_psr"]
    note = (f"canopy sits {east:.2f} m east and {north:.2f} m north of the imagery, peak r {r['peak_r']:.3f} "
            f"against {r['zero_r']:.3f} unshifted, sharpness {psr if psr is None else round(psr, 2)}")
    where = "layers/canopy.tif, layers/imagery.tif"
    why = weak_reason(r, T.REG_MIN_PSR)
    if why:
        return no_result(f"weak match, no result: {why}. {note}. not a pass", {**measured, "why": why}, where)
    return Outcome(cells <= T.REG_THRESHOLD_CELLS, measured, note, where)
