"""process: turn a site's raw/ windows into the site package beside them.

a raster layer is one module file with `NAME`, `VERSION` and a `RULE`, plus one line in LAYERS.
the generic step in site_grid.py does the rest. the glue here checks the raw data belongs to the
request, runs each layer and swaps the outputs in only when everything worked.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path

from site2sim.fetch import RECORD_NAME, file_entry, file_sha256, sites_dir
from site2sim.frames.height_encoding import HeightEncoding, encoding_for_relief
from site2sim.package import (
    BUILD_JSON,
    HEIGHT_PNG,
    LAYERS_DIR,
    MANIFEST,
    RAW_DIR,
    read_json,
    staged,
    write_json,
)
from site2sim.package.manifest import manifest, tool_versions
from site2sim.package.unreal import build_json, write_png16
from site2sim.process.site_grid import GridLayer, ProcessError, RasterRule, warp_to_site_grid, write_cog
from site2sim.request import Request, request_hash, site_hash

# layer id -> python module. height comes first, the engine files hang off it
LAYERS = {
    "height": "site2sim.process.height",
}

__all__ = ["LAYERS", "ProcessError", "LayerOut", "ProcessResult", "run_process"]


@dataclass
class LayerOut:
    module: str
    module_version: int
    rule: RasterRule
    layer: GridLayer
    file: str  # posix path inside the package
    sha256: str
    data_sha256: str
    record: dict  # the raw record it was made from
    raw_file: str
    raw_sha256: str
    record_file: str
    record_sha256: str


def load_raw(site: Path, rule: RasterRule, req: Request) -> tuple[dict, Path]:
    """the raw record and file for a rule, after checking they belong to this request and are intact."""
    rec_path = site / RAW_DIR / rule.slot / RECORD_NAME
    if not rec_path.exists():
        raise ProcessError(f"no {RAW_DIR}/{rule.slot}/{RECORD_NAME}, run fetch for slot {rule.slot} first")
    rec = read_json(rec_path)
    if rec.get("site_sha256") != site_hash(req):
        raise ProcessError(
            f"{RAW_DIR}/{rule.slot} was fetched for another site geometry "
            f"({str(rec.get('site_sha256'))[:12]}, this one is {site_hash(req)[:12]}), fetch again"
        )
    if rec.get("module") != req.modules.get(rule.slot):
        raise ProcessError(
            f"{RAW_DIR}/{rule.slot} came from module {rec.get('module')}, "
            f"the request names {req.modules.get(rule.slot)}, fetch again"
        )
    entries = [f for f in rec.get("files", []) if f.get("name") == rule.raw_file]
    if not entries:
        raise ProcessError(f"the {rule.slot} record lists no {rule.raw_file}")
    raw = rec_path.parent / rule.raw_file
    if not raw.exists() or file_sha256(raw) != entries[0]["sha256"]:
        raise ProcessError(f"{RAW_DIR}/{rule.slot}/{rule.raw_file} is missing or does not match its record")
    return rec, raw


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
    write_cog(out, layer)
    entry = file_entry(out, layer.data)
    rec_path = raw.parent / RECORD_NAME
    return LayerOut(
        module=mod.NAME, module_version=mod.VERSION, rule=rule, layer=layer, file=rel,
        sha256=entry.sha256, data_sha256=entry.data_sha256, record=rec,
        raw_file=f"{RAW_DIR}/{rule.slot}/{rule.raw_file}", raw_sha256=file_sha256(raw),
        record_file=f"{RAW_DIR}/{rule.slot}/{RECORD_NAME}", record_sha256=file_sha256(rec_path),
    )


def site_folder(req: Request, root: Path | None = None) -> Path:
    return (sites_dir() if root is None else Path(root)) / req.site_id


@dataclass
class EngineOut:
    encoding: HeightEncoding
    build: dict
    png_sha256: str
    build_sha256: str


def make_engine_files(stage: Path, req: Request, height: LayerOut) -> EngineOut:
    d = height.layer.data
    enc = encoding_for_relief(float(d.min()), float(d.max()))
    png = stage / HEIGHT_PNG
    png.parent.mkdir(parents=True, exist_ok=True)
    write_png16(png, enc.encode(d))
    build = build_json(
        req.site_id, request_hash(req), req.layout, req.pitch_m, enc,
        HEIGHT_PNG, file_sha256(png), height.record.get("vertical_datum"),
    )
    write_json(stage / BUILD_JSON, build)
    return EngineOut(enc, build, file_sha256(png), file_sha256(stage / BUILD_JSON))


@dataclass
class ProcessResult:
    site: Path
    layers: list[LayerOut]
    engine: EngineOut


def run_process(req: Request, root: Path | None = None) -> ProcessResult:
    """build the package for req from its raw/ folder. all or nothing."""
    site = site_folder(req, root)
    if not (site / RAW_DIR).is_dir():
        raise ProcessError(f"{site} has no {RAW_DIR}/ folder, run fetch first")
    with staged(site) as stage:
        layers = [make_layer(site, stage, req, lid) for lid in LAYERS]
        engine = make_engine_files(stage, req, layers[0])
        write_json(stage / MANIFEST, manifest(req, layers, engine, tool_versions()))
    return ProcessResult(site, layers, engine)
