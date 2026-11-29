"""raw vectors to the site frame: the one generic step every vector file goes through.

a vector module only brings a VectorRule (which slot, which files, how to read them, which
attribute orders the rows). reprojecting, clipping and the geoparquet bytes are here.
every feature keeps its own attributes. nothing is merged or chosen between sources.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pyproj
import shapely
from shapely.geometry import box, shape

from site2sim.process.tuning import VECTOR_COMPRESSION

GEOMETRY = "geometry"
# geoparquet's own version for the "geo" metadata
GEOPARQUET_VERSION = "1.1.0"


@dataclass(frozen=True)
class VectorRule:
    slot: str
    files: tuple[str, ...]  # file names inside raw/<slot>/, each becomes layers/vectors/<stem>.parquet
    reader: str  # "geojson" or "geoparquet"
    order_by: str  # an attribute that is unique per feature, so the row order never depends on the reader
    crs: str = "EPSG:4326"  # what the raw files are in


@dataclass
class VectorFile:
    id: str
    table: pa.Table  # attributes plus a wkb geometry column, in the site frame, rows in order
    geometry_types: list[str]
    bounds: list[float] | None
    features_raw: int
    features_kept: int


def read_geojson(path: Path) -> tuple[pa.Table, list]:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    feats = d.get("features", [])
    attrs = pa.Table.from_pylist([f.get("properties") or {} for f in feats])
    geoms = [shape(f["geometry"]) if f.get("geometry") else None for f in feats]
    return attrs, geoms


def read_geoparquet(path: Path) -> tuple[pa.Table, list]:
    t = pq.read_table(path)
    meta = json.loads((t.schema.metadata or {}).get(b"geo", b"{}"))
    col = meta.get("primary_column", GEOMETRY)
    geoms = list(shapely.from_wkb(t.column(col).to_numpy(zero_copy_only=False)))
    return t.drop_columns([col]), geoms


READERS = {"geojson": read_geojson, "geoparquet": read_geoparquet}


def to_site(geoms: list, pipeline: str) -> list:
    """every geometry through the pinned proj pipeline, lon/lat in, site metres out."""
    t = pyproj.Transformer.from_pipeline(pipeline)

    def move(xy: np.ndarray) -> np.ndarray:
        x, y = t.transform(xy[:, 0], xy[:, 1])
        return np.column_stack([x, y])

    return [None if g is None else shapely.transform(g, move) for g in geoms]


def clip_to_square(geom, half_m: float, centre: tuple[float, float] = (0.0, 0.0)):
    """the part of geom inside the square of half side half_m about centre, of the same dimension, or none.

    a polygon that only touches the edge leaves a line, and a line that crosses a corner a point:
    those slivers are dropped, so a layer of areas stays areas. an invalid input is repaired first.
    """
    if geom is None or geom.is_empty:
        return None
    dim = shapely.get_dimensions(geom)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    ce, cn = centre
    cut = shapely.intersection(geom, box(ce - half_m, cn - half_m, ce + half_m, cn + half_m))
    parts = [p for p in shapely.get_parts(cut) if shapely.get_dimensions(p) == dim and not p.is_empty]
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    kind = {0: shapely.MultiPoint, 1: shapely.MultiLineString, 2: shapely.MultiPolygon}[dim]
    flat = [q for p in parts for q in shapely.get_parts(p)]
    return kind(flat)


def bbox_column(geoms: list) -> pa.StructArray:
    b = shapely.bounds(np.array(geoms, dtype=object)) if geoms else np.zeros((0, 4))
    arrays = [pa.array(b[:, i], pa.float64()) for i in (0, 2, 1, 3)]
    return pa.StructArray.from_arrays(arrays, names=["xmin", "xmax", "ymin", "ymax"])


def site_vector(id_: str, attrs: pa.Table, geoms: list, pipeline: str, half_m: float,
                order_by: str, centre: tuple[float, float] = (0.0, 0.0)) -> VectorFile:
    """reproject, clip and order one file's features. pure apart from proj."""
    clipped = [clip_to_square(g, half_m, centre) for g in to_site(geoms, pipeline)]
    keep = [i for i, g in enumerate(clipped) if g is not None]
    t = attrs.take(pa.array(keep, pa.int64())) if attrs.num_columns else pa.table({})
    kept = [clipped[i] for i in keep]
    if order_by in t.column_names and t.num_rows:
        idx = pc.sort_indices(t, sort_keys=[(order_by, "ascending")]).to_pylist()
        t = t.take(pa.array(idx, pa.int64()))
        kept = [kept[i] for i in idx]
    if "bbox" in t.column_names:
        # the raw covering is in lon/lat, so it is recomputed in the site frame rather than kept wrong
        t = t.set_column(t.column_names.index("bbox"), "bbox", bbox_column(kept))
    wkb = pa.array([shapely.to_wkb(g, byte_order=1) for g in kept], pa.binary())
    t = t.append_column(GEOMETRY, wkb) if t.num_columns else pa.table({GEOMETRY: wkb})
    types = sorted({g.geom_type for g in kept})
    bounds = [float(v) for v in shapely.total_bounds(np.array(kept, dtype=object))] if kept else None
    return VectorFile(id_, t, types, bounds, len(geoms), len(kept))


def geo_metadata(vf: VectorFile, crs: str) -> dict:
    col = {
        "encoding": "WKB",
        "geometry_types": vf.geometry_types,
        "crs": pyproj.CRS.from_user_input(crs).to_json_dict(),
    }
    if vf.bounds:
        col["bbox"] = vf.bounds
    if "bbox" in vf.table.column_names:
        col["covering"] = {"bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}
    return {"version": GEOPARQUET_VERSION, "primary_column": GEOMETRY, "columns": {GEOMETRY: col}}


def write_geoparquet(path: Path, vf: VectorFile, crs: str) -> None:
    """geoparquet with the site frame in its metadata. fixed compression and no clock, so a rerun gives the
    same bytes."""
    meta = {b"geo": json.dumps(geo_metadata(vf, crs), sort_keys=True).encode("utf-8")}
    # the raw schema's own metadata (and the geometry field's geoarrow tag) described lon/lat, so it goes
    fields = [pa.field(f.name, f.type, f.nullable) for f in vf.table.schema]
    t = vf.table.cast(pa.schema(fields)).replace_schema_metadata(meta)
    pq.write_table(t, path, compression=VECTOR_COMPRESSION)


def read_site_vector(path: Path) -> tuple[pa.Table, list, dict]:
    """a written layer back: attributes, shapely geometries and the geo metadata."""
    t = pq.read_table(path)
    meta = json.loads((t.schema.metadata or {}).get(b"geo", b"{}"))
    col = meta.get("primary_column", GEOMETRY)
    geoms = list(shapely.from_wkb(t.column(col).to_numpy(zero_copy_only=False))) if t.num_rows else []
    return t, geoms, meta
