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
from site2sim.process import moisture
from site2sim.process import nature_cliffs as cliffs
from site2sim.process import nature_tuning as N
from site2sim.process import slope as slope_layer
from site2sim.process import species as sp
from site2sim.process import species_landform as landform
from site2sim.process import tree_assets as A
from site2sim.process import tree_crowns as crowns_mod
from site2sim.process import tree_fill as fill
from site2sim.process import tree_place as place
from site2sim.process import tree_tops as tops
from site2sim.process import tree_tuning as T
from site2sim.process import tree_understory as under
from site2sim.process import trunk_offset as offset_rule
from site2sim.process import trunk_offset_tuning as offset_tuning
from site2sim.process.site_grid import SiteGrid
from site2sim.process.vector_grid import VectorFile, write_geoparquet

TREES_FILE = f"{LAYERS_DIR}/trees.parquet"
TREES_CSV = f"{UNREAL_DIR}/trees.csv"
ORIGINS = ("detected", "filled", "understory")
UNDERSTORY = 2
# the rule column's values: the cliff rules' then the trunk offset's (lane tp)
RULE_NAMES = (*cliffs.RULES, *offset_rule.RULES)
# the first eight are the table's, the next four lane 2e's placement (build.json 0.6.0), the last six the
# cliff rules' trunk and lean (0.7.0). x and y stay the crown top, base_z_cm the base under it
OLD_COLUMNS = ("id", "origin", "x_cm", "y_cm", "z_cm", "height_cm", "crown_radius_cm", "species")
PLACE_COLUMNS = (*OLD_COLUMNS, "variant", "yaw_deg", "scale", "base_z_cm")
TRUNK_COLUMNS = ("trunk_x_cm", "trunk_y_cm", "trunk_base_z_cm", "lean_deg", "lean_toward_deg", "rule")
CSV_COLUMNS = (*PLACE_COLUMNS, *TRUNK_COLUMNS)


def columns_for(build: dict) -> tuple[str, ...]:
    """the csv columns a build.json of its version lists: eight before 0.6.0, twelve in 0.6.0, all after."""
    if "assets" not in build.get("trees", {}):
        return OLD_COLUMNS
    minor = int(str(build.get("schema_version", "0.0.0")).split(".")[1])
    return PLACE_COLUMNS if minor < 7 else CSV_COLUMNS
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
    base: np.ndarray  # metres: the lowest ground under the trunk less the sink, under a detected tree's top
    trunk_east: np.ndarray  # where the trunk stands, the crown top unless the cliff rules moved it
    trunk_north: np.ndarray
    trunk_base: np.ndarray  # metres, the base at the trunk
    lean_deg: np.ndarray
    lean_toward_deg: np.ndarray
    rule: np.ndarray  # index into RULE_NAMES
    cliffs: dict  # the cliff rules' counts for the manifest
    # rule n2, None when it is off: the moisture index at each tree, 1 where picker 2 moved the species, and
    # the manifest's counts
    imi: np.ndarray | None = None
    ruled: np.ndarray | None = None
    landform: dict | None = None
    # the crown module's counts when it made the table, None when the tops and the fill did
    crowns: dict | None = None
    # the understory's counts when it ran (lane us), None when it was off
    understory: dict | None = None
    # the trunk offset's counts when it ran (lane tp), None when it was off
    trunk_offset: dict | None = None

    def __len__(self) -> int:
        return len(self.origin)


def cell_centres(idx: np.ndarray, grid: SiteGrid) -> np.ndarray:
    r, c = np.divmod(idx, grid.cols)
    tr = grid.transform
    return np.column_stack([tr.c + (c + 0.5) * tr.a, tr.f + (r + 0.5) * tr.e])


def tree_table(canopy: np.ndarray, height: np.ndarray, forest_type: np.ndarray | None,
               biome: np.ndarray | None, blocked: np.ndarray, grid: SiteGrid, seed: int,
               nature: bool | None = None, moisture_layer: np.ndarray | None = None,
               streams: np.ndarray | None = None, species_rule: bool | None = None,
               crowns: bool | None = None, understory: bool | None = None,
               understory_scale: float | None = None, trunk_offset: bool | None = None,
               trunk_direction: str | None = None) -> TreeTable:
    """nature runs the cliff rules, nature_tuning.NATURE_CLIFFS_ON when None. species_rule runs picker 2
    (landform.enabled when None) on the surviving trees, with the package's moisture layer (made from the
    height when None) and a mask of the cells near a flowline. crowns makes one tree per crown
    (tree_crowns.py, crown_tuning.CROWNS_ON when None), and False the detected tops plus the fill.
    understory adds the stems under the crowns after the canopy rows (tree_understory.py, its switch when
    None), at understory_scale of the stand table's count (its tuning or env when None). trunk_offset stands
    each canopy tree's base off its crown spot after the cliff rules (trunk_offset.py, its switch when None),
    by the direction function trunk_direction (its tuning or env when None)."""
    pitch = abs(grid.transform.a)
    ft = forest_type if forest_type is not None else np.zeros(canopy.shape, np.int64)
    group = sp.forest_group(ft, biome)
    canopy_ok = canopy >= T.MIN_TREE_M
    c = canopy.ravel().astype(np.float64)
    crown_counts = None
    if crowns_mod.enabled(crowns):
        cr = crowns_mod.delineate(canopy, blocked, pitch)
        det, filled, crown_counts = cr.tops, np.zeros(0, np.int64), cr.counts
        q = crowns_mod.group_counts(group, canopy_ok, det, pitch)
        det_xy = cell_centres(det, grid)
        xy, crown, det_h, fill_h = det_xy, cr.radius, c[det], np.zeros(0)
    else:
        det = tops.find_tops(canopy, pitch)
        q = fill.quotas(group, canopy_ok, det, pitch)
        rng = np.random.default_rng([seed, T.STREAM_FILL])
        filled = fill.place(canopy_ok & ~blocked, group, det, {g: v["need"] for g, v in q.items()}, pitch,
                            rng)
        det_xy = cell_centres(det, grid)
        # the jitter never takes a tree past the outer vertices, which are the site square's edge
        edge = cell_centres(np.array([0, grid.rows * grid.cols - 1]), grid)
        fill_xy = np.clip(cell_centres(filled, grid) + fill.jitter(len(filled), rng), edge.min(axis=0),
                          edge.max(axis=0))
        det_h, fill_h = c[det], fill.heights(c[filled], rng)
        xy = np.vstack([det_xy, fill_xy])
        # detected crowns see only detected trees, so another seed's fill never changes them
        crown = np.concatenate([tops.crowns(det_xy, det_h, det_xy), tops.crowns(fill_xy, fill_h, xy)])
    cells = np.concatenate([det, filled])
    groups = group.ravel()[cells]
    kinds = np.concatenate([np.zeros(len(det), np.int8), np.ones(len(filled), np.int8)])
    if crown_counts is not None:
        # a top the leftover rounds added is deduced, as the old fill was, so the cliff rules treat it so
        kinds = cr.gap.astype(np.int8)
    species = sp.draw(groups, np.random.default_rng([seed, T.STREAM_SPECIES]))
    heights = np.concatenate([det_h, fill_h])
    # the placement draws from its own stream, so nothing above moves
    ground_at = lambda e, n: place.triangles_clamped(height, grid.transform, e, n)  # noqa: E731
    pl = place.place(heights, crown, [T.SPECIES[s] for s in species], xy[:, 0], xy[:, 1], seed, ground_at)
    # the cliff rules run on the full table after every draw, so a tree that survives keeps its own
    on = N.NATURE_CLIFFS_ON if nature is None else nature
    if on:
        slope = slope_layer.derive({"height": height}, pitch)
        cl = cliffs.apply(kinds, xy[:, 0], xy[:, 1], heights, crown, pl.scale, slope, grid.transform,
                          ~blocked, canopy)
    else:
        cl = cliffs.unchanged(xy[:, 0], xy[:, 1])
    # the trunk offset runs after the cliff rules and before the understory, which reads the trunks
    offsets = None
    if offset_rule.enabled(trunk_offset):
        if not on:
            slope = slope_layer.derive({"height": height}, pitch)
        offsets = with_offsets(cl, heights, crown, pl.scale, slope, height, grid, ~blocked, seed,
                               offset_rule.direction_name(trunk_direction))
    moved = cl.rule == cliffs.MOVED
    rooted = moved | (cl.rule == offset_rule.OFFSET) | (cl.rule == offset_rule.OFF_ROAD)
    base, trunk_base = pl.base_m.copy(), pl.base_m.copy()
    if rooted.any():
        trunk_base[rooted] = place.base_height_m(ground_at, cl.trunk_east[rooted], cl.trunk_north[rooted],
                                                 pl.scale[rooted])
    # a filled tree moves whole, so its cell, ground and base go with it
    whole = moved & (kinds == 1)
    base[whole] = trunk_base[whole]
    r, c = cliffs.cell_of(grid.transform, height.shape, cl.east, cl.north)
    cells = np.where(whole, r * grid.cols + c, cells)
    k = cl.keep
    species_k, extra = species[k], {}
    if landform.enabled(species_rule):
        extra, species_k = landform_species(species[k], groups[k], cells[k], height, pitch, grid, seed,
                                            moisture_layer, streams)
    t = TreeTable(
        origin=kinds[k], cell=cells[k], east=cl.east[k], north=cl.north[k],
        ground=height.ravel()[cells[k]].astype(np.float64), height=heights[k], crown=crown[k],
        species=species_k, group=groups[k], quotas=q,
        variant=pl.variant[k], yaw_deg=pl.yaw_deg[k], scale=pl.scale[k], base=base[k],
        trunk_east=cl.trunk_east[k], trunk_north=cl.trunk_north[k], trunk_base=trunk_base[k],
        lean_deg=cl.lean_deg[k], lean_toward_deg=cl.lean_toward_deg[k], rule=cl.rule[k],
        cliffs={"on": bool(on), **cliffs.summary(cl, kinds)}, crowns=crown_counts, trunk_offset=offsets,
        **extra,
    )
    if not under.enabled(understory):
        return t
    # the understory comes after every canopy rule, so it never moves a canopy row. the cliff rules skip it
    u = under.place_stems(canopy, blocked, group, grid.transform, t.trunk_east, t.trunk_north, t.crown,
                          under.stand_table(), under.variants_from(A.ASSETS), seed, understory_scale,
                          slope=slope_layer.derive({"height": height}, pitch))
    u_species, u_extra = u.species, None
    if t.imi is not None:
        u_extra, u_species = landform_species(u.species, u.group, u.cell, height, pitch, grid, seed,
                                              moisture_layer, streams)
    return with_understory(t, u, u_species, u_extra, place.base_height_m(ground_at, u.east, u.north, u.scale),
                           height)


def with_understory(t: TreeTable, u, species: np.ndarray, extra: dict | None, base: np.ndarray,
                    height: np.ndarray) -> TreeTable:
    """the canopy table with the understory's rows after it: origin understory, no lean, the trunk at the
    stem, its own variant, scale and yaw."""
    n = len(u)
    cat = np.concatenate
    imi, ruled = t.imi, t.ruled
    if extra is not None:
        imi, ruled = cat([t.imi, extra["imi"]]), cat([t.ruled, extra["ruled"]])
    return TreeTable(
        origin=cat([t.origin, np.full(n, UNDERSTORY, t.origin.dtype)]), cell=cat([t.cell, u.cell]),
        east=cat([t.east, u.east]), north=cat([t.north, u.north]),
        ground=cat([t.ground, height.ravel()[u.cell].astype(np.float64)]), height=cat([t.height, u.height]),
        crown=cat([t.crown, u.crown]), species=cat([t.species, species]), group=cat([t.group, u.group]),
        quotas=t.quotas, variant=cat([t.variant, u.variant]), yaw_deg=cat([t.yaw_deg, u.yaw_deg]),
        scale=cat([t.scale, u.scale]), base=cat([t.base, base]),
        trunk_east=cat([t.trunk_east, u.east]), trunk_north=cat([t.trunk_north, u.north]),
        trunk_base=cat([t.trunk_base, base]), lean_deg=cat([t.lean_deg, np.zeros(n)]),
        lean_toward_deg=cat([t.lean_toward_deg, np.zeros(n)]),
        rule=cat([t.rule, np.full(n, cliffs.NONE, t.rule.dtype)]), cliffs=t.cliffs, imi=imi, ruled=ruled,
        landform=t.landform, crowns=t.crowns, trunk_offset=t.trunk_offset,
        understory={**u.counts, "species_ruled": int(extra["ruled"].sum()) if extra else 0},
    )


def with_offsets(cl, heights: np.ndarray, crown: np.ndarray, scale: np.ndarray, slope: np.ndarray,
                 height: np.ndarray, grid: SiteGrid, free: np.ndarray, seed: int, direction: str) -> dict:
    """the trunk offset on the cliff rules' kept rows, written into cl's trunk, rule and lean columns. its
    counts for the manifest, with the lean of the trees it moved."""
    k = np.flatnonzero(cl.keep)
    e, n = cl.east[k], cl.north[k]
    r, c = cliffs.cell_of(grid.transform, height.shape, e, n)
    down = offset_rule.downslope_of(height, grid.transform, e, n)
    o = offset_rule.apply(e, n, cl.trunk_east[k], cl.trunk_north[k], cl.rule[k], heights[k], crown[k],
                          scale[k], r * grid.cols + c, slope[r, c], down, slope, grid.transform, free, seed,
                          direction)
    cl.trunk_east[k], cl.trunk_north[k], cl.rule[k] = o.trunk_east, o.trunk_north, o.rule
    mine = k[(o.rule == offset_rule.OFFSET) | (o.rule == offset_rule.OFF_ROAD)]
    lean, toward = cliffs.lean_of(cl.trunk_east[mine], cl.trunk_north[mine], cl.east[mine], cl.north[mine],
                                  heights[mine])
    cl.lean_deg[mine], cl.lean_toward_deg[mine] = lean, toward
    over = {f"lean_over_{d:g}_deg_share": float((lean > d).mean()) if len(lean) else 0.0
            for d in offset_tuning.REPORT_LEAN_OVER_DEG}
    return {**o.counts, "median_lean_deg": float(np.median(lean)) if len(lean) else 0.0, **over,
            "largest_lean_deg": float(lean.max(initial=0.0))}


def landform_species(drawn: np.ndarray, group: np.ndarray, cells: np.ndarray, height: np.ndarray,
                     pitch: float, grid: SiteGrid, seed: int, moisture_layer: np.ndarray | None,
                     streams: np.ndarray | None) -> tuple[dict, np.ndarray]:
    """rule n2 on the surviving trees: the table fields it adds and the new species."""
    an = moisture.analyse(height, pitch)
    imi_grid = moisture_layer
    if imi_grid is None:
        imi_grid = moisture.upsample_index(an.imi, height.shape, an.k)
    imi = imi_grid.ravel()[cells].astype(np.float64)
    gorge = moisture.upsample_nearest(an.gorge, height.shape, an.k).ravel()[cells]
    stream = np.zeros(len(cells), bool) if streams is None else streams.ravel()[cells]
    ridge = moisture.upsample_nearest(an.ridge, height.shape, an.k).ravel()[cells]
    new = landform.assign(drawn, group, imi, gorge, ridge, stream, seed)
    ruled = new != drawn
    return {"imi": imi.astype(np.float32), "ruled": ruled,
            "landform": {"on": True, "module": landform.NAME, "module_version": landform.VERSION,
                         "ruled": int(ruled.sum())}}, new


def arrow_table(t: TreeTable) -> pa.Table:
    pts = shapely.points(t.east, t.north)
    extra = {} if t.imi is None else {"imi": pa.array(t.imi),
                                      "species_rule": pa.array([landform.RULES[int(r)] for r in t.ruled])}
    return pa.table({
        "id": pa.array(np.arange(len(t), dtype=np.int32)),
        "origin": pa.array([ORIGINS[k] for k in t.origin], pa.string()),
        "east_m": pa.array(t.east), "north_m": pa.array(t.north), "ground_m": pa.array(t.ground),
        "height_m": pa.array(t.height), "crown_radius_m": pa.array(t.crown),
        "species": pa.array([T.SPECIES[s] for s in t.species], pa.string()),
        "forest_group": pa.array(t.group.astype(np.int32)),
        "trunk_east_m": pa.array(t.trunk_east), "trunk_north_m": pa.array(t.trunk_north),
        "lean_deg": pa.array(t.lean_deg), "lean_toward_deg": pa.array(t.lean_toward_deg),
        "rule": pa.array([RULE_NAMES[r] for r in t.rule], pa.string()), **extra,
        "geometry": pa.array([shapely.to_wkb(p, byte_order=1) for p in pts], pa.binary()),
    })


def csv_text(t: TreeTable) -> str:
    """engine units: X east, Y south, Z up, centimetres. z is the ground under the tree, base_z_cm is where
    its trunk starts, the lowest ground under the trunk less the sink. the trunk columns say where a tree the
    cliff rules moved really roots, and how far it leans toward its crown top (a compass bearing)."""
    x, y, z = site_to_engine(t.east, t.north, t.ground)
    tx, ty, _ = site_to_engine(t.trunk_east, t.trunk_north, t.ground)
    base, tbase = t.base * 100, t.trunk_base * 100
    lines = [",".join(CSV_COLUMNS)]
    for i in range(len(t)):
        lines.append(f"{i},{ORIGINS[t.origin[i]]},{x[i]:.1f},{y[i]:.1f},{z[i]:.1f},{t.height[i] * 100:.1f},"
                     f"{t.crown[i] * 100:.1f},{T.SPECIES[t.species[i]]},{t.variant[i]},{t.yaw_deg[i]:.3f},"
                     f"{t.scale[i]:.6f},{base[i]:.1f},{tx[i]:.1f},{ty[i]:.1f},{tbase[i]:.1f},"
                     f"{t.lean_deg[i]:.4f},{t.lean_toward_deg[i]:.3f},{RULE_NAMES[t.rule[i]]}")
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
