"""process: turn a site's raw/ windows into the site package beside them.

a raster layer is one module file with `NAME`, `VERSION` and a `RULE`, plus one line in LAYERS.
a derived layer is the same with a DerivedRule and a `derive` function. a vector source is one
module with a VectorRule and one line in VECTORS. the generic steps in site_grid.py and
vector_grid.py do the rest. the glue here checks the raw data belongs to the request, runs each
layer and swaps the outputs in only when everything worked.
"""

from __future__ import annotations

import importlib
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely

from site2sim.fetch import RECORD_NAME, file_entry, file_sha256, sites_dir
from site2sim.frames.height_encoding import HeightEncoding, encoding_for_relief
from site2sim.package import (
    ATTRIBUTION,
    BUILD_JSON,
    HEIGHT_PNG,
    LAYERS_DIR,
    MANIFEST,
    RAW_DIR,
    RULES_COPY,
    VECTORS_DIR,
    read_json,
    staged,
    write_json,
)
from site2sim.package.attribution import attribution_md
from site2sim.package.manifest import manifest, reference_entry, tool_versions
from site2sim.package.unreal import build_json, ground_build_fields, write_png16
from site2sim.process import (
    checkpoint_tuning,
    ground_tuning,
    scatter_tuning,
    score_tuning,
    species_landform,
    surface_tuning,
)
from site2sim.process import ground as ground_step
from site2sim.process import trees as tree_step
from site2sim.process.checkpoints import pick_checkpoints, start_block
from site2sim.process.engine_cover import write_cover
from site2sim.process.engine_wet import write_wet
from site2sim.process.land_use_rules import RulesError, load_rules, use_rules
from site2sim.process.site_grid import (
    DerivedRule,
    GridLayer,
    ProcessError,
    RasterRule,
    datum_operation,
    site_grid,
    warp_to_site_grid,
    write_cog,
)
from site2sim.process.vector_grid import READERS, VectorFile, VectorRule, site_vector, write_geoparquet
from site2sim.request import Request, request_hash, site_hash

# layer id -> python module, in build order. height comes first, the engine files hang off it.
# a raster layer is built when the request names its slot, a derived one when its inputs were built
LAYERS = {
    "height": "site2sim.process.height",
    "canopy": "site2sim.process.canopy",
    "imagery": "site2sim.process.imagery",
    "biome": "site2sim.process.biome",
    "forest_type": "site2sim.process.forest_type",
    "slope": "site2sim.process.slope",
    "moisture": "site2sim.process.moisture",
    "light": "site2sim.process.score_light",
    "wet": "site2sim.process.score_wet",
    "steep": "site2sim.process.score_steep",
    "open_ground": "site2sim.process.score_open",
    "cliff_foot": "site2sim.process.score_cliff_foot",
    "channel": "site2sim.process.score_channel",
}
# derived layers built only when their switch is on, so a package with it off is as it was. moisture is
# also built when rule n2 is on, which needs it. the four scores follow score_tuning.enabled alone
SWITCHED = {
    "moisture": lambda: score_tuning.enabled() or species_landform.enabled(),
    "light": score_tuning.enabled, "wet": score_tuning.enabled,
    "steep": score_tuning.enabled, "open_ground": score_tuning.enabled,
    "cliff_foot": score_tuning.enabled, "channel": score_tuning.enabled,
}
# the four score layers the cover maps are made from
SCORE_LAYERS = ("light", "wet", "steep", "open_ground")
# the two fields a cover group may name beside the scores (lane gp step 4)
FIELD_LAYERS = ("cliff_foot", "channel")
# layers a package cannot be without
REQUIRED = ("height",)
# slots only checks read (rung v1). process builds nothing from them, it only lists them in site.json
REFERENCES = ("ref_elevation",)
# vector source id -> python module, built when the request names its slot
VECTORS = {
    "hydrography": "site2sim.process.hydrography",
    "overture": "site2sim.process.overture",
}

__all__ = ["LAYERS", "VECTORS", "ProcessError", "LayerOut", "VectorOut", "ProcessResult", "run_process"]


@dataclass
class LayerOut:
    module: str
    module_version: int
    rule: RasterRule | DerivedRule
    layer: GridLayer
    file: str  # posix path inside the package
    sha256: str
    data_sha256: str
    record: dict  # the raw record it was made from (a derived layer: its first input's)
    raw_file: str
    raw_sha256: str
    record_file: str
    record_sha256: str
    classes_file: str | None = None  # the code table beside a class layer
    classes_sha256: str | None = None
    raw_extra: list[tuple[str, str]] = field(default_factory=list)  # more raw files it read: (file, sha256)
    derived_from: tuple[str, ...] = ()


@dataclass
class VectorOut:
    module: str
    module_version: int
    rule: VectorRule
    vf: VectorFile
    file: str
    sha256: str
    record: dict
    raw_file: str
    raw_sha256: str
    record_file: str
    record_sha256: str
    datum_operation: dict


def load_record(site: Path, slot: str, req: Request) -> dict:
    """the raw record of a slot, after checking it belongs to this request."""
    rec_path = site / RAW_DIR / slot / RECORD_NAME
    if not rec_path.exists():
        raise ProcessError(f"no {RAW_DIR}/{slot}/{RECORD_NAME}, run fetch for slot {slot} first")
    rec = read_json(rec_path)
    if rec.get("site_sha256") != site_hash(req):
        raise ProcessError(
            f"{RAW_DIR}/{slot} was fetched for another site geometry "
            f"({str(rec.get('site_sha256'))[:12]}, this one is {site_hash(req)[:12]}), fetch again"
        )
    if rec.get("module") != req.modules.get(slot):
        raise ProcessError(
            f"{RAW_DIR}/{slot} came from module {rec.get('module')}, "
            f"the request names {req.modules.get(slot)}, fetch again"
        )
    return rec


def checked_file(site: Path, slot: str, rec: dict, name: str) -> Path:
    """raw/<slot>/<name>, refused when the record does not list it or its bytes changed."""
    entries = [f for f in rec.get("files", []) if f.get("name") == name]
    if not entries:
        raise ProcessError(f"the {slot} record lists no {name}")
    raw = site / RAW_DIR / slot / name
    if not raw.exists() or file_sha256(raw) != entries[0]["sha256"]:
        raise ProcessError(f"{RAW_DIR}/{slot}/{name} is missing or does not match its record")
    return raw


def load_raw(site: Path, rule: RasterRule, req: Request) -> tuple[dict, Path]:
    """the raw record and file for a rule, after checking they belong to this request and are intact."""
    rec = load_record(site, rule.slot, req)
    return rec, checked_file(site, rule.slot, rec, rule.raw_file)


def make_layer(site: Path, stage: Path, req: Request, layer_id: str) -> LayerOut:
    mod = importlib.import_module(LAYERS[layer_id])
    rule: RasterRule = mod.RULE
    if rule.slot not in req.modules:
        raise ProcessError(f"layer {layer_id} needs slot {rule.slot}, and the request names no module for it")
    rec, raw = load_raw(site, rule, req)
    layer = warp_to_site_grid(raw, req, rule)
    rel = f"{LAYERS_DIR}/{rule.layer}.tif"
    out = stage / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    write_cog(out, layer, rule.bands, rule.overview_resampling)
    entry = file_entry(out, layer.data)
    rec_path = raw.parent / RECORD_NAME
    lay = LayerOut(
        module=mod.NAME, module_version=mod.VERSION, rule=rule, layer=layer, file=rel,
        sha256=entry.sha256, data_sha256=entry.data_sha256, record=rec,
        raw_file=f"{RAW_DIR}/{rule.slot}/{rule.raw_file}", raw_sha256=file_sha256(raw),
        record_file=f"{RAW_DIR}/{rule.slot}/{RECORD_NAME}", record_sha256=file_sha256(rec_path),
    )
    if rule.classes_file:
        src = checked_file(site, rule.slot, rec, rule.classes_file)
        table_rel = f"{LAYERS_DIR}/{rule.layer}.classes.json"
        # the source's own table, rewritten in the package's json form so its bytes are fixed
        write_json(stage / table_rel, read_json(src))
        lay.classes_file, lay.classes_sha256 = table_rel, file_sha256(stage / table_rel)
        lay.raw_extra.append((f"{RAW_DIR}/{rule.slot}/{rule.classes_file}", file_sha256(src)))
    return lay


def make_derived(stage: Path, req: Request, layer_id: str, built: dict[str, LayerOut],
                 vectors: list[VectorOut] | None = None, water: np.ndarray | None = None) -> LayerOut:
    mod = importlib.import_module(LAYERS[layer_id])
    rule: DerivedRule = mod.RULE
    first = built[rule.inputs[0]]
    extra = {}
    if water is not None:
        extra["water"] = water
    if hasattr(mod, "stream_zone"):  # the wet score also reads the hydrography vectors
        grid = site_grid(req)
        geoms, lakes = [], []
        for v in vectors or []:
            if v.vf.id in mod.VECTOR_IDS:
                found = list(shapely.from_wkb(v.vf.table.column("geometry").to_numpy()))
                geoms += found
                if v.vf.id in getattr(mod, "LAKE_IDS", ()):
                    lakes += found
        extra["zone"] = mod.stream_zone(geoms, (grid.rows, grid.cols), grid.transform)
        if hasattr(mod, "lake_mask"):
            extra["lake"] = mod.lake_mask(lakes, (grid.rows, grid.cols), grid.transform)
    data = mod.derive({i: built[i].layer.data for i in rule.inputs}, req.pitch_m, **extra)
    n_empty = int(np.count_nonzero(~np.isfinite(data)))
    if n_empty:
        raise ProcessError(f"layer {layer_id}: {n_empty} cells came out empty, so nothing is written")
    layer = GridLayer(data, site_grid(req), 0, first.layer.datum_operation)
    rel = f"{LAYERS_DIR}/{rule.layer}.tif"
    out = stage / rel
    write_cog(out, layer, rule.bands, rule.overview_resampling)
    entry = file_entry(out, layer.data)
    return LayerOut(
        module=mod.NAME, module_version=mod.VERSION, rule=rule, layer=layer, file=rel,
        sha256=entry.sha256, data_sha256=entry.data_sha256, record=first.record,
        raw_file=first.raw_file, raw_sha256=first.raw_sha256,
        record_file=first.record_file, record_sha256=first.record_sha256, derived_from=rule.inputs,
    )


def make_vectors(site: Path, stage: Path, req: Request, source_id: str) -> list[VectorOut]:
    mod = importlib.import_module(VECTORS[source_id])
    rule: VectorRule = mod.RULE
    rec = load_record(site, rule.slot, req)
    grid = site_grid(req)
    op = datum_operation(rule.crs, grid.crs)
    rec_path = site / RAW_DIR / rule.slot / RECORD_NAME
    outs = []
    for name in rule.files:
        raw = checked_file(site, rule.slot, rec, name)
        attrs, geoms = READERS[rule.reader](raw)
        vf = site_vector(Path(name).stem, attrs, geoms, op["pipeline"], req.site_half_m, rule.order_by,
                         req.centre_m)
        rel = f"{VECTORS_DIR}/{vf.id}.parquet"
        (stage / rel).parent.mkdir(parents=True, exist_ok=True)
        write_geoparquet(stage / rel, vf, grid.crs)
        outs.append(VectorOut(
            module=mod.NAME, module_version=mod.VERSION, rule=rule, vf=vf, file=rel,
            sha256=file_sha256(stage / rel), record=rec,
            raw_file=f"{RAW_DIR}/{rule.slot}/{name}", raw_sha256=file_sha256(raw),
            record_file=f"{RAW_DIR}/{rule.slot}/{RECORD_NAME}", record_sha256=file_sha256(rec_path),
            datum_operation=op,
        ))
    return outs


def build_layers(site: Path, stage: Path, req: Request,
                 vectors: list[VectorOut] | None = None) -> list[LayerOut]:
    built: dict[str, LayerOut] = {}
    for lid, modname in LAYERS.items():
        mod = importlib.import_module(modname)
        rule = mod.RULE
        if getattr(mod, "AFTER_GROUND", False):
            continue  # built once the ground step has run, see after_ground
        if isinstance(rule, DerivedRule):
            if all(i in built for i in rule.inputs) and SWITCHED.get(lid, lambda: True)():
                built[lid] = make_derived(stage, req, lid, built, vectors)
        elif rule.slot in req.modules or lid in REQUIRED:
            built[lid] = make_layer(site, stage, req, lid)
    return list(built.values())


def after_ground(stage: Path, req: Request, built: dict[str, LayerOut], ground) -> list[LayerOut]:
    """the derived layers that read the ground step's water, built once it has run."""
    water_id = next(s["id"] for s in ground_tuning.SURFACES if s["name"] == "water_bed")
    water = ground.classes == water_id
    out = []
    for lid, modname in LAYERS.items():
        rule = importlib.import_module(modname).RULE
        if (getattr(importlib.import_module(modname), "AFTER_GROUND", False)
                and all(i in built for i in rule.inputs) and SWITCHED.get(lid, lambda: True)()):
            out.append(make_derived(stage, req, lid, built, water=water))
    return out


def reference_entries(site: Path, req: Request) -> list[dict]:
    """the reference slots the request names, checked like any raw slot, built into nothing."""
    out = []
    for slot in REFERENCES:
        if slot not in req.modules:
            continue
        rec = load_record(site, slot, req)
        name = rec["files"][0]["name"]
        raw = checked_file(site, slot, rec, name)
        out.append(reference_entry(rec, f"{RAW_DIR}/{slot}/{name}", file_sha256(raw),
                                   f"{RAW_DIR}/{slot}/{RECORD_NAME}"))
    return out


def site_folder(req: Request, root: Path | None = None) -> Path:
    return (sites_dir() if root is None else Path(root)) / req.site_id


@dataclass
class EngineOut:
    encoding: HeightEncoding
    build: dict
    png_sha256: str
    build_sha256: str
    checkpoints_sha256: str | None = None


def engine_extra(ground, trees, site_id: str | None = None) -> dict:
    colour = {s["id"]: s["colour"] for s in ground_tuning.SURFACES}
    paint = [{"id": s["id"], "name": s["name"], "colour": colour[s["id"]], **s["png"],
              "surface": surface_tuning.surface_for(s["name"])}
             for s in ground.surfaces] if ground else []
    tr = None
    if trees:
        tr = {"file": tree_step.TREES_CSV, "sha256": trees.csv_sha256, "count": len(trees.table),
              "columns": list(tree_step.CSV_COLUMNS), **tree_step.trees_assets_fields(site_id)}
    scatter = scatter_tuning.scatter_for(site_id) if ground and trees and site_id else None
    return ground_build_fields(paint, tr, scatter=scatter)


def checkpoints_block(doc: dict, sha256: str) -> dict:
    return {"file": checkpoint_tuning.CHECKPOINTS_FILE, "sha256": sha256, "heights": len(doc["heights"]),
            "weights": len(doc["weights"])}


def make_engine_files(stage: Path, req: Request, height: LayerOut, extra: dict | None = None,
                      weights=None, wet=None, scores=None) -> EngineOut:
    """height.png, checkpoints.json, wet.png, the cover maps and build.json. weights are the paint layers
    in table order, or None. wet is the wet layer's array, or None for no wet.png and no wet block. scores
    are the light, wet, steep and open_ground arrays by layer id: with weights and the first three, they
    give unreal/cover_<n>.png and the ground_cover block, and without them there is neither."""
    d = height.layer.data
    enc = encoding_for_relief(float(d.min()), float(d.max()))
    png = stage / HEIGHT_PNG
    png.parent.mkdir(parents=True, exist_ok=True)
    values = enc.encode(d)
    write_png16(png, values)
    build = build_json(
        req.site_id, request_hash(req), req.layout, req.pitch_m, enc,
        HEIGHT_PNG, file_sha256(png), height.record.get("vertical_datum"), extra, req.first_vertex_m,
    )
    # the checkpoints are placed by build.json's own numbers, the ones the engine builds from
    doc = pick_checkpoints(values, weights, list(ground_tuning.NAMES), build, req.seed)
    cp = stage / checkpoint_tuning.CHECKPOINTS_FILE
    write_json(cp, doc)
    build["checkpoints"] = checkpoints_block(doc, file_sha256(cp))
    build["start"] = start_block(values, build)
    wet_entry = write_wet(stage, wet)
    if wet_entry:
        build["wet"] = wet_entry
    if scores:
        cover_entry = write_cover(stage, build, weights, list(ground_tuning.NAMES), scores.get("light"),
                                  scores.get("wet"), scores.get("steep"), scores.get("open_ground"),
                                  {n: scores[n] for n in FIELD_LAYERS if n in scores})
        if cover_entry:
            build["ground_cover"] = cover_entry
    write_json(stage / BUILD_JSON, build)
    return EngineOut(enc, build, file_sha256(png), file_sha256(stage / BUILD_JSON), file_sha256(cp))


@dataclass
class ProcessResult:
    site: Path
    layers: list[LayerOut]
    vectors: list[VectorOut]
    engine: EngineOut
    ground: ground_step.GroundOut | None = None
    trees: tree_step.TreesOut | None = None


def run_process(req: Request, root: Path | None = None) -> ProcessResult:
    """build the package for req from its raw/ folder. all or nothing. a request's own land-use rules
    file is applied for the build and the default put back after."""
    path = req.rules_path
    try:
        rules = load_rules(path) if path else None
    except RulesError as e:
        raise ProcessError(str(e)) from e
    with use_rules(rules):
        return _run_process(req, root, path)


def _run_process(req: Request, root: Path | None, rules_file: Path | None) -> ProcessResult:
    site = site_folder(req, root)
    if not (site / RAW_DIR).is_dir():
        raise ProcessError(f"{site} has no {RAW_DIR}/ folder, run fetch first")
    with staged(site) as stage:
        vectors = [
            v for sid, modname in VECTORS.items()
            if importlib.import_module(modname).RULE.slot in req.modules
            for v in make_vectors(site, stage, req, sid)
        ]
        layers = build_layers(site, stage, req, vectors)
        built = {lay.rule.layer: lay for lay in layers}
        grid = site_grid(req)
        ground = None
        if all(n in built for n in ground_step.NEEDS):
            t0 = time.perf_counter()
            arrays = {n: built[n].layer.data for n in ground_step.NEEDS}
            ground = ground_step.make_ground(arrays, {v.vf.id: v.vf for v in vectors}, grid,
                                             list(built["imagery"].rule.bands))
            ground = ground_step.write_ground(stage, ground, grid)
            ground.seconds = time.perf_counter() - t0
            layers += after_ground(stage, req, built, ground)
        trees = None
        if ground is not None:
            t0 = time.perf_counter()
            classes = {n: built[n].layer.data if n in built else None
                       for n in ("forest_type", "biome")}
            moist = built["moisture"].layer.data if "moisture" in built else None
            streams = None
            if moist is not None and species_landform.enabled():
                lines = next((v.vf for v in vectors if v.vf.id == "flowlines"), None)
                wkb = [] if lines is None else lines.table.column("geometry").to_numpy()
                geoms = list(shapely.from_wkb(wkb))
                streams = species_landform.stream_mask(geoms, moist.shape, grid.transform)
            table = tree_step.tree_table(
                built["canopy"].layer.data, built["height"].layer.data, classes["forest_type"],
                classes["biome"], ground.blocked, grid, req.seed, moisture_layer=moist, streams=streams,
                species_rule=species_landform.enabled(),
            )
            trees = tree_step.write_trees(stage, table, grid)
            trees.seconds = time.perf_counter() - t0
        engine = make_engine_files(stage, req, layers[0], engine_extra(ground, trees, req.site_id),
                                   ground.weights if ground is not None else None,
                                   next((lay.layer.data for lay in layers if lay.rule.layer == "wet"), None),
                                   {lay.rule.layer: lay.layer.data for lay in layers
                                    if lay.rule.layer in SCORE_LAYERS + FIELD_LAYERS})
        credits = [(lay.rule.layer, lay.record["source"]) for lay in layers]
        credits += [(v.vf.id, v.record["source"]) for v in vectors]
        if rules_file is not None:
            shutil.copyfile(rules_file, stage / RULES_COPY)
        (stage / ATTRIBUTION).write_bytes(attribution_md(credits).encode("utf-8"))
        attribution_sha = file_sha256(stage / ATTRIBUTION)
        write_json(stage / MANIFEST, manifest(req, layers, vectors, engine, tool_versions(), attribution_sha,
                                              ground, trees, reference_entries(site, req),
                                              rules_file))
    return ProcessResult(site, layers, vectors, engine, ground, trees)
