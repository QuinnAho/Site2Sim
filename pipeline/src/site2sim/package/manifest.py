"""the manifest, site.json: what was asked, the frame, every layer and its source, and how it was made.

the block builders are pure. tool_versions reads the installed packages and the lock file.
no clock and no machine name goes in, so a rerun on the same machine gives the same bytes.
"""

from __future__ import annotations

import hashlib
import platform
from importlib import metadata

import pyproj
import rasterio

from site2sim.fetch import REPO_ROOT
from site2sim.package import BUILD_JSON, HEIGHT_PNG, REPORT, SCHEMA_VERSION
from site2sim.package.unreal import layout_dict
from site2sim.request import Request, request_hash

GEOID_REASON = (
    "heights stay in the source's vertical datum. a geoid offset is needed only when a layer "
    "brings ellipsoid heights, and none does yet"
)
CROSS_MACHINE = (
    "another machine may differ in the last bits of a resampled float, so the golden test compares "
    "float layers within 1 mm and the height image within 1 step"
)
PACKAGES = ("site2sim", "rasterio", "pyproj", "numpy", "pillow", "jsonschema")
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
    return {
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


def layer_entry(lay) -> dict:
    rec = lay.record
    d = lay.layer.data
    return {
        "id": lay.rule.layer,
        "file": lay.file,
        "sha256": lay.sha256,
        "data_sha256": lay.data_sha256,
        "module": lay.module,
        "module_version": lay.module_version,
        "dtype": lay.rule.dtype,
        "units": lay.rule.units,
        "resampling": lay.rule.resampling,
        "empty_cells": lay.layer.empty_cells,
        "stats": {"min": float(d.min()), "max": float(d.max())},
        "datum_operation": lay.layer.datum_operation,
        "raw": {
            "slot": rec["slot"],
            "module": rec["module"],
            "module_version": rec["module_version"],
            "file": lay.raw_file,
            "record": lay.record_file,
        },
        # copied from the raw record as it is, so the credit line is the source's own words
        "source": dict(rec["source"]),
    }


def provenance_block(layers, engine, tools: dict) -> dict:
    inputs = []
    for lay in layers:
        href = lay.record["source"]["address"]
        inputs.append({"file": lay.raw_file, "sha256": lay.raw_sha256, "href": href})
        inputs.append({"file": lay.record_file, "sha256": lay.record_sha256, "href": []})
    outputs = [{"file": lay.file, "sha256": lay.sha256} for lay in layers]
    outputs += [
        {"file": HEIGHT_PNG, "sha256": engine.png_sha256},
        {"file": BUILD_JSON, "sha256": engine.build_sha256},
    ]
    return {
        "inputs": inputs,
        "parameters": {
            "resampling": {lay.rule.layer: lay.rule.resampling for lay in layers},
            "height_encoding": {"z0_m": engine.encoding.z0_m, "scale_z": engine.encoding.scale_z},
        },
        "tools": tools,
        "outputs": outputs,
    }


def manifest(req: Request, layers, engine, tools: dict) -> dict:
    height = layers[0]
    outs = [lay.file for lay in layers] + [HEIGHT_PNG, BUILD_JSON]
    return {
        "schema_version": SCHEMA_VERSION,
        "site_id": req.site_id,
        "request_sha256": request_hash(req),
        "request": req.to_dict(),
        "frame": frame_block(req, height.layer.grid, height.record.get("vertical_datum")),
        "layers": [layer_entry(lay) for lay in layers],
        "classes": [],
        "provenance": provenance_block(layers, engine, tools),
        "determinism": {
            "scope": "a rerun with the same request and raw data on the same machine",
            "bit_identical": [*outs, "site.json"],
            "not_identical": [],
            "across_machines": CROSS_MACHINE,
        },
        "checks": REPORT,
    }
