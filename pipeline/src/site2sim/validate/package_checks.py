"""the site package checks: site2sim's own part, registered in the generic registry.

each check reads the package through SitePackage and returns an Outcome with its measured value.
a check is marked proven or gating only when a fault in faults.py turns it red (a test enforces it).
"""

from __future__ import annotations

import numpy as np
import pyproj
import rasterio

from site2sim.checks.registry import Outcome, Registry
from site2sim.fetch import file_sha256
from site2sim.frames.anchor import pitches_off_lattice
from site2sim.frames.height_encoding import encoding_for_relief
from site2sim.package import HEIGHT_PNG, SCHEMA_VERSION, read_json
from site2sim.package.manifest import frame_block
from site2sim.package.schema import BUILD_SCHEMA, SITE_SCHEMA, schema_errors
from site2sim.package.unreal import build_json, encoding_from_dict, ground_build_fields
from site2sim.process.engine_wet import WET_PNG, wet_block
from site2sim.process.site_grid import site_grid
from site2sim.request import request_hash, site_hash
from site2sim.validate import tuning as T
from site2sim.validate.sampling import bilinear_at, diff_fields, max_3x3, slope_deg
from site2sim.validate.subject import SitePackage

REGISTRY = Registry()


def _major(v: str) -> str:
    return str(v).split(".", 1)[0]


def _first(problems: list[str], ok: str) -> str:
    return "; ".join(problems[:3]) + (f" (+{len(problems) - 3} more)" if len(problems) > 3 else "") or ok


@REGISTRY.check(
    "manifest.schema", "site.json fits schemas/site.schema.json, at a schema version this validator knows",
    stage="gating", threshold=0, unit="errors",
)
def manifest_schema(pkg: SitePackage) -> Outcome:
    m = pkg.manifest
    errs = schema_errors(m, SITE_SCHEMA)
    if _major(m.get("schema_version", "")) != _major(SCHEMA_VERSION):
        errs.insert(0, f"schema_version {m.get('schema_version')!r} is not major {_major(SCHEMA_VERSION)}")
    return Outcome(not errs, len(errs), _first(errs, "fits"), "site.json")


def listed_files(m: dict) -> list[tuple[str, str]]:
    seen, out = set(), []
    entries = [*m.get("layers", []), *m.get("vectors", []), *m.get("provenance", {}).get("inputs", []),
               *m.get("provenance", {}).get("outputs", [])]
    entries += [lay["classes"] for lay in m.get("layers", []) if "classes" in lay]
    entries += [m["attribution"]] if "attribution" in m else []
    for e in entries:
        key = (e["file"], e["sha256"])
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


@REGISTRY.check(
    "files.hashes", "every file site.json lists (layers, inputs, outputs) exists and has its sha256",
    stage="gating", threshold=0, unit="files",
)
def files_hashes(pkg: SitePackage) -> Outcome:
    files = listed_files(pkg.manifest)
    bad = []
    for rel, want in files:
        p = pkg.path(rel)
        if not p.exists():
            bad.append(f"{rel} missing")
        elif file_sha256(p) != want:
            bad.append(f"{rel} sha256 {file_sha256(p)[:12]}, listed {want[:12]}")
    return Outcome(not bad and bool(files), len(bad), _first(bad, f"{len(files)} files match"))


@REGISTRY.check(
    "frame.matches_request",
    "the frame block (projection, origin, pitch, layout, grid) is what the request gives",
    stage="gating", threshold=0, unit="fields",
)
def frame_matches_request(pkg: SitePackage) -> Outcome:
    req = pkg.request
    got = pkg.manifest["frame"]
    want = frame_block(req, site_grid(req), got.get("vertical_datum"))
    diffs = diff_fields(want, got, T.BUILD_FLOAT_TOLERANCE)
    return Outcome(not diffs, len(diffs), _first(diffs, "matches"), "site.json frame")


@REGISTRY.check(
    "frame.anchor",
    "on a world anchor, the frame is centred on the anchor, its offset is the grid's own middle, and the "
    "grid's vertices sit a whole number of pitches from the anchor, so neighbours on it tile",
    stage="gating", threshold=T.GRID_TOLERANCE_CELLS, unit="pitches",
)
def frame_anchor(pkg: SitePackage) -> Outcome:
    f, req = pkg.manifest["frame"], pkg.request
    a = f.get("anchor")
    if a is None and req.anchor is None:
        return Outcome(True, 0.0, "no anchor: the frame is centred on the site, nothing is offset",
                       "site.json frame")
    if a is None or req.anchor is None:
        side = "the request" if a is None else "site.json's frame"
        return Outcome(False, None, f"only {side} names an anchor", "site.json frame")
    problems = []
    if (a["lat"], a["lon"]) != (f["origin"]["lat"], f["origin"]["lon"]):
        problems.append(f"the anchor {a['lat']}, {a['lon']} is not the frame's origin")
    p, g = f["pitch_m"], f["grid"]
    tr = g["transform"]
    # the first vertex sits half a cell in from the transform's corner
    x0, ytop = tr[2] + tr[0] / 2, tr[5] + tr[4] / 2
    off_lattice = max(pitches_off_lattice(x0, p), pitches_off_lattice(ytop, p))
    if off_lattice > T.GRID_TOLERANCE_CELLS:
        problems.append(f"the first vertex ({x0}, {ytop}) is {off_lattice:.6f} pitches off the anchor's "
                        "lattice")
    mid_e = x0 + (g["width"] - 1) / 2 * tr[0]
    mid_n = ytop + (g["height"] - 1) / 2 * tr[4]
    o = a["offset_m"]
    off_mid = max(abs(o["east"] - mid_e), abs(o["north"] - mid_n)) / p
    if off_mid > T.GRID_TOLERANCE_CELLS:
        problems.append(f"offset ({o['east']}, {o['north']}) m is not the grid's middle ({mid_e}, {mid_n}) m")
    worst = max(off_lattice, off_mid)
    ok = f"offset ({o['east']}, {o['north']}) m, the grid's middle, vertices on the {p} m lattice"
    return Outcome(not problems, worst, _first(problems, ok), "site.json frame")


@REGISTRY.check(
    "layer.grid", "every layer's size, pixel grid and projection are exactly the site grid",
    stage="gating", threshold=T.GRID_TOLERANCE_CELLS, unit="cells",
)
def layer_grid(pkg: SitePackage) -> Outcome:
    g = site_grid(pkg.request)
    site_crs = pyproj.CRS.from_user_input(g.crs)
    worst, problems = 0.0, []
    for lid, (data, tr, wkt, _) in pkg.rasters.items():
        if data.shape != (g.rows, g.cols):
            problems.append(f"{lid}: {data.shape[1]} x {data.shape[0]}, want {g.cols} x {g.rows}")
        if wkt is None or not pyproj.CRS.from_wkt(wkt).equals(site_crs):
            problems.append(f"{lid}: projection is not the site frame")
        # every term of the affine, in cells of the site grid
        pairs = zip(tuple(tr)[:6], tuple(g.transform)[:6], strict=True)
        off = max(abs(a - b) for a, b in pairs) / g.transform.a
        worst = max(worst, off)
        if off > T.GRID_TOLERANCE_CELLS:
            problems.append(f"{lid}: grid off by {off:.6f} cells, transform {tuple(tr)[:6]}")
    return Outcome(not problems, worst, _first(problems, "on the site grid"))


@REGISTRY.check(
    "height.values",
    "heights are finite, with no empty cell, inside a sane range, and match the listed stats",
    stage="gating", threshold=[T.HEIGHT_MIN_M, T.HEIGHT_MAX_M], unit="m",
)
def height_values(pkg: SitePackage) -> Outcome:
    h, _, _, nodata = pkg.rasters["height"]
    empty = ~np.isfinite(h)
    if nodata is not None and np.isfinite(nodata):
        empty |= h == nodata
    n_empty = int(np.count_nonzero(empty))
    good = h[~empty]
    lo = float(good.min()) if good.size else None
    hi = float(good.max()) if good.size else None
    problems = []
    if n_empty:
        r, c = np.argwhere(empty)[0]
        problems.append(f"{n_empty} empty cells, first at row {r}, col {c}")
    if lo is not None and (lo < T.HEIGHT_MIN_M or hi > T.HEIGHT_MAX_M):
        problems.append(f"heights {lo:.2f} .. {hi:.2f} m are outside the sane range")
    stats = pkg.layer("height")["stats"]
    if not n_empty and (stats["min"] != lo or stats["max"] != hi):
        problems.append(f"site.json says {stats['min']} .. {stats['max']}, the layer is {lo} .. {hi}")
    measured = {"min_m": lo, "max_m": hi, "empty_cells": n_empty}
    return Outcome(not problems, measured, _first(problems, f"{lo:.2f} .. {hi:.2f} m, no empty cell"))


@REGISTRY.check(
    "unreal.height_roundtrip", "height.png decoded with build.json's encoding gives the height layer within "
    "half a step",
    stage="gating", threshold=T.ROUNDTRIP_MAX_STEPS, unit="steps",
)
def height_roundtrip(pkg: SitePackage) -> Outcome:
    h = pkg.height().astype(np.float64)
    v = pkg.height_png
    if v.shape != h.shape:
        sizes = f"height.png is {v.shape[1]} x {v.shape[0]}, layer {h.shape[1]} x {h.shape[0]}"
        return Outcome(False, None, sizes)
    enc = encoding_from_dict(pkg.build["height_encoding"])
    err = np.abs(enc.decode(v) - h) * 100 / enc.step_cm
    worst = float(np.nanmax(err))
    r, c = np.unravel_index(int(np.nanargmax(err)), err.shape)
    clamped = int(np.count_nonzero((v == 0) | (v == 65535)))
    ok = worst <= T.ROUNDTRIP_MAX_STEPS + T.ROUNDTRIP_SLACK_STEPS and clamped == 0
    note = f"worst at row {r}, col {c}, {clamped} clamped values, step {enc.step_cm * 10:.4f} mm"
    return Outcome(ok, worst, note, HEIGHT_PNG)


def engine_extra(pkg: SitePackage) -> dict:
    """the optional build.json blocks as the package's own files give them: the paint layers in the surface
    table's order, the tree file and the checkpoints file."""
    from site2sim.process.checkpoint_tuning import CHECKPOINTS_FILE
    from site2sim.process.ground import paint_file
    from site2sim.process.ground_tuning import SURFACES
    from site2sim.process.trees import TREES_CSV, columns_for

    m = pkg.manifest
    paint = []
    # the surface field is judged by unreal.surfaces, so here it is taken as build.json gives it
    given = {p["name"]: p for p in pkg.build.get("paint_layers", [])}
    if "ground" in m:
        for s in SURFACES:
            f = paint_file(s["name"])
            paint.append({"id": s["id"], "name": s["name"], "colour": s["colour"], "file": f,
                          "sha256": file_sha256(pkg.path(f)),
                          **{k: v for k, v in given.get(s["name"], {}).items() if k == "surface"}})
    trees = None
    if "trees" in m:
        # a 0.5.0 build file lists the eight old columns, a 0.6.0 one twelve. assets and bounds are judged by
        # unreal.trees, so here they are taken as build.json gives them
        given_trees = pkg.build.get("trees", {})
        trees = {"file": TREES_CSV, "sha256": file_sha256(pkg.path(TREES_CSV)), "count": m["trees"]["count"],
                 "columns": list(columns_for(pkg.build)),
                 **{k: given_trees[k] for k in ("assets", "bounds") if k in given_trees}}
    cps = None
    if pkg.path(CHECKPOINTS_FILE).exists():
        doc = read_json(pkg.path(CHECKPOINTS_FILE))
        cps = {"file": CHECKPOINTS_FILE, "sha256": file_sha256(pkg.path(CHECKPOINTS_FILE)),
               "heights": len(doc.get("heights", [])), "weights": len(doc.get("weights", []))}
    # the scatter block is judged by unreal.scatter, so here it is taken as build.json gives it
    return ground_build_fields(paint, trees, cps, pkg.build.get("scatter"))


@REGISTRY.check(
    "unreal.build_matches", "build.json fits its schema and every number in it is what the request and the "
    "height layer give",
    stage="gating", threshold=0, unit="fields",
)
def build_matches(pkg: SitePackage) -> Outcome:
    b = pkg.build
    problems = schema_errors(b, BUILD_SCHEMA)
    req = pkg.request
    h = pkg.height()
    enc = encoding_for_relief(float(np.nanmin(h)), float(np.nanmax(h)))
    want = build_json(
        req.site_id, request_hash(req), req.layout, req.pitch_m, enc, HEIGHT_PNG,
        file_sha256(pkg.path(HEIGHT_PNG)), pkg.manifest["frame"].get("vertical_datum"), engine_extra(pkg),
        req.first_vertex_m,
    )
    # an older build file keeps the version it was written with, the schema says which are allowed
    want["schema_version"] = b.get("schema_version", want["schema_version"])
    if "start" in b:
        # 0.3.0: a player start over the centre vertex, placed by build.json's own numbers
        from site2sim.process.checkpoints import start_block

        want["start"] = start_block(pkg.height_png, want)
    if pkg.path(WET_PNG).exists():
        # 0.8.0: the wet image's size and hash from the file itself, its pixels are judged by unreal.wet
        from site2sim.package.unreal import read_png8

        want["wet"] = wet_block(read_png8(pkg.path(WET_PNG)), file_sha256(pkg.path(WET_PNG)))
    if "ground_cover" in b:
        # 0.9.0: the cover block from the files themselves, its pixels are judged by unreal.cover
        from site2sim.process import engine_cover

        files = b["ground_cover"]["files"]
        if all(pkg.path(f["file"]).is_file() for f in files):
            want["ground_cover"] = engine_cover.block_from_images(
                b, [engine_cover.read_rgba8(pkg.path(f["file"])) for f in files],
                [file_sha256(pkg.path(f["file"])) for f in files])
    problems += diff_fields(want, b, T.BUILD_FLOAT_TOLERANCE)
    return Outcome(not problems, len(problems), _first(problems, "matches"), "unreal/build.json")


@REGISTRY.check(
    "layers.attribution",
    "every layer, raster and vector, has a source with a name, a license, a license address and a "
    "credit line",
    stage="gating", threshold=0, unit="fields",
)
def layers_attribution(pkg: SitePackage) -> Outcome:
    missing = []
    for lay in [*pkg.manifest["layers"], *pkg.vectors]:
        src = lay.get("source") or {}
        for k in ("name", "license", "license_url", "credit"):
            if not str(src.get(k) or "").strip():
                missing.append(f"{lay.get('id')}: {k} is blank")
    return Outcome(not missing, len(missing), _first(missing, "every layer credited"))


@REGISTRY.check(
    "raw.belongs_to_request",
    "site.json's request hashes to its request_sha256, and every raw record holds the request's "
    "site hash (geometry only) and came from the module the request names for its slot",

    stage="gating", threshold=0, unit="records",
)
def raw_belongs(pkg: SitePackage) -> Outcome:
    m = pkg.manifest
    rh = request_hash(pkg.request)
    sh = site_hash(pkg.request)
    problems = []
    if m["request_sha256"] != rh:
        problems.append(f"request hashes to {rh[:12]}, site.json says {m['request_sha256'][:12]}")
    for lay in [*m["layers"], *pkg.vectors]:
        rec = read_json(pkg.path(lay["raw"]["record"]))
        if rec.get("site_sha256") != sh:
            problems.append(f"{lay['raw']['record']} was fetched for site {str(rec.get('site_sha256'))[:12]}")
        slot = lay["raw"]["slot"]
        if rec.get("module") != pkg.request.modules.get(slot):
            want = pkg.request.modules.get(slot)
            problems.append(f"{lay['raw']['record']} came from {rec.get('module')}, the request names {want}")
        if rec.get("site_id") != m["site_id"] or rec.get("slot") != lay["raw"]["slot"]:
            problems.append(f"{lay['raw']['record']} is for {rec.get('site_id')}/{rec.get('slot')}")
    return Outcome(not problems, len(problems), _first(problems, "every record belongs"))


@REGISTRY.check(
    "height.matches_raw", "the height layer sampled at the raw window's own cell centres inside the site "
    "agrees with the raw heights, on ground under the smooth slope limit",
    stage="measured", threshold=T.RAW_MATCH_MAX_SMOOTH_M, unit="m",
)
def height_matches_raw(pkg: SitePackage) -> Outcome:
    lay = pkg.layer("height")
    with rasterio.open(pkg.path(lay["raw"]["file"])) as ds:
        raw = ds.read(1).astype(np.float64)
        tr, nodata = ds.transform, ds.nodata
    rows, cols = np.mgrid[0 : raw.shape[0], 0 : raw.shape[1]]
    x = tr.c + (cols + 0.5) * tr.a
    y = tr.f + (rows + 0.5) * tr.e
    # the same operation the layer was made with, so this measures resampling and nothing else
    t = pyproj.Transformer.from_pipeline(lay["datum_operation"]["pipeline"])
    e, n = t.transform(x.ravel(), y.ravel())
    req = pkg.request
    half, (ce, cn) = req.site_half_m, req.centre_m
    valid = np.isfinite(raw.ravel()) & (raw.ravel() != nodata if nodata is not None else True)
    keep = (np.abs(e - ce) <= half) & (np.abs(n - cn) <= half) & valid
    data, ltr, _, _ = pkg.rasters["height"]
    got = bilinear_at(data, ltr, e[keep], n[keep])
    d = np.abs(got - raw.ravel()[keep])
    # smooth: the cell and all 8 neighbours under the limit, so a cell at a cliff's foot is not smooth
    smooth = max_3x3(slope_deg(raw, abs(tr.a))).ravel()[keep] < T.SMOOTH_SLOPE_DEG
    worst_smooth = float(np.nanmax(d[smooth])) if smooth.any() else 0.0
    measured = {
        "max_smooth_m": worst_smooth,
        "max_all_m": float(np.nanmax(d)),
        "p99_all_m": float(np.nanpercentile(d, 99)),
        "rms_all_m": float(np.sqrt(np.nanmean(d**2))),
        "points": int(keep.sum()),
        "smooth_points": int(smooth.sum()),
    }
    note = (f"{measured['points']} raw cells inside the site, {measured['smooth_points']} with their "
            f"neighbourhood under {T.SMOOTH_SLOPE_DEG} deg")
    return Outcome(worst_smooth <= T.RAW_MATCH_MAX_SMOOTH_M, measured, note, lay["raw"]["file"])
