"""the manifest, site.json: what was asked, the frame, every layer and its source, and how it was made.

the block builders are pure. tool_versions reads the installed packages and the lock file.
no clock and no machine name goes in, so a rerun on the same machine gives the same bytes.
"""

from __future__ import annotations

import hashlib
import platform
from importlib import metadata

import numpy as np
import pyproj
import rasterio

from site2sim.fetch import REPO_ROOT
from site2sim.package import ATTRIBUTION, BUILD_JSON, HEIGHT_PNG, REPORT, RULES_COPY, SCHEMA_VERSION
from site2sim.package.unreal import layout_dict
from site2sim.process.land_use_rules import rules_sha256
from site2sim.request import Request, request_hash

GEOID_REASON = (
    "heights stay in the source's vertical datum. a geoid offset is needed only when a layer "
    "brings ellipsoid heights, and none does yet"
)
CROSS_MACHINE = (
    "another machine may differ in the last bits of a resampled float, so the golden test compares "
    "float layers within 1 mm and the height image within 1 step"
)
PACKAGES = ("site2sim", "rasterio", "pyproj", "numpy", "pillow", "jsonschema", "shapely", "pyarrow", "scipy")
LOCK = REPO_ROOT / "pipeline" / "uv.lock"


def lock_sha256(text: str) -> str:
    # git may check the lock out with crlf on one machine and lf on another, so hash it as lf
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def tool_versions() -> dict:
    v = {name: metadata.version(name) for name in PACKAGES}
    v["python"] = platform.python_version()
    v["gdal"] = rasterio.__gdal_version__
    v["proj"] = pyproj.proj_version_str
    v["lock_sha256"] = lock_sha256(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else None
    return v


def frame_block(req: Request, grid, vertical_datum: str | None) -> dict:
    d = {
        "crs": grid.crs,
        "origin": {"lat": req.frame.lat0, "lon": req.frame.lon0},
        "vertical_datum": vertical_datum,
        "geoid_offset_m": None,
        "geoid_offset_reason": GEOID_REASON,
        "pitch_m": req.pitch_m,
        "landscape": layout_dict(req.layout),
        "grid": {
            "width": grid.cols,
            "height": grid.rows,
            "transform": list(grid.transform)[:6],
            "row0": "north",
            "pixel_centres": "on the landscape vertices",
        },
    }
    if req.anchor is not None:
        # the frame is centred on the anchor, and the grid's middle sits this far from it
        east, north = req.centre_m
        d["anchor"] = {"lat": req.frame.lat0, "lon": req.frame.lon0,
                       "offset_m": {"east": east, "north": north}}
    return d


def layer_stats(data: np.ndarray, bands: tuple[str, ...]) -> dict:
    """min, max and mean, and the same per band when the layer has named bands. float64 sums, so the
    mean does not drift with the cell count."""
    def one(a):
        return {"min": float(a.min()), "max": float(a.max()), "mean": float(a.mean(dtype=np.float64))}
    out = one(data)
    if bands:
        out["bands"] = [{"name": n, **one(data[i])} for i, n in enumerate(bands)]
    return out


def raw_block(rec: dict, file: str, record: str) -> dict:
    return {
        "slot": rec["slot"],
        "module": rec["module"],
        "module_version": rec["module_version"],
        "file": file,
        "record": record,
    }


def layer_entry(lay) -> dict:
    rule = lay.rule
    e = {
        "id": rule.layer,
        "file": lay.file,
        "sha256": lay.sha256,
        "data_sha256": lay.data_sha256,
        "module": lay.module,
        "module_version": lay.module_version,
        "dtype": rule.dtype,
        "units": rule.units,
        "resampling": rule.resampling,
        "empty_cells": lay.layer.empty_cells,
        "stats": layer_stats(lay.layer.data, rule.bands),
        "datum_operation": lay.layer.datum_operation,
        "raw": raw_block(lay.record, lay.raw_file, lay.record_file),
        # copied from the raw record as it is, so the credit line is the source's own words
        "source": dict(lay.record["source"]),
    }
    if rule.bands:
        e["bands"] = list(rule.bands)
    if lay.classes_file:
        e["classes"] = {"file": lay.classes_file, "sha256": lay.classes_sha256}
    if lay.derived_from:
        e["derived_from"] = list(lay.derived_from)
        e["method"] = rule.method
    return e


def vector_entry(v) -> dict:
    return {
        "id": v.vf.id,
        "file": v.file,
        "sha256": v.sha256,
        "module": v.module,
        "module_version": v.module_version,
        "format": "geoparquet",
        "geometry_types": v.vf.geometry_types,
        "features": {"raw": v.vf.features_raw, "kept": v.vf.features_kept},
        "bounds": v.vf.bounds,
        "clip": "the site square, the landscape's outer vertices",
        "datum_operation": v.datum_operation,
        "raw": raw_block(v.record, v.raw_file, v.record_file),
        "source": dict(v.record["source"]),
    }


def reference_entry(rec: dict, file: str, sha256: str, record: str) -> dict:
    """a source only checks read (rung v1): listed so the report can say what it compared against, and
    kept apart from layers so nothing mistakes it for something the build used."""
    return {
        "id": rec["slot"],
        "use": "validation only, the build never reads it",
        "file": file,
        "sha256": sha256,
        "module": rec["module"],
        "module_version": rec["module_version"],
        "record": record,
        "vertical_datum": rec.get("vertical_datum"),
        "crs": rec.get("native", {}).get("crs"),
        "source": dict(rec["source"]),
    }


def tuning_snapshot(module, skip=()) -> dict:
    """every upper-case number or table of a tuning module, as plain json, so the manifest says what ran."""
    def plain(v):
        if isinstance(v, dict):
            return {str(k): plain(x) for k, x in v.items()}
        if isinstance(v, set | frozenset):
            return sorted(plain(x) for x in v)
        if isinstance(v, list | tuple):
            return [plain(x) for x in v]
        return v
    return {k: plain(v) for k, v in vars(module).items() if k.isupper() and k not in skip}


def ground_block(g) -> dict:
    from site2sim.process import ground as step
    from site2sim.process import ground_rules as rules
    from site2sim.process import ground_tuning

    return {
        "module": rules.NAME,
        "module_version": rules.VERSION,
        "method": rules.METHOD,
        "inputs": {"layers": list(step.NEEDS), "vectors": g.vectors_used},
        "parameters": tuning_snapshot(ground_tuning),
        "surfaces": g.surfaces,
        "class_layer": g.class_layer,
    }


MATERIAL_FIELDS = ("scan_id", "title", "source", "listing", "license", "date", "published")


def ground_materials_block(paint_layers: list[dict]) -> list[dict]:
    """source, date and license of the surface each paint layer shows, read off build.json's own blocks.
    a layer with no pick says so."""
    out = []
    for p in paint_layers:
        s = p.get("surface")
        out.append({"layer": p["name"], **({k: s[k] for k in MATERIAL_FIELDS} if s else {"surface": None})})
    return out


SCATTER_FIELDS = ("class", "scan_id", "title", "source", "listing", "license", "date", "published")


def scatter_assets_block(scatter: dict) -> list[dict]:
    """source, date and license of every scatter class, read off build.json's own scatter block."""
    return [{k: c[k] for k in SCATTER_FIELDS} for c in scatter["classes"]]


COVER_FIELDS = ("class", "group", "kind", "enabled", "scan_id", "title", "source", "listing", "license",
                "date", "published")


def ground_cover_block(cover: dict, paint_layers: list[dict]) -> dict:
    """the module, version and method of the cover maps, what they were made from and the source, date and
    license of each plant class, read off build.json's own ground_cover block."""
    from site2sim.process import ground_cover as step
    from site2sim.process.ground_cover_tuning import GROUPS

    layers = [p["name"] for p in paint_layers if any(p["name"] in g["layers"] for g in GROUPS.values())]
    named = {n for g in cover["groups"] for n in g.get("fields", {})}
    fields = [n for n in ("cliff_foot", "channel") if n in named]
    return {"module": cover["module"], "module_version": cover["module_version"], "method": cover["method"],
            "source": step.SOURCE, "inputs": ["light", "wet", "steep", "open_ground", *fields, *layers],
            "classes": [{k: c[k] for k in COVER_FIELDS} for c in cover["classes"]]}


def tree_assets_block(trees: dict) -> list[dict]:
    """source, date and license of every tree pack in use, read off build.json's own trees block."""
    from site2sim.process import tree_assets

    return tree_assets.packs_block(trees["assets"])


def trees_block(t, seed: int) -> dict:
    from site2sim.process import (
        crown_tuning,
        nature_cliffs,
        nature_tuning,
        species,
        tree_crowns,
        tree_fill,
        tree_tops,
        tree_tuning,
    )
    from site2sim.process import trees as step

    tab = t.table
    det = int((tab.origin == 0).sum())
    filled = int((tab.origin == 1).sum())

    def dist(a):
        if not len(a):
            return None
        p = np.percentile(a, [10, 50, 90])
        return {"min": float(a.min()), "p10": float(p[0]), "p50": float(p[1]), "p90": float(p[2]),
                "max": float(a.max()), "mean": float(a.mean())}
    if tab.crowns is not None:
        # the crown module: no fill, and its own counts and numbers in a block of their own
        made = {"module": tree_crowns.NAME, "module_version": tree_crowns.VERSION,
                "crowns": {**tab.crowns, "parameters": tuning_snapshot(crown_tuning)}}
        method = tree_crowns.METHOD
    else:
        made = {"module": tree_tops.NAME, "module_version": tree_tops.VERSION,
                "fill_module": {"name": tree_fill.NAME, "version": tree_fill.VERSION}}
        method = step.METHOD
    return {
        **made,
        "species_module": {"name": species.NAME, "version": species.VERSION},
        "method": method,
        "seed": seed,
        "file": step.TREES_FILE,
        "sha256": t.sha256,
        "csv": {"file": step.TREES_CSV, "sha256": t.csv_sha256},
        "count": len(tab),
        "counts": {"detected": det, "filled": filled,
                   **({"understory": len(tab) - det - filled} if tab.understory is not None else {})},
        "groups": [{"group": g, **v} for g, v in sorted(tab.quotas.items())],
        "height_m": {"detected": dist(tab.height[tab.origin == 0]),
                     "filled": dist(tab.height[tab.origin == 1])},
        "species": list(tree_tuning.SPECIES),
        "parameters": tuning_snapshot(tree_tuning, () if tab.landform else ("STREAM_LANDFORM",)),
        # the cliff rules n1 and n5: what they changed, per tree in the rule column, counted here
        "nature": {"module": nature_cliffs.NAME, "module_version": nature_cliffs.VERSION,
                   "source": nature_cliffs.SOURCE, **tab.cliffs,
                   "parameters": tuning_snapshot(nature_tuning, () if tab.landform else tuple(
                       k for k in vars(nature_tuning) if k.startswith("N2_") or k == "NATURE_SPECIES_ON")),
                   # rule n2 is in the block only when it ran, so a package with it off is as it was
                   **({"species": {**tab.landform, "source": "docs/03 Species by Landform"}}
                      if tab.landform else {})},
        # lane us: in the block only when it ran, so a package with it off is as it was
        **({"understory": understory_block(tab)} if tab.understory is not None else {}),
        # lane tp: in the block only when it ran, so a package with it off is as it was
        **({"trunk_offset": trunk_offset_block(tab)} if tab.trunk_offset is not None else {}),
    }


def trunk_offset_block(tab) -> dict:
    """the trunk offset's counts and numbers, for site.json's trees block."""
    from site2sim.process import trunk_offset, trunk_offset_tuning

    return {
        "on": True, "module": trunk_offset.NAME, "module_version": trunk_offset.VERSION,
        "source": trunk_offset.SOURCE, **tab.trunk_offset,
        # the switch and the direction a run used are on and direction above, not the tuning's defaults
        "parameters": tuning_snapshot(trunk_offset_tuning, ("TRUNK_OFFSET_ON", "DIRECTION")),
    }


def understory_block(tab) -> dict:
    """the understory's counts, its numbers and the stand table's source, for site.json's trees block."""
    from site2sim.process import tree_understory, understory_tuning

    u = tab.origin == 2
    stand = tree_understory.stand_table()
    h = tab.height[u]
    names, n = np.unique(tab.variant[u].astype(str), return_counts=True)
    return {
        "on": True, "module": tree_understory.NAME, "module_version": tree_understory.VERSION,
        "method": tree_understory.METHOD, **tab.understory,
        "height_p5_p50_p95_m": ([round(float(v), 3) for v in np.percentile(h, [5, 50, 95])] if len(h)
                                else None),
        "variants": {str(v): int(c) for v, c in zip(names, n, strict=True)},
        "stand_table": {"file": f"rules/{understory_tuning.STAND_FILE}", **stand["source"]},
        # the switch and the scale a run used are on and density_scale above, not the tuning's defaults
        "parameters": tuning_snapshot(understory_tuning, ("UNDERSTORY_ON", "UNDERSTORY_DENSITY_SCALE")),
    }


def ground_files(ground, trees) -> list[dict]:
    outs = []
    if ground:
        for s in ground.surfaces:
            outs += [{"file": s["file"], "sha256": s["sha256"]}, dict(s["png"])]
        outs.append({"file": ground.class_layer["file"], "sha256": ground.class_layer["sha256"]})
    if trees:
        from site2sim.process import trees as step
        outs += [{"file": step.TREES_FILE, "sha256": trees.sha256},
                 {"file": step.TREES_CSV, "sha256": trees.csv_sha256}]
    return outs


def output_files(layers, vectors, engine, attribution_sha: str, ground=None, trees=None,
                 rules_sha: str | None = None) -> list[dict]:
    outs = []
    for lay in layers:
        outs.append({"file": lay.file, "sha256": lay.sha256})
        if lay.classes_file:
            outs.append({"file": lay.classes_file, "sha256": lay.classes_sha256})
    outs += [{"file": v.file, "sha256": v.sha256} for v in vectors]
    outs += ground_files(ground, trees)
    outs += [{"file": f["file"], "sha256": f["sha256"]}
             for f in engine.build.get("ground_cover", {}).get("files", [])]
    outs += [
        {"file": HEIGHT_PNG, "sha256": engine.png_sha256},
        {"file": BUILD_JSON, "sha256": engine.build_sha256},
        {"file": ATTRIBUTION, "sha256": attribution_sha},
    ]
    if getattr(engine, "checkpoints_sha256", None):
        from site2sim.process.checkpoint_tuning import CHECKPOINTS_FILE

        outs.insert(-2, {"file": CHECKPOINTS_FILE, "sha256": engine.checkpoints_sha256})
    if rules_sha:
        outs.append({"file": RULES_COPY, "sha256": rules_sha})
    return outs


def provenance_block(layers, vectors, engine, tools: dict, attribution_sha: str, ground=None,
                     trees=None, rules_sha: str | None = None) -> dict:
    inputs: dict[str, dict] = {}
    for item in [*[lay for lay in layers if not lay.derived_from], *vectors]:
        href = item.record["source"]["address"]
        inputs.setdefault(item.raw_file, {"file": item.raw_file, "sha256": item.raw_sha256, "href": href})
        for f, sha in getattr(item, "raw_extra", []):
            inputs.setdefault(f, {"file": f, "sha256": sha, "href": href})
        rec = {"file": item.record_file, "sha256": item.record_sha256, "href": []}
        inputs.setdefault(item.record_file, rec)
    return {
        "inputs": list(inputs.values()),
        "parameters": {
            "resampling": {lay.rule.layer: lay.rule.resampling for lay in layers},
            "height_encoding": {"z0_m": engine.encoding.z0_m, "scale_z": engine.encoding.scale_z},
        },
        "tools": tools,
        "outputs": output_files(layers, vectors, engine, attribution_sha, ground, trees, rules_sha),
    }


def manifest(req: Request, layers, vectors, engine, tools: dict, attribution_sha: str, ground=None,
             trees=None, references=None, rules_file=None) -> dict:
    from site2sim.process.ground_tuning import SURFACES

    height = layers[0]
    rules_sha = rules_sha256(rules_file) if rules_file is not None else None
    outs = [o["file"] for o in output_files(layers, vectors, engine, attribution_sha, ground, trees,
                                             rules_sha)]
    extra = {}
    if ground:
        extra["ground"] = ground_block(ground)
        extra["ground_materials"] = ground_materials_block(engine.build.get("paint_layers", []))
    if engine.build.get("scatter"):
        extra["scatter_assets"] = scatter_assets_block(engine.build["scatter"])
    if engine.build.get("ground_cover"):
        extra["ground_cover"] = ground_cover_block(engine.build["ground_cover"], engine.build["paint_layers"])
    if trees:
        extra["trees"] = trees_block(trees, req.seed)
    if engine.build.get("trees", {}).get("assets"):
        extra["tree_assets"] = tree_assets_block(engine.build["trees"])
    if references:
        extra["references"] = list(references)
    if rules_file is not None:
        extra["land_use_rules"] = {"path": RULES_COPY, "sha256": rules_sha}
    m = {
        "schema_version": SCHEMA_VERSION,
        "site_id": req.site_id,
        "request_sha256": request_hash(req),
        "request": req.to_dict(),
        "frame": frame_block(req, height.layer.grid, height.record.get("vertical_datum")),
        "layers": [layer_entry(lay) for lay in layers],
        "vectors": [vector_entry(v) for v in vectors],
        "attribution": {"file": ATTRIBUTION, "sha256": attribution_sha},
        "classes": [{k: s[k] for k in ("id", "name", "colour")} for s in SURFACES] if ground else [],
        **extra,
        "provenance": provenance_block(layers, vectors, engine, tools, attribution_sha, ground, trees,
                                        rules_sha),
        "determinism": {
            "scope": "a rerun with the same request and raw data on the same machine",
            "bit_identical": [*outs, "site.json"],
            "not_identical": [],
            "across_machines": CROSS_MACHINE,
        },
        "checks": REPORT,
    }
    return m
