"""a clipped vector file (geoparquet in site metres) as svg path text, in site metres, north up."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq
import shapely

from site2sim.report import tuning as T


def geometry_column(table) -> str:
    meta = (table.schema.metadata or {}).get(b"geo")
    if meta:
        try:
            return json.loads(meta)["primary_column"]
        except (ValueError, KeyError):
            pass
    return "geometry"


def ring_d(coords, d: int) -> str:
    # svg y points down, so north is negated and the viewBox is set to match
    pts = [f"{x:.{d}f},{-y:.{d}f}" for x, y, *_ in coords]
    return "M" + "L".join(pts) + "Z"


def paths(geoms, d: int = T.COORD_DECIMALS_M) -> dict[str, str]:
    """path text for lines, polygons and points. an empty kind is an empty string."""
    lines, polys, pts = [], [], []
    for g in geoms:
        if g is None or g.is_empty:
            continue
        for part in shapely.get_parts(g):
            t = part.geom_type
            if t == "Point":
                pts.append(f"M{part.x:.{d}f},{-part.y:.{d}f}h0")
            elif t in ("LineString", "LinearRing"):
                lines.append(ring_d(part.coords, d).rstrip("Z"))
            elif t == "Polygon":
                polys.append(ring_d(part.exterior.coords, d))
                polys.extend(ring_d(r.coords, d) for r in part.interiors)
    return {"lines": "".join(lines), "polygons": "".join(polys), "points": "".join(pts)}


def read_vector(path: Path) -> tuple[dict[str, str], int]:
    table = pq.read_table(path)
    col = geometry_column(table)
    if col not in table.column_names:
        raise ValueError(f"{path.name} has no geometry column")
    geoms = shapely.from_wkb(table.column(col).to_pylist())
    return paths(geoms), len(geoms)
