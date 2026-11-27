"""rungs v1 and v2 of the validation ladder: the first checks that ask "does it match the real place".

v1 compares the package's heights with a reference surface model the build never used. v2 lines up
pairs of layers from different sources that see the same thing. the rules are pure (terrain.py,
registration.py, pairs.py). the glue here gathers the package's arrays, calls them and words the
result. one check per function, so each is easy to delete.

stages: v1's three are proven (green on the example site, red on their faults in the gate) but do not
gate. the golden gorge is all forest, so v1 reads no result there, which never gates. v2's new pairs
stay measured: on the example site water and streams are weak matches, and roads sit 1.56 cells off
against the 1.5 cell starting value. see the lane note, result of step 4.

a comparison that has too little to go on says "no result" (registry.no_result): not a pass and not
a fail. a green here has to mean the two sources agreed, never that there was nothing to compare.
"""

from __future__ import annotations

import weakref

import numpy as np
import pyproj
import rasterio

from site2sim.checks.registry import Outcome, no_result
from site2sim.fetch import file_sha256
from site2sim.package import read_json
from site2sim.request import site_hash
from site2sim.validate import tuning as T
from site2sim.validate.package_checks import REGISTRY
from site2sim.validate.subject import SitePackage
from site2sim.validate.terrain import best_offset, block_stats, compared_cells, difference_stats, open_ground

REF_SLOT = "ref_elevation"
_MEMO: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def memo(pkg: SitePackage, key: str, fn):
    """one computation shared by the checks of a rung, once per package."""
    d = _MEMO.setdefault(pkg, {})
    if key not in d:
        d[key] = fn(pkg)
    return d[key]


def reference(pkg: SitePackage) -> tuple[dict | None, str]:
    """the reference site.json lists, its record and its pixels, or None and why it cannot be used."""
    refs = [r for r in pkg.manifest.get("references", []) if r["id"] == REF_SLOT]
    if not refs:
        return None, f"site.json lists no {REF_SLOT} reference"
    e = refs[0]
    if file_sha256(pkg.path(e["file"])) != e["sha256"]:
        return None, f"{e['file']} does not match its listed hash"
    rec = read_json(pkg.path(e["record"]))
    if rec.get("site_sha256") != site_hash(pkg.request):
        return None, f"{e['record']} was fetched for another site geometry"
    with rasterio.open(pkg.path(e["file"])) as ds:
        data, tr, crs = ds.read(1).astype(np.float64), ds.transform, ds.crs.to_string()
    return {"entry": e, "record": rec, "data": data, "transform": tr, "crs": crs}, ""


def water_mask(pkg: SitePackage) -> tuple[np.ndarray | None, str]:
    s = pkg.surfaces.get("water_bed") if pkg.manifest.get("ground") else None
    if s is None:
        return None, "no water mask in this package, so water is not left out"
    return s[0] > 0, "water left out by the water_bed mask"


def datum_gap(pkg: SitePackage, ref_rec: dict) -> tuple[float | None, str]:
    """reference minus package expected from the two vertical datums alone, and where the figure is from.

    a height above a geoid is the ellipsoid height less the geoid height, so for one ground point the
    reference reads higher by n(package datum) - n(reference datum).
    """
    pkg_datum = pkg.manifest["frame"].get("vertical_datum")
    ref_datum = ref_rec.get("vertical_datum")
    if pkg_datum == ref_datum:
        return 0.0, f"both heights are {pkg_datum}"
    geoid = ref_rec.get("extra", {}).get("geoid_at_centre", {})
    n_pkg = geoid.get(pkg_datum, {}).get("geoid_m")
    n_ref = geoid.get(ref_datum, {}).get("geoid_m")
    if n_pkg is None or n_ref is None:
        return None, f"the gap between {pkg_datum} and {ref_datum} is not known here, so the bias holds it"
    gap = n_pkg - n_ref
    return gap, (f"{gap:+.2f} m from the datums: geoid {n_pkg:.2f} m under {pkg_datum} less {n_ref:.2f} m "
                 f"under {ref_datum}, the proj cdn grids at the site centre (fetch record), with nad83 and "
                 f"wgs 84 taken as one ellipsoid as the build does, good to about a metre")


def site_to_ref_pixels(pkg: SitePackage, ref: dict, tr) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """each package cell centre in the reference's pixel units, and the local metres-to-pixels matrix."""
    rows, cols = pkg.height().shape
    t = pyproj.Transformer.from_crs(pkg.manifest["frame"]["crs"], ref["crs"], always_xy=True)
    e = tr.c + (np.arange(cols) + 0.5) * tr.a
    n = tr.f + (np.arange(rows) + 0.5) * tr.e
    ee, nn = np.meshgrid(e, n)
    x, y = t.transform(ee.ravel(), nn.ravel())
    rt = ref["transform"]
    fx = ((np.asarray(x) - rt.c) / rt.a).reshape(rows, cols)
    fy = ((np.asarray(y) - rt.f) / rt.e).reshape(rows, cols)
    # reference pixels per metre east and north at the centre, from 100 m steps
    px, py = t.transform([0.0, 100.0, 0.0], [0.0, 0.0, 100.0])
    px = (np.asarray(px) - rt.c) / rt.a
    py = (np.asarray(py) - rt.f) / rt.e
    jac = np.array([[px[1] - px[0], px[2] - px[0]], [py[1] - py[0], py[2] - py[0]]]) / 100.0
    return fx, fy, jac


def v1_compute(pkg: SitePackage) -> dict:
    if REF_SLOT not in pkg.request.modules:
        # the same rule as a missing layer: a request that names no reference has nothing to compare
        return {"result": None, "reason": f"the request names no {REF_SLOT}", "not_asked": True}
    ref, why = reference(pkg)
    if ref is None:
        return {"result": None, "reason": why}
    if not (pkg.has_layer("canopy") and pkg.has_layer("slope")):
        return {"result": None, "reason": "needs the canopy and slope layers to find open ground",
                "nothing_to_compare": True}
    water, water_note = water_mask(pkg)
    h = pkg.height()
    canopy = pkg.rasters["canopy"][0]
    slope = pkg.rasters["slope"][0]
    is_open = open_ground(canopy, slope, np.zeros(h.shape, bool) if water is None else water,
                          T.V1_OPEN_CANOPY_M, T.V1_OPEN_SLOPE_DEG)
    fx, fy, jac = site_to_ref_pixels(pkg, ref, pkg.rasters["height"][1])
    n, means = block_stats(fx, fy, {"h": h, "open": is_open, "canopy": canopy}, ref["data"].shape)
    pitch = pkg.request.pitch_m
    full = 1.0 / abs(np.linalg.det(jac)) / (pitch * pitch)
    sel = compared_cells(n, means["open"], full, T.V1_COVER_MIN, T.V1_OPEN_SHARE_MIN)
    gap, gap_note = datum_gap(pkg, ref["record"])
    stats = difference_stats(ref["data"][sel], means["h"][sel], 0.0 if gap is None else gap)
    rows, cols = np.nonzero(sel)
    canopy_on = float(np.mean(means["canopy"][sel])) if stats["cells"] else None
    enough = stats["cells"] >= T.V1_MIN_CELLS
    out = {
        "result": stats if enough else None,
        "reason": "" if enough else f"{stats['cells']} open reference cells, fewer than {T.V1_MIN_CELLS}",
        "nothing_to_compare": not enough,
        "min_cells": T.V1_MIN_CELLS,
        **stats,
        "open_share_of_site": float(is_open.mean()),
        "datum_gap_m": gap,
        "datum_note": gap_note,
        "canopy_on_compared_m": canopy_on,
        "water_note": water_note,
        "ref_cell_m": [float(1 / np.hypot(*jac[:, 0])), float(1 / np.hypot(*jac[:, 1]))],
        "reference": ref["entry"]["source"]["name"],
    }
    if stats["cells"] >= T.V1_MIN_CELLS:
        s = best_offset(ref["data"], cols + 0.5, rows + 0.5, means["h"][sel], T.V1_SEARCH_CELLS,
                        T.V1_SEARCH_STEP_CELLS)
        out["shift"] = s
        if s["dx_cells"] is not None:
            # the reference's content sits (dx, dy) pixels from the package's, so the package sits minus that
            east, north = np.linalg.solve(jac, [-s["dx_cells"], -s["dy_cells"]])
            out["shift"].update(east_m=float(east), north_m=float(north),
                                shift_cells=float(np.hypot(s["dx_cells"], s["dy_cells"])))
    return out


def expected_note(v: dict) -> str:
    canopy = v.get("canopy_on_compared_m")
    top = "" if canopy is None else (f", plus 0 to {canopy:.2f} m from what stands on the compared cells "
                                     f"(the canopy layer's mean there: the reference is a surface model)")
    return f"expected ref - package: {v['datum_note']}{top}"


def v1_no_result(v: dict) -> Outcome:
    """v1 could not compare. no reference asked for or too little open ground is no result, a broken
    reference is a fail. layers.complete is what fails a package whose reference record is missing."""
    if v.get("not_asked"):
        return no_result(f"no result: nothing to compare, {v['reason']}")
    if v.get("nothing_to_compare"):
        measured = {k: v[k] for k in ("cells", "min_cells", "open_share_of_site") if k in v}
        return no_result(f"no result: {v['reason']}. this is not a pass", measured or None)
    return Outcome(False, None, f"the reference cannot be used: {v['reason']}")


@REGISTRY.check(
    "terrain.v1_bias", "on open ground, the package's heights averaged to the reference's 30 m cells sit "
    "within 2 m of the reference once the datum gap is taken off (rung v1, catches gross errors only)",
    stage="proven", threshold=T.V1_BIAS_MAX_M, unit="m",
)
def terrain_v1_bias(pkg: SitePackage) -> Outcome:
    v = memo(pkg, "v1", v1_compute)
    if v["result"] is None:
        return v1_no_result(v)
    r = v["residual_bias_m"]
    measured = {k: v[k] for k in ("cells", "bias_m", "residual_bias_m", "datum_gap_m", "canopy_on_compared_m",
                                  "open_share_of_site", "ref_cell_m")}
    note = (f"ref - package {v['bias_m']:+.2f} m over {v['cells']} open cells, {r:+.2f} m once the datum gap "
            f"is off. {expected_note(v)}. {v['water_note']}")
    return Outcome(abs(r) <= T.V1_BIAS_MAX_M, measured, note, v["reference"])


@REGISTRY.check(
    "terrain.v1_rmse", "on open ground, the rms difference between the package's heights averaged to the "
    "reference's cells and the reference, less the datum gap, is under 5 m (rung v1, gross errors only)",
    stage="proven", threshold=T.V1_RMSE_MAX_M, unit="m",
)
def terrain_v1_rmse(pkg: SitePackage) -> Outcome:
    v = memo(pkg, "v1", v1_compute)
    if v["result"] is None:
        return v1_no_result(v)
    measured = {k: v[k] for k in ("cells", "rmse_m", "std_m")}
    note = (f"rmse {v['rmse_m']:.2f} m, spread {v['std_m']:.2f} m over {v['cells']} open cells. it cannot "
            f"measure 1 m lidar terrain: the reference is coarser and less accurate than the input")
    return Outcome(v["rmse_m"] <= T.V1_RMSE_MAX_M, measured, note, v["reference"])


@REGISTRY.check(
    "terrain.v1_shift", "the horizontal shift that lines the package's open-ground heights up best with the "
    "reference is under half a reference cell, and sliding off it raises the spread enough to trust it",
    stage="proven", threshold=T.V1_SHIFT_MAX_CELLS, unit="cells",
)
def terrain_v1_shift(pkg: SitePackage) -> Outcome:
    v = memo(pkg, "v1", v1_compute)
    if v["result"] is None:
        return v1_no_result(v)
    s = v["shift"]
    if s["dx_cells"] is None:
        return no_result("no result: the shift search runs off the reference window, not a pass", s)
    weak = s["rise_m"] is None or s["rise_m"] < T.V1_SHIFT_MIN_RISE_M or s["on_search_edge"]
    note = (f"the package sits {s['east_m']:.1f} m east and {s['north_m']:.1f} m north of the reference "
            f"({s['shift_cells']:.2f} cells), spread {s['std_best_m']:.2f} m there against "
            f"{s['std_zero_m']:.2f} m unshifted, rising "
            + ("an unknown amount" if s["rise_m"] is None else f"{s['rise_m']:.2f} m") + " one cell away")
    if weak:
        return no_result(f"weak match, no result: {note}. the ground is too even to place a shift", s)
    return Outcome(s["shift_cells"] <= T.V1_SHIFT_MAX_CELLS, s, note, v["reference"])


# rung v2 ------------------------------------------------------------------------------------------


def ribbons(pkg: SitePackage, vector_id: str) -> np.ndarray | None:
    """a mapped vector file drawn on the site grid as ribbons, or None when the package has none."""
    from rasterio.features import rasterize

    from site2sim.process.vector_grid import read_site_vector

    v = next((x for x in pkg.vectors if x["id"] == vector_id), None)
    if v is None:
        return None
    _, geoms, _ = read_site_vector(pkg.path(v["file"]))
    shapes = [(g.buffer(T.V2_RIBBON_HALF_M), 1) for g in geoms if g is not None and not g.is_empty]
    h = pkg.height()
    if not shapes:
        return np.zeros(h.shape, np.float32)
    return rasterize(shapes, out_shape=h.shape, transform=pkg.rasters["height"][1], fill=0,
                     dtype="uint8").astype(np.float32)


def imagery_band(pkg: SitePackage, name: str) -> np.ndarray:
    names = pkg.layer("imagery")["bands"]
    return memo(pkg, "imagery", lambda p: p.bands("imagery"))[names.index(name)]


def v2_fields(pkg: SitePackage, pair: str) -> tuple[np.ndarray, np.ndarray, str] | str:
    """(reference field, moving field, what is compared) for a pair, or why it cannot run."""
    from site2sim.validate.pairs import flat, lowness, water_index
    from site2sim.validate.registration import ndvi

    if pair == "water":
        if not (pkg.has_layer("imagery") and pkg.has_layer("slope")):
            return "needs the imagery and slope layers"
        wet = water_index(imagery_band(pkg, "green"), imagery_band(pkg, "nir"))
        flats = flat(pkg.rasters["slope"][0], T.V2_WATER_FLAT_DEG)
        return wet, flats, "flat terrain against the imagery's water"
    if pair == "roads":
        lines = ribbons(pkg, "segment")
        if lines is None or not pkg.has_layer("imagery"):
            return "needs the mapped segments and the imagery layer"
        bare = -ndvi(imagery_band(pkg, "red"), imagery_band(pkg, "nir"))
        return bare, lines, "mapped roads and paths against the imagery's bare ribbons"
    lines = ribbons(pkg, "flowlines")
    if lines is None:
        return "needs the mapped flowlines"
    k = int(round(T.V2_LOW_BOX_M / pkg.request.pitch_m)) | 1
    return lowness(pkg.height(), k), lines, "mapped streams against the terrain's low lines"


def v2_compute(pkg: SitePackage, pair: str) -> dict:
    from site2sim.validate.pairs import block_mean, site_and_quarters

    got = v2_fields(pkg, pair)
    if isinstance(got, str):
        return {"not_run": got}
    ref, mov, what = got
    k = T.V2_BLOCK_CELLS[pair]
    cell = k * pkg.request.pitch_m
    s = max(1, int(round(T.V2_SEARCH_M[pair] / cell)))
    out = site_and_quarters(block_mean(ref, k), block_mean(mov, k), s, cell, T.REG_MIN_PSR,
                            T.V2_MIN_LIT_BLOCKS)
    return {**out, "what": what, "block_m": cell, "search_m": s * cell}


def v2_outcome(pkg: SitePackage, pair: str, moving: str, against: str) -> Outcome:
    v = memo(pkg, f"v2_{pair}", lambda p: v2_compute(p, pair))
    if "not_run" in v:
        return no_result(f"no result: nothing to compare, {v['not_run']}")
    site = v["site"]
    quarters = ", ".join(
        f"{q} weak" if v[q]["weak"] else f"{q} {v[q]['east_m']:+.1f} e {v[q]['north_m']:+.1f} n"
        for q in ("nw", "ne", "sw", "se"))
    if site["weak"]:
        return no_result(f"weak match, no result: {site['why']}. quarters: {quarters}. not a pass", v)
    limit = T.REG_THRESHOLD_CELLS * pkg.request.pitch_m
    cells = float(np.hypot(site["east_m"], site["north_m"])) / pkg.request.pitch_m
    spread = v["quarter_spread_m"]
    note = (f"{moving} sit {site['east_m']:.1f} m east and {site['north_m']:.1f} m north of {against}, "
            f"peak r {site['peak_r']:.3f} against {site['zero_r']:.3f} unshifted, sharpness "
            f"{site['sharpness_psr']:.2f}. quarters: {quarters}, {v['quarters_trusted']} trusted"
            + ("" if spread is None else f", {spread:.1f} m apart"))
    ok = cells <= T.REG_THRESHOLD_CELLS and (spread is None or spread <= T.V2_QUARTER_SPREAD_MAX_M)
    return Outcome(bool(ok), {**v, "shift_cells": cells, "limit_m": limit}, note)


@REGISTRY.check(
    "registration.water_terrain", "water as the terrain sees it (flat) and as the imagery sees it (dark in "
    "near infrared) line up within 1.5 cells, on the site and its quarters alike (rung v2)",
    stage="measured", threshold=T.REG_THRESHOLD_CELLS, unit="cells",
)
def registration_water_terrain(pkg: SitePackage) -> Outcome:
    return v2_outcome(pkg, "water", "the terrain's flats", "the imagery's water")


@REGISTRY.check(
    "registration.roads_imagery", "mapped roads and paths and the bare ribbons in the imagery line up "
    "within 1.5 cells, on the site and its quarters alike (rung v2)",
    stage="measured", threshold=T.REG_THRESHOLD_CELLS, unit="cells",
)
def registration_roads_imagery(pkg: SitePackage) -> Outcome:
    return v2_outcome(pkg, "roads", "the mapped roads", "the imagery's bare ribbons")


@REGISTRY.check(
    "registration.streams_terrain", "mapped streams and the terrain's low lines line up within 1.5 cells, on "
    "the site and its quarters alike (rung v2)",
    stage="measured", threshold=T.REG_THRESHOLD_CELLS, unit="cells",
)
def registration_streams_terrain(pkg: SitePackage) -> Outcome:
    return v2_outcome(pkg, "streams", "the mapped streams", "the terrain's low lines")
