"""mapped vectors to coverage on the site grid: road ribbons, car parks, mapped water, buildings.

a road becomes a ribbon of its surface with a width from its class, cut where the source marks a
bridge, a tunnel or a change of surface. the edge of a ribbon fades over EDGE_M, measured with a
distance transform from the rasterised centre line, so it is soft and never stair-stepped.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy import ndimage
from shapely.ops import substring

from site2sim.process import ground_tuning as G


@dataclass(frozen=True)
class Piece:
    line: shapely.LineString
    surface: str  # "asphalt" or "gravel"
    half_m: float


def surface_of(road_class: str | None, tag: str | None) -> str:
    """the source's own surface tag wins, else the class decides."""
    if tag in G.PAVED_TAGS:
        return "asphalt"
    if tag in G.UNPAVED_TAGS:
        return "gravel"
    return "asphalt" if road_class in G.PAVED_CLASSES else "gravel"


def _covers(rule: dict, t: float) -> bool:
    b = rule.get("between")
    return b is None or (b[0] <= t <= b[1])


def _at(rules: list[dict] | None, t: float) -> list[dict]:
    return [r for r in (rules or []) if _covers(r, t)]


def segment_pieces(road_class: str | None, surfaces: list | None, flags: list | None, levels: list | None,
                   geom) -> list[Piece]:
    """one overture segment cut into ribbons at every rule boundary. spans on a bridge, in a tunnel or
    off the ground level are dropped."""
    half = G.ROAD_WIDTH_M.get(road_class, G.ROAD_WIDTH_DEFAULT_M) / 2
    rules = [*(surfaces or []), *(flags or []), *(levels or [])]
    cuts = sorted({0.0, 1.0, *[x for r in rules if r.get("between") for x in r["between"]]})
    lines = list(shapely.get_parts(geom)) if geom is not None else []
    out = []
    for line in lines:
        # the rules' fractions run along one line, so a multi-line takes each part as a whole at its middle
        spans = zip(cuts[:-1], cuts[1:], strict=True) if len(lines) == 1 else [(0.0, 1.0)]
        for a, b in spans:
            if b - a <= 0:
                continue
            mid = (a + b) / 2 if len(lines) == 1 else 0.5
            if any(set(r.get("values") or []) & G.SKIP_FLAGS for r in _at(flags, mid)):
                continue
            if any(r.get("value") not in (None, 0) for r in _at(levels, mid)):
                continue
            tags = [r.get("value") for r in _at(surfaces, mid)]
            part = line if (a, b) == (0.0, 1.0) else substring(line, a, b, normalized=True)
            if part.is_empty or part.length == 0:
                continue
            out.append(Piece(part, surface_of(road_class, tags[0] if tags else None), half))
    return out


def _window(shape: tuple[int, int], tr: Affine, bounds, pad_m: float):
    """the rows and columns of the grid that hold bounds plus pad, and that window's transform."""
    rows, cols = shape
    minx, miny, maxx, maxy = bounds
    c0 = max(0, math.floor((minx - pad_m - tr.c) / tr.a))
    c1 = min(cols, math.ceil((maxx + pad_m - tr.c) / tr.a))
    r0 = max(0, math.floor((maxy + pad_m - tr.f) / tr.e))
    r1 = min(rows, math.ceil((miny - pad_m - tr.f) / tr.e))
    return r0, r1, c0, c1, tr @ Affine.translation(c0, r0)


def _fade(d_m: np.ndarray, reach_m: float) -> np.ndarray:
    # 1 up to the reach, then down to 0 over one edge width centred on it
    return np.clip((reach_m - d_m) / G.EDGE_M + 0.5, 0.0, 1.0).astype(np.float32)


def distance_cover(geoms: list, shape, tr: Affine, reach_m: float, all_touched: bool) -> np.ndarray:
    """1 within reach_m of the geometries, fading over EDGE_M. polygons count from their outline out."""
    out = np.zeros(shape, dtype=np.float32)
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return out
    pitch = abs(tr.a)
    bounds = shapely.total_bounds(np.array(geoms, dtype=object))
    r0, r1, c0, c1, wtr = _window(shape, tr, bounds, reach_m + G.EDGE_M + 2 * pitch)
    if r1 <= r0 or c1 <= c0:
        return out
    m = rasterize([(g, 1) for g in geoms], out_shape=(r1 - r0, c1 - c0), transform=wtr, fill=0,
                  all_touched=all_touched, dtype="uint8").astype(bool)
    if not m.any():
        return out
    d = ndimage.distance_transform_edt(~m) * pitch
    out[r0:r1, c0:c1] = _fade(d, reach_m)
    return out


def ribbon_cover(pieces: list[Piece], shape, tr: Affine, surface: str) -> np.ndarray:
    """the coverage of one surface's ribbons, the widest one where two overlap."""
    out = np.zeros(shape, dtype=np.float32)
    for half in sorted({p.half_m for p in pieces if p.surface == surface}):
        lines = [p.line for p in pieces if p.surface == surface and p.half_m == half]
        np.maximum(out, distance_cover(lines, shape, tr, half, all_touched=True), out=out)
    return out


def polygon_cover(polys: list, shape, tr: Affine) -> np.ndarray:
    """1 inside the polygons, fading to 0 one EDGE_M outside them."""
    return distance_cover(polys, shape, tr, G.EDGE_M / 2, all_touched=False)


def polygon_mask(polys: list, shape, tr: Affine) -> np.ndarray:
    """the cells whose centre is inside a polygon."""
    polys = [p for p in polys if p is not None and not p.is_empty]
    if not polys:
        return np.zeros(shape, dtype=bool)
    m = rasterize([(p, 1) for p in polys], out_shape=shape, transform=tr, fill=0, dtype="uint8")
    return m.astype(bool)
