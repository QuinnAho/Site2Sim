"""glue for the ground masks: gather the layers and vectors, call the rule set, write the files.

writes layers/surface_<name>.tif (8-bit weights, summing to 255 per cell), layers/surface_class.tif
(the strongest surface per cell, for looking at) and unreal/layer_<name>.png for the engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely

from site2sim.fetch import file_entry, file_sha256
from site2sim.package import LAYERS_DIR, UNREAL_DIR
from site2sim.package.unreal import write_png8
from site2sim.process import ground_rules as rules
from site2sim.process import ground_tuning as G
from site2sim.process.ribbons import (
    distance_cover,
    polygon_cover,
    polygon_mask,
    ribbon_cover,
    segment_pieces,
)
from site2sim.process.site_grid import GridLayer, SiteGrid, write_cog
from site2sim.process.weights import strongest, to_255_blocks

# the layers the rules read. without any of them there are no masks
NEEDS = ("canopy", "imagery", "slope")
CLASS_FILE = f"{LAYERS_DIR}/surface_class.tif"


def surface_file(name: str) -> str:
    return f"{LAYERS_DIR}/surface_{name}.tif"


def paint_file(name: str) -> str:
    return f"{UNREAL_DIR}/layer_{name}.png"


@dataclass
class GroundOut:
    weights: np.ndarray  # (surfaces, rows, cols) uint8, table order
    classes: np.ndarray  # surface id per cell
    blocked: np.ndarray  # cells no placed tree may stand on: ribbons, water, buildings
    vectors_used: list[str]
    surfaces: list[dict] = field(default_factory=list)  # per surface: files, hashes, share
    class_layer: dict = field(default_factory=dict)
    seconds: float = 0.0


def rows_of(vectors: dict, vid: str) -> tuple[list[dict], list]:
    """a vector file's attribute rows and shapely geometries, empty when the package has no such file."""
    vf = vectors.get(vid)
    if vf is None or vf.table.num_rows == 0:
        return [], []
    t = vf.table
    geoms = list(shapely.from_wkb(t.column("geometry").to_numpy(zero_copy_only=False)))
    attrs = t.drop_columns(["geometry"]).to_pylist()
    return attrs, geoms


def _polys(geoms: list) -> list:
    return [g for g in geoms if g is not None and g.geom_type in ("Polygon", "MultiPolygon")]


def vector_inputs(vectors: dict, shape, tr) -> tuple:
    """asphalt, gravel and mapped-water coverage, the building mask, and the vector files read."""
    used = []
    attrs, geoms = rows_of(vectors, G.SEGMENT_FILE)
    pieces = []
    for a, g in zip(attrs, geoms, strict=True):
        pieces += segment_pieces(a.get("class"), a.get("road_surface"), a.get("road_flags"),
                                 a.get("level_rules"), g)
    if geoms:
        used.append(G.SEGMENT_FILE)
    asphalt = ribbon_cover(pieces, shape, tr, "asphalt")
    gravel = ribbon_cover(pieces, shape, tr, "gravel")
    attrs, geoms = rows_of(vectors, G.INFRASTRUCTURE_FILE)
    lots = {"asphalt": [], "gravel": []}
    for a, g in zip(attrs, geoms, strict=True):
        if a.get("class") in G.PARKING_CLASSES and g.geom_type in ("Polygon", "MultiPolygon"):
            # a car park is paved unless its own surface tag says otherwise
            lots["gravel" if a.get("surface") in G.UNPAVED_TAGS else "asphalt"].append(g)
    if any(lots.values()):
        used.append(G.INFRASTRUCTURE_FILE)
    np.maximum(asphalt, polygon_cover(lots["asphalt"], shape, tr), out=asphalt)
    np.maximum(gravel, polygon_cover(lots["gravel"], shape, tr), out=gravel)
    water_polys = []
    for vid in G.WATER_FILES:
        attrs, geoms = rows_of(vectors, vid)
        keep = [g for a, g in zip(attrs, geoms, strict=True)
                if _polys([g]) and a.get("class") not in G.WATER_SKIP_CLASSES]
        if keep:
            used.append(vid)
        water_polys += keep
    water_map = distance_cover(water_polys, shape, tr, G.WATER_MAP_NEAR_M, all_touched=False)
    _, geoms = rows_of(vectors, G.BUILDING_FILE)
    buildings = polygon_mask(_polys(geoms), shape, tr)
    if _polys(geoms):
        used.append(G.BUILDING_FILE)
    return asphalt, gravel, water_map, buildings, used


def make_ground(layers: dict, vectors: dict, grid: SiteGrid, band_names: list[str]) -> GroundOut:
    """the masks from the built layers (id -> array) and vector files (id -> VectorFile). pure apart from
    rasterio's rasteriser."""
    shape = (grid.rows, grid.cols)
    asphalt, gravel, water_map, buildings, used = vector_inputs(vectors, shape, grid.transform)
    img = layers["imagery"]
    band = {n: img[i] for i, n in enumerate(band_names)}
    inp = rules.GroundInputs(
        canopy=layers["canopy"], slope=layers["slope"], red=band["red"], green=band["green"], nir=band["nir"],
        asphalt=asphalt, gravel=gravel, water_map=water_map,
    )
    w8 = to_255_blocks(rules.weights(inp), G.QUANTISE_BLOCK_ROWS)
    ids = tuple(s["id"] for s in G.SURFACES)
    idx = {n: i for i, n in enumerate(G.NAMES)}
    blocked = buildings | (w8[idx["asphalt"]] > 0) | (w8[idx["gravel"]] > 0) | (w8[idx["water_bed"]] > 0)
    return GroundOut(w8, strongest(w8, ids), blocked, used)


def write_ground(stage: Path, g: GroundOut, grid: SiteGrid) -> GroundOut:
    """the weight layers, the class layer and the engine's paint images, with their hashes in g."""
    (stage / LAYERS_DIR).mkdir(parents=True, exist_ok=True)
    (stage / UNREAL_DIR).mkdir(parents=True, exist_ok=True)
    g.surfaces = []
    for i, s in enumerate(G.SURFACES):
        rel, png = surface_file(s["name"]), paint_file(s["name"])
        write_cog(stage / rel, GridLayer(g.weights[i], grid, 0, {}), (), "NEAREST")
        write_png8(stage / png, g.weights[i])
        e = file_entry(stage / rel, g.weights[i])
        g.surfaces.append({
            "id": s["id"], "name": s["name"], "file": rel, "sha256": e.sha256, "data_sha256": e.data_sha256,
            "may_be_empty": s["may_be_empty"],
            "share": float(g.weights[i].mean(dtype=np.float64) / 255),
            "png": {"file": png, "sha256": file_sha256(stage / png)},
        })
    write_cog(stage / CLASS_FILE, GridLayer(g.classes, grid, 0, {}), (), "NEAREST")
    e = file_entry(stage / CLASS_FILE, g.classes)
    g.class_layer = {"file": CLASS_FILE, "sha256": e.sha256, "data_sha256": e.data_sha256}
    return g
