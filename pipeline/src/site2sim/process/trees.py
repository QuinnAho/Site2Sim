"""glue for the tree table: detected tops, filled trees up to the target density, crowns and species.

writes layers/trees.parquet in site metres and unreal/trees.csv in engine units. the same seed gives
the same table. another seed leaves the detected trees where they are and changes the fill and the
species. `tree_table` is pure, so the validator can rebuild the table from the package and compare.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import shapely

from site2sim.fetch import file_sha256
from site2sim.frames.engine_coords import site_to_engine
from site2sim.package import LAYERS_DIR, UNREAL_DIR
from site2sim.process import species as sp
from site2sim.process import tree_fill as fill
from site2sim.process import tree_place as place
from site2sim.process import tree_tops as tops
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import SiteGrid
from site2sim.process.vector_grid import VectorFile, write_geoparquet

TREES_FILE = f"{LAYERS_DIR}/trees.parquet"
TREES_CSV = f"{UNREAL_DIR}/trees.csv"
ORIGINS = ("detected", "filled")
# the first eight are the table's, the last four are lane 2e's placement (build.json 0.6.0)
OLD_COLUMNS = ("id", "origin", "x_cm", "y_cm", "z_cm", "height_cm", "crown_radius_cm", "species")
CSV_COLUMNS = (*OLD_COLUMNS, "variant", "yaw_deg", "scale", "base_z_cm")
METHOD = (
    "detected: local maxima of the canopy smoothed with a gaussian, in a window that grows with height, "
    "flats collapsed to one top. filled: seeded blue noise inside canopy, off ribbons, water and buildings, "
    "up to a target number of canopy trees per hectare per forest group"
)


@dataclass
class TreeTable:
    origin: np.ndarray  # 0 detected, 1 filled
    cell: np.ndarray  # flat index of the cell each tree stands on
    east: np.ndarray
    north: np.ndarray
    ground: np.ndarray
    height: np.ndarray
    crown: np.ndarray
    species: np.ndarray  # index into T.SPECIES
    group: np.ndarray  # forest type group code
    quotas: dict
    variant: np.ndarray  # the variant name each tree is drawn as
    yaw_deg: np.ndarray
    scale: np.ndarray
    base: np.ndarray  # metres: the lowest ground under the trunk less the sink

    def __len__(self) -> int:
        return len(self.origin)


def cell_centres(idx: np.ndarray, grid: SiteGrid) -> np.ndarray:
    r, c = np.divmod(idx, grid.cols)
    tr = grid.transform
    return np.column_stack([tr.c + (c + 0.5) * tr.a, tr.f + (r + 0.5) * tr.e])


def tree_table(canopy: np.ndarray, height: np.ndarray, forest_type: np.ndarray | None,
               biome: np.ndarray | None, blocked: np.ndarray, grid: SiteGrid, seed: int) -> TreeTable:
    pitch = abs(grid.transform.a)
    det = tops.find_tops(canopy, pitch)
    ft = forest_type if forest_type is not None else np.zeros(canopy.shape, np.int64)
    group = sp.forest_group(ft, biome)
    canopy_ok = canopy >= T.MIN_TREE_M
    q = fill.quotas(group, canopy_ok, det, pitch)
    rng = np.random.default_rng([seed, T.STREAM_FILL])
    filled = fill.place(canopy_ok & ~blocked, group, det, {g: v["need"] for g, v in q.items()}, pitch, rng)
    det_xy = cell_centres(det, grid)
    # the jitter never takes a tree past the outer vertices, which are the site square's edge
    edge = cell_centres(np.array([0, grid.rows * grid.cols - 1]), grid)
    fill_xy = np.clip(cell_centres(filled, grid) + fill.jitter(len(filled), rng), edge.min(axis=0),
                      edge.max(axis=0))
    c = canopy.ravel().astype(np.float64)
    det_h, fill_h = c[det], fill.heights(c[filled], rng)
    xy = np.vstack([det_xy, fill_xy])
    # detected crowns see only detected trees, so another seed's fill never changes them
    crown = np.concatenate([tops.crowns(det_xy, det_h, det_xy), tops.crowns(fill_xy, fill_h, xy)])
    cells = np.concatenate([det, filled])
    groups = group.ravel()[cells]
    kinds = np.concatenate([np.zeros(len(det), np.int8), np.ones(len(filled), np.int8)])
    species = sp.draw(groups, np.random.default_rng([seed, T.STREAM_SPECIES]))
    heights = np.concatenate([det_h, fill_h])
    # the placement draws from its own stream, so nothing above moves
    ground_at = lambda e, n: place.triangles_clamped(height, grid.transform, e, n)  # noqa: E731
    pl = place.place(heights, [T.SPECIES[s] for s in species], xy[:, 0], xy[:, 1], seed, ground_at)
    return TreeTable(
        origin=kinds, cell=cells, east=xy[:, 0], north=xy[:, 1],
        ground=height.ravel()[cells].astype(np.float64), height=heights, crown=crown,
        species=species, group=groups, quotas=q,
        variant=pl.variant, yaw_deg=pl.yaw_deg, scale=pl.scale, base=pl.base_m,
    )


def arrow_table(t: TreeTable) -> pa.Table:
    pts = shapely.points(t.east, t.north)
    return pa.table({
        "id": pa.array(np.arange(len(t), dtype=np.int32)),
        "origin": pa.array([ORIGINS[k] for k in t.origin], pa.string()),
        "east_m": pa.array(t.east), "north_m": pa.array(t.north), "ground_m": pa.array(t.ground),
        "height_m": pa.array(t.height), "crown_radius_m": pa.array(t.crown),
        "species": pa.array([T.SPECIES[s] for s in t.species], pa.string()),
        "forest_group": pa.array(t.group.astype(np.int32)),
        "geometry": pa.array([shapely.to_wkb(p, byte_order=1) for p in pts], pa.binary()),
    })


def csv_text(t: TreeTable) -> str:
    """engine units: X east, Y south, Z up, centimetres. z is the ground under the tree, base_z_cm is where
    its trunk starts, the lowest ground under the trunk less the sink."""
    x, y, z = site_to_engine(t.east, t.north, t.ground)
    base = t.base * 100
    lines = [",".join(CSV_COLUMNS)]
    for i in range(len(t)):
        lines.append(f"{i},{ORIGINS[t.origin[i]]},{x[i]:.1f},{y[i]:.1f},{z[i]:.1f},{t.height[i] * 100:.1f},"
                     f"{t.crown[i] * 100:.1f},{T.SPECIES[t.species[i]]},{t.variant[i]},{t.yaw_deg[i]:.3f},"
                     f"{t.scale[i]:.6f},{base[i]:.1f}")
    return "\n".join(lines) + "\n"


def trees_assets_fields(site_id: str | None, whole_site: bool | None = None) -> dict:
    """the build.json trees block's 0.6.0 fields: the variants with their engine paths and bounds heights, and
    the box the engine step places in (the scatter patch, in engine cm), or None for the whole site.
    whole_site defaults to tree_tuning.TREES_WHOLE_SITE."""
    from site2sim.process import scatter_tuning, tree_assets

    whole = T.TREES_WHOLE_SITE if whole_site is None else whole_site
    bounds = None if whole else scatter_tuning.PATCHES.get(site_id)
    return {"assets": tree_assets.assets_block(), "bounds": bounds}


@dataclass
class TreesOut:
    table: TreeTable
    sha256: str
    csv_sha256: str
    seconds: float = 0.0


def write_trees(stage: Path, t: TreeTable, grid: SiteGrid) -> TreesOut:
    (stage / LAYERS_DIR).mkdir(parents=True, exist_ok=True)
    (stage / UNREAL_DIR).mkdir(parents=True, exist_ok=True)
    bounds = None
    if len(t):
        bounds = [float(t.east.min()), float(t.north.min()), float(t.east.max()), float(t.north.max())]
    vf = VectorFile("trees", arrow_table(t), ["Point"] if len(t) else [], bounds, len(t), len(t))
    write_geoparquet(stage / TREES_FILE, vf, grid.crs)
    (stage / TREES_CSV).write_bytes(csv_text(t).encode("utf-8"))
    return TreesOut(t, file_sha256(stage / TREES_FILE), file_sha256(stage / TREES_CSV))
