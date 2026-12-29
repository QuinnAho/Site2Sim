"""the checks of lane 1c step 3 for the tree table: where the trees stand, how tall, how many, the
engine's csv, and that the seed alone decides the table.

a package without a trees block passes each with "no tree table" in its evidence.
"""

from __future__ import annotations

import csv
import io

import numpy as np
import shapely
from scipy import ndimage, spatial, stats

from site2sim.checks.registry import Outcome, no_result
from site2sim.frames.engine_coords import site_to_engine
from site2sim.process import crown_tuning as CT
from site2sim.process import moisture, species_landform, tree_crowns, tree_fill, tree_understory
from site2sim.process import nature_cliffs as NC
from site2sim.process import nature_tuning as NT
from site2sim.process import tree_tuning as TT
from site2sim.process import trunk_offset as TO
from site2sim.process import trunk_offset_tuning as OT
from site2sim.process import understory_tuning as UT
from site2sim.process.ribbons import polygon_mask
from site2sim.process.site_grid import site_grid
from site2sim.process.species import forest_group
from site2sim.process.trees import ORIGINS, RULE_NAMES, TREES_CSV, columns_for, tree_table
from site2sim.process.vector_grid import read_site_vector
from site2sim.validate import tuning as T
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

# no tree table: nothing was checked, so not a pass
NONE = no_result("no result: no tree table in this package, nothing to check")
TREES = "layers/trees.parquet"


def cells_of(pkg: SitePackage, east, north) -> tuple[np.ndarray, np.ndarray]:
    """the row and column of the cell each point stands on, clipped to the grid."""
    g = site_grid(pkg.request)
    tr = g.transform
    c = np.floor((np.asarray(east, dtype=np.float64) - tr.c) / tr.a).astype(np.int64)
    r = np.floor((np.asarray(north, dtype=np.float64) - tr.f) / tr.e).astype(np.int64)
    return np.clip(r, 0, g.rows - 1), np.clip(c, 0, g.cols - 1)


def building_polygons(pkg: SitePackage) -> list:
    """the package's building outlines (site metres), from its own vector files."""
    out = []
    for v in pkg.vectors:
        if v["id"] == "building":
            _, geoms, _ = read_site_vector(pkg.path(v["file"]))
            out += [p for p in geoms if p is not None and p.geom_type in ("Polygon", "MultiPolygon")]
    return out


def blocked_cells(pkg: SitePackage) -> np.ndarray:
    """what process kept placed trees off: ribbons, water and buildings, from the package's own files."""
    s = pkg.surfaces
    blocked = (s["asphalt"][0] > 0) | (s["gravel"][0] > 0) | (s["water_bed"][0] > 0)
    g = site_grid(pkg.request)
    polys = building_polygons(pkg)
    if polys:
        blocked |= polygon_mask(polys, (g.rows, g.cols), g.transform)
    return blocked


def layer(pkg: SitePackage, lid: str):
    return pkg.rasters[lid][0] if pkg.has_layer(lid) else None


def canopy_view(t: dict) -> dict:
    """the table's canopy rows only: the canopy checks leave the understory out (lane us)."""
    keep = t["origin"] != "understory"
    if keep.all():
        return t
    return {k: v[keep] for k, v in t.items()}


def canopy_trees(pkg: SitePackage) -> dict:
    return canopy_view(pkg.trees)


def understory_block(pkg: SitePackage) -> dict | None:
    return pkg.manifest["trees"].get("understory")


def trunk_offset_block(pkg: SitePackage) -> dict | None:
    return pkg.manifest["trees"].get("trunk_offset")


def crowns_used(pkg: SitePackage) -> bool:
    """the package's tree table came from the crown module, not the tops and the fill."""
    return pkg.manifest["trees"].get("module") == tree_crowns.NAME


def crowns_of(pkg: SitePackage) -> tree_crowns.Crowns:
    """the crowns the crown module gives from the package's own canopy and blocked cells."""
    return tree_crowns.delineate(layer(pkg, "canopy"), blocked_cells(pkg), pkg.request.pitch_m)


@REGISTRY.check(
    "trees.placement", "every tree is detected or filled, stands inside the site square on a cell with "
    "canopy, no two trees of any kind are closer than the smallest spacing, and the count is the listed one",
    stage="gating", threshold=TT.MIN_SPACING_M, unit="m",
)
def placement(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    problems = []
    origins = ORIGINS if understory_block(pkg) else ORIGINS[:2]
    bad = sorted({str(o) for o in pkg.trees["origin"]} - set(origins))
    if bad:
        problems.append(f"origin values {bad[:3]} are not one of {list(origins)}")
    n_under = int((pkg.trees["origin"] == "understory").sum())
    t = canopy_trees(pkg)
    half, (ce, cn) = pkg.request.site_half_m, pkg.request.centre_m
    out = int(((np.abs(t["east_m"] - ce) > half) | (np.abs(t["north_m"] - cn) > half)).sum())
    if out:
        problems.append(f"{out} trees stand outside the site square")
    r, c = cells_of(pkg, t["east_m"], t["north_m"])
    low = int((layer(pkg, "canopy")[r, c] < TT.MIN_TREE_M).sum())
    if low:
        problems.append(f"{low} trees stand on cells with less than {TT.MIN_TREE_M} m of canopy")
    xy = np.column_stack([t["east_m"], t["north_m"]])
    closest = float(spatial.cKDTree(xy).query(xy, k=2)[0][:, 1].min()) if len(xy) > 1 else None
    if closest is not None and closest < TT.MIN_SPACING_M:
        problems.append(f"two trees stand {closest:.3f} m apart, under {TT.MIN_SPACING_M} m")
    if len(xy) + n_under != pkg.manifest["trees"]["count"]:
        problems.append(f"{len(xy) + n_under} trees, site.json lists {pkg.manifest['trees']['count']}")
    ok = f"{len(xy)} trees, closest pair {closest if closest is None else round(closest, 3)} m"
    return Outcome(not problems, closest, _first(problems, ok), TREES)


@REGISTRY.check(
    "trees.heights",
    "a detected tree is the canopy's height at its cell, a filled one is at most that and at "
    "least the allowed drop below it, and the ground under every tree is the height layer's",
    stage="gating", threshold=T.TREE_HEIGHT_TOL_M, unit="m",
)
def heights(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = canopy_trees(pkg)
    r, c = cells_of(pkg, t["east_m"], t["north_m"])
    can = layer(pkg, "canopy")[r, c].astype(np.float64)
    h = t["height_m"]
    det = t["origin"] == "detected"
    tol = T.TREE_HEIGHT_TOL_M
    problems = []
    worst = float(np.max(np.abs(h[det] - can[det]), initial=0.0))
    if worst > tol:
        problems.append(f"a detected tree is {worst:.3f} m off the canopy under it")
    lo = can * (1 - TT.FILL_HEIGHT_DROP_MAX) - tol
    n_bad = int(((h > can + tol) | (h < lo))[~det].sum())
    if n_bad:
        problems.append(f"{n_bad} filled trees are taller than the canopy or lower than the allowed drop")
    g_off = float(np.max(np.abs(t["ground_m"] - pkg.height()[r, c]), initial=0.0))
    if g_off > tol:
        problems.append(f"the ground under a tree is {g_off:.3f} m off the height layer")
    ok = f"detected within {worst:.4f} m of the canopy"
    return Outcome(not problems, worst, _first(problems, ok), TREES)


@REGISTRY.check(
    "trees.filled_clear", "no filled tree (with the crown module, no tree in leftover canopy) stands on a "
    "road or track ribbon, a car park, water or a building",
    stage="gating", threshold=0, unit="trees",
)
def filled_clear(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    t = canopy_trees(pkg)
    if crowns_used(pkg):
        # the crown module puts trees on ribbons only where the canopy map shows a top: any other tree on a
        # blocked cell is a leftover tree that ignored the mask
        cr = crowns_of(pkg)
        r, c = cells_of(pkg, t["east_m"], t["north_m"])
        cell = r * layer(pkg, "canopy").shape[1] + c
        placed = ~np.isin(cell, cr.tops[~cr.gap])
        on = int((blocked_cells(pkg)[r, c] & placed).sum())
        note = f"{on} of {int(placed.sum())} leftover-canopy trees on a ribbon, water or a building"
        return Outcome(on == 0, on, note)
    filled = t["origin"] == "filled"
    r, c = cells_of(pkg, t["east_m"][filled], t["north_m"][filled])
    on = int(blocked_cells(pkg)[r, c].sum())
    return Outcome(on == 0, on, f"{on} of {int(filled.sum())} filled trees on a ribbon, water or a building")


@REGISTRY.check(
    "trees.density", "the stand's tree count is the target density per forest group times its canopy area, "
    "or the detected count where that is more, within 5 percent. with the crown module, the number of crowns "
    "the canopy gives, within 5 percent",
    stage="gating", threshold=T.TREE_DENSITY_TOL, unit="share",
)
def density(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = canopy_trees(pkg)
    if crowns_used(pkg):
        canopy = layer(pkg, "canopy")
        ha =float((canopy >= TT.MIN_TREE_M).sum()) * pkg.request.pitch_m**2 / 10_000
        want = len(crowns_of(pkg).tops)
        dropped = int(pkg.manifest["trees"].get("nature", {}).get("dropped", 0))
        got = len(t["origin"]) + dropped
        off = abs(got - want) / max(want, 1)
        note = (f"{got} trees ({dropped} of them dropped by the cliff rules) for {want} crowns on "
                f"{ha:.1f} ha of canopy ({got / max(ha, 1e-9):.0f} per ha)")
        return Outcome(off <= T.TREE_DENSITY_TOL, off, note)
    canopy = layer(pkg, "canopy")
    ft = layer(pkg, "forest_type")
    group = forest_group(ft if ft is not None else np.zeros(canopy.shape, np.int64), layer(pkg, "biome"))
    r, c = cells_of(pkg, t["east_m"], t["north_m"])
    det_idx = (r * canopy.shape[1] + c)[t["origin"] == "detected"]
    q = tree_fill.quotas(group, canopy >= TT.MIN_TREE_M, det_idx, pkg.request.pitch_m)
    want = sum(max(v["target"], v["detected"]) for v in q.values())
    ha = sum(v["canopy_ha"] for v in q.values())
    # the fill is judged before the cliff rules drop filled trees off faces. trees.cliffs holds the drop count
    # to the table rebuilt with the rules off
    dropped = int(pkg.manifest["trees"].get("nature", {}).get("dropped", 0))
    got = len(t["origin"]) + dropped
    off = abs(got - want) / max(want, 1)
    note = (f"{got} trees ({dropped} of them dropped by the cliff rules) for {want} wanted on {ha:.1f} ha of "
            f"canopy ({got / max(ha, 1e-9):.0f} per ha)")
    return Outcome(off <= T.TREE_DENSITY_TOL, off, note)


@REGISTRY.check(
    "unreal.trees_csv",
    "unreal/trees.csv is the tree table in engine units (X east, Y south, Z up, cm), z the "
    "ground under each tree, with its origin and species",
    stage="gating", threshold=T.TREE_CSV_TOL_CM, unit="cm",
)
def trees_csv(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = pkg.trees
    rows = list(csv.reader(io.StringIO(pkg.path(TREES_CSV).read_text(encoding="utf-8"))))
    # a package before build.json 0.6.0 has the eight old columns, and unreal.trees gives no result
    want_cols = columns_for(pkg.build)
    if not rows or tuple(rows[0]) != want_cols:
        return Outcome(False, None, f"the header is {rows[0] if rows else None}, want {list(want_cols)}")
    body = rows[1:]
    if len(body) != len(t["origin"]):
        return Outcome(False, None, f"{len(body)} rows, the table has {len(t['origin'])}", TREES_CSV)
    x, y, z = site_to_engine(t["east_m"], t["north_m"], t["ground_m"])
    want = np.column_stack([x, y, z, t["height_m"] * 100, t["crown_radius_m"] * 100])
    got = np.array([[float(v) for v in row[2:7]] for row in body]) if body else np.zeros((0, 5))
    worst = float(np.max(np.abs(got - want), initial=0.0))
    problems = []
    if worst > T.TREE_CSV_TOL_CM:
        problems.append(f"a csv number is {worst:.2f} cm off the table in engine units")
    text = [(row[1], row[7]) for row in body]
    if text != list(zip(t["origin"].tolist(), t["species"].tolist(), strict=True)):
        problems.append("the origin or species column differs from the table")
    return Outcome(not problems, worst, _first(problems, f"{len(body)} rows match"), TREES_CSV)


def stream_cells(pkg: SitePackage) -> np.ndarray:
    """the cells within the stream buffer of a mapped flowline, from the package's own file."""
    g = site_grid(pkg.request)
    v = next((x for x in pkg.vectors if x["id"] == "flowlines"), None)
    lines = read_site_vector(pkg.path(v["file"]))[1] if v else []
    return species_landform.stream_mask(lines, (g.rows, g.cols), g.transform)


def rebuild(pkg: SitePackage, seed: int, **over):
    """the tree table the rules give from the package's layers. rule n2 runs when the package says it did."""
    on = "species" in pkg.manifest["trees"].get("nature", {})
    args = (layer(pkg, "canopy"), pkg.height(), layer(pkg, "forest_type"), layer(pkg, "biome"),
            blocked_cells(pkg), site_grid(pkg.request))
    u, o = understory_block(pkg), trunk_offset_block(pkg)
    kw = {"moisture_layer": layer(pkg, "moisture"), "streams": stream_cells(pkg) if on else None,
          "species_rule": on, "crowns": crowns_used(pkg), "understory": u is not None,
          "understory_scale": u["density_scale"] if u else None, "trunk_offset": o is not None,
          "trunk_direction": o["direction"] if o else None, **over}
    return tree_table(*args, seed, **kw)


@REGISTRY.check(
    "trees.seeded", "the table is what the tree rules give from the package's layers and the request's seed, "
    "and another seed moves only the filled trees and the species",
    stage="gating", threshold=0, unit="rows",
)
def seeded(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    t = pkg.trees
    seed = pkg.request.seed
    a = rebuild(pkg, seed)
    problems = []
    same = (len(a) == len(t["origin"])
            and np.array_equal(a.east, t["east_m"]) and np.array_equal(a.north, t["north_m"])
            and np.array_equal(a.height, t["height_m"]) and np.array_equal(a.crown, t["crown_radius_m"])
            and [TT.SPECIES[s] for s in a.species] == t["species"].tolist()
            and [ORIGINS[o] for o in a.origin] == t["origin"].tolist())
    if not same:
        problems.append(f"the rules give {len(a)} trees with seed {seed}, and they differ from the table's "
                        f"{len(t['origin'])}")
    b = rebuild(pkg, seed + 1)
    da, db = a.origin == 0, b.origin == 0
    if not (np.array_equal(a.cell[da], b.cell[db]) and np.array_equal(a.crown[da], b.crown[db])):
        problems.append(f"seed {seed + 1} moves the detected trees")
    # the crown module's leftover trees come from the canopy, not the seed, so they stay where they are
    if (~da).any() and not crowns_used(pkg) and np.array_equal(a.cell[~da][:100], b.cell[~db][:100]):
        problems.append(f"seed {seed + 1} leaves the filled trees where they were")
    changed = 1.0 - float(np.mean(a.species[da] == b.species[db])) if da.any() else 0.0
    measured = {"rows": len(a), "seed": seed, "detected_species_changed_by_next_seed": round(changed, 4)}
    note = (f"{len(a)} trees rebuilt with seed {seed}. with seed {seed + 1} the detected stay and "
            f"{changed * 100:.0f}% of their species change")
    return Outcome(not problems, measured, _first(problems, note), TREES)


def crown_problems(height: np.ndarray, radius: np.ndarray, cover: float) -> tuple[list[str], dict]:
    """pure: what is wrong with a crown table. height and radius per tree in metres, cover the share of
    canopy cells inside a crown."""
    problems = []
    cap = tree_crowns.cap_radius(height)
    over = int((radius > cap + CT.RADIUS_TOL_M).sum())
    if over:
        problems.append(f"{over} crowns are wider than their cap, min({CT.CAP_RADIUS_PER_HEIGHT} x height, "
                        f"{TT.CROWN_MAX_M} m)")
    wh = 2 * radius / np.maximum(height, 1e-9)
    lo, hi = CT.WIDTH_PER_HEIGHT_BAND
    out = int(((wh < lo) | (wh > hi + CT.RADIUS_TOL_M)).sum())
    if out:
        problems.append(f"{out} crowns have a width over height outside {lo} to {hi}")
    if cover < CT.COVER_MIN:
        problems.append(f"the crowns cover {cover * 100:.1f}% of the canopy cells, under "
                        f"{CT.COVER_MIN * 100:g}%")

    def pct(a):
        return [round(float(v), 3) for v in np.percentile(a, [10, 50, 90])] if len(a) else None
    return problems, {"cover": round(cover, 4), "radius_p10_p50_p90_m": pct(radius),
                      "width_per_height_p10_p50_p90": pct(wh), "over_cap": over, "outside_band": out}


@REGISTRY.check(
    "trees.crowns", "the crown module: the crowns rebuilt from the package's canopy cover at least the cover "
    "floor of the canopy cells, every tree's crown radius is inside its cap and its width over height inside "
    "the band, and the table's crown discs' cover is reported",
    stage="gating", threshold=CT.COVER_MIN, unit="share",
)
def crowns(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    if not crowns_used(pkg):
        return no_result("no result: the tops and the fill made this tree table, not the crown module")
    t = canopy_trees(pkg)
    canopy = layer(pkg, "canopy")
    cr = crowns_of(pkg)
    ok = canopy >= TT.MIN_TREE_M
    cover = float((cr.labels > 0).sum() / max(int(ok.sum()), 1))
    problems, m = crown_problems(np.asarray(t["height_m"], np.float64), np.asarray(t["crown_radius_m"],
                                 np.float64), cover)
    m["disc_cover"] = round(disc_cover(t["east_m"], t["north_m"], t["crown_radius_m"], ok, pkg), 4)
    ha = float(ok.sum()) * pkg.request.pitch_m**2 / 10_000
    m["per_ha"] = round(len(t["origin"]) / max(ha, 1e-9), 1)
    note = (f"{len(t['origin'])} crowns, {m['per_ha']} per ha, segments cover {cover * 100:.1f}% and discs "
            f"{m['disc_cover'] * 100:.1f}% of the canopy cells, radius p10 p50 p90 "
            f"{m['radius_p10_p50_p90_m']} m")
    return Outcome(not problems, cover, _first(problems, note), TREES)


def disc_cover(east, north, radius, canopy_ok: np.ndarray, pkg: SitePackage) -> float:
    """the share of canopy cells whose centre is inside some tree's crown disc."""
    tr = site_grid(pkg.request).transform
    return disc_cover_grid(np.asarray(east, np.float64), np.asarray(north, np.float64),
                           np.asarray(radius, np.float64), canopy_ok, tr)


def disc_cover_grid(east, north, radius, canopy_ok: np.ndarray, tr) -> float:
    """pure: as disc_cover, on a grid of north-up transform tr."""
    rows, cols = canopy_ok.shape
    pitch = abs(tr.a)
    c0 = np.floor((east - tr.c) / tr.a).astype(np.int64)
    r0 = np.floor((north - tr.f) / tr.e).astype(np.int64)
    inside = np.zeros(canopy_ok.shape, bool)
    k_of = np.ceil(radius / pitch).astype(np.int64)
    for k in np.unique(k_of):
        sel = np.flatnonzero(k_of == k)
        dy, dx = (v.ravel() for v in np.mgrid[-k : k + 1, -k : k + 1])
        rr, cc = r0[sel, None] + dy, c0[sel, None] + dx
        ce = tr.c + (cc + 0.5) * tr.a
        cn = tr.f + (rr + 0.5) * tr.e
        hit = (np.hypot(ce - east[sel, None], cn - north[sel, None]) <= radius[sel, None]) & (
            (rr >= 0) & (rr < rows) & (cc >= 0) & (cc < cols))
        inside[rr[hit], cc[hit]] = True
    return float(inside[canopy_ok].mean()) if canopy_ok.any() else 0.0


@REGISTRY.check(
    "trees.stand", "detected and filled counts, density per hectare of canopy, the detected share and the "
    "height distributions against the canopy layer's, for a person to judge",
    stage="measured", unit="trees",
)
def stand(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = canopy_trees(pkg)
    canopy = layer(pkg, "canopy")
    ha = float((canopy >= TT.MIN_TREE_M).sum()) * pkg.request.pitch_m**2 / 10_000
    det = t["origin"] == "detected"

    def pct(a):
        return [round(float(v), 2) for v in np.percentile(a, [10, 50, 90])] if len(a) else None
    m = {
        "detected": int(det.sum()), "filled": int((~det).sum()), "total": int(len(det)),
        "canopy_ha": round(ha, 2), "detected_per_ha": round(float(det.sum()) / max(ha, 1e-9), 1),
        "total_per_ha": round(len(det) / max(ha, 1e-9), 1),
        "detected_share": round(float(det.mean()), 4) if len(det) else None,
        "height_p10_p50_p90_m": {"detected": pct(t["height_m"][det]), "filled": pct(t["height_m"][~det]),
                                 "canopy_cells": pct(canopy[canopy >= TT.MIN_TREE_M])},
        "tallest_m": float(t["height_m"].max()) if len(det) else None,
        "canopy_max_m": float(canopy.max()),
    }
    note = (f"{m['detected']} detected ({m['detected_per_ha']}/ha) and {m['filled']} filled, "
            f"{m['total_per_ha']}/ha on {m['canopy_ha']} ha of canopy, tallest {m['tallest_m']} m "
            f"of {m['canopy_max_m']} m")
    return Outcome(True, m, note, TREES)


def cliff_problems(t: dict, scale: np.ndarray, slope: np.ndarray, tr, off_top: np.ndarray, off_count: int,
                   block: dict) -> tuple[list[str], dict]:
    """pure: what is wrong between a tree table, the cliff rules and the manifest's counts. off_top is the
    detected crown tops of the table with the rules off, off_count its length."""
    problems = []
    rule = t["rule"]
    bad = sorted({str(r) for r in rule} - set(RULE_NAMES))
    if bad:
        problems.append(f"rule values {bad[:3]} are not one of {list(RULE_NAMES)}")
    det = t["origin"] == "detected"
    moved, unmoved = rule == "n1_moved", rule == "n1_unmoved"
    # the trunk offset's rows (lane tp) have a check of their own, trees.trunk_offset
    offset = np.isin(rule, TO.RULES)
    te, tn = t["trunk_east_m"], t["trunk_north_m"]
    radius = TT.TRUNK_RADIUS_M * scale
    steep = NC.footprint_slope(slope, tr, te, tn, radius) if len(te) else np.zeros(0)
    n = int((steep[moved] > NT.STABLE_SLOPE_MAX_DEG).sum())
    if n:
        problems.append(f"{n} moved trunks stand on ground over {NT.STABLE_SLOPE_MAX_DEG:g} degrees")
    n = int((steep[~det] > NT.FACE_SLOPE_MAX_DEG).sum())
    if n:
        problems.append(f"{n} filled trees stand on a face over {NT.FACE_SLOPE_MAX_DEG:g} degrees")
    top = np.column_stack([t["east_m"], t["north_m"]])[det]
    if top.shape != off_top.shape or not np.array_equal(top, off_top):
        problems.append("a detected crown top is not where the table with the rules off has it")
    lean, _ = NC.lean_of(te, tn, t["east_m"], t["north_m"], t["height_m"])
    worst = float(np.max(np.abs(lean - t["lean_deg"]), initial=0.0))
    if worst > NT.LEAN_TOL_DEG:
        problems.append(f"a lean is {worst:.4f} degrees off atan(move / height)")
    n = int((t["lean_deg"] > NT.LEAN_MAX_DEG + NT.LEAN_TOL_DEG).sum()
            + (t["lean_deg"][~det & ~offset] > 0).sum())
    if n:
        problems.append(f"{n} trees lean past {NT.LEAN_MAX_DEG:g} degrees, or are filled and lean")
    n = int((unmoved & ~det).sum())
    if n:
        problems.append(f"{n} filled trees are marked unmoved, but a filled one with no ground is dropped")
    n = int((unmoved & ~(steep > NT.STABLE_SLOPE_MAX_DEG)).sum())
    if n:
        problems.append(f"{n} trees are marked unmoved on ground at or under {NT.STABLE_SLOPE_MAX_DEG:g} deg")
    still = ~moved & ~offset & ((np.abs(te - t["east_m"]) > 0) | (np.abs(tn - t["north_m"]) > 0))
    if still.any():
        problems.append(f"{int(still.sum())} trunks are off their crown top with no move recorded")
    xy = np.column_stack([te, tn])[~offset]
    closest = float(spatial.cKDTree(xy).query(xy, k=2)[0][:, 1].min()) if len(xy) > 1 else None
    if closest is not None and closest < TT.MIN_SPACING_M - NT.SPACING_TOL_M:
        problems.append(f"two trunks stand {closest:.3f} m apart, under {TT.MIN_SPACING_M} m")
    got = {"moved": int(moved.sum()), "unmoved": int(unmoved.sum()), "dropped": off_count - len(rule),
           "largest_lean_deg": float(t["lean_deg"][det & moved].max(initial=0.0))}
    for k, v in got.items():
        if not np.isclose(block.get(k, np.nan), v, rtol=0, atol=1e-9):
            problems.append(f"the table gives {k} {v}, site.json lists {block.get(k)}")
    detected_move = float(np.hypot(te - t["east_m"], tn - t["north_m"])[~offset].max(initial=0.0))
    if not detected_move <= block.get("largest_move_m", -1) <= TT.CROWN_MAX_M:
        problems.append(f"site.json's largest move {block.get('largest_move_m')} m is not between the "
                        f"largest lean's {detected_move:.3f} m and the largest crown, {TT.CROWN_MAX_M} m")
    return problems, {**got, "worst_lean_off_deg": worst, "closest_trunks_m": closest}


@REGISTRY.check(
    "trees.cliffs", "the cliff rules n1 and n5: every moved trunk stands on ground at or under 45 degrees, "
    "every detected crown top is where the rules-off table has it, each lean is atan(move / height), no "
    "filled tree stands over 60 degrees, trunks keep the spacing and site.json's counts match",
    stage="gating", threshold=NT.LEAN_TOL_DEG, unit="deg",
)
def cliffs(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    block = pkg.manifest["trees"].get("nature")
    t = pkg.trees
    head, body = _csv_rows(pkg)
    if block is None or "rule" not in t or "scale" not in head:
        return no_result("no result: a tree table from before the cliff rules, nothing to check")
    if not block.get("on", True):
        return no_result("no result: the cliff rules were off for this package")
    if not pkg.has_layer("slope"):
        return no_result("no result: no slope layer to judge the trunks on")
    if len(body) != len(t["origin"]):
        return Outcome(False, None, f"{len(body)} csv rows, the table has {len(t['origin'])}", TREES_CSV)
    # the cliff rules skip the understory, so it is judged without it
    keep = t["origin"] != "understory"
    t = canopy_view(t)
    scale = np.array([float(r[head.index("scale")]) for r, k in zip(body, keep, strict=True) if k])
    args = (layer(pkg, "canopy"), pkg.height(), layer(pkg, "forest_type"), layer(pkg, "biome"),
            blocked_cells(pkg), site_grid(pkg.request))
    off = tree_table(*args, pkg.request.seed, nature=False, species_rule=False, crowns=crowns_used(pkg),
                     understory=False, trunk_offset=False)
    off_top = np.column_stack([off.east, off.north])[off.origin == 0]
    problems, m = cliff_problems(t, scale, layer(pkg, "slope"), site_grid(pkg.request).transform, off_top,
                                 len(off), block)
    note = (f"{m['moved']} moved, {m['unmoved']} unmoved, {m['dropped']} dropped, largest lean "
            f"{m['largest_lean_deg']:.2f} degrees, leans within {m['worst_lean_off_deg']:.5f} degrees")
    return Outcome(not problems, m, _first(problems, note), TREES)


def trunk_offset_problems(t: dict, off_east, off_north, blocked: np.ndarray, tr, block: dict
                          ) -> tuple[list[str], dict]:
    """pure: what is wrong with the trunk offset's rows (lane tp) of a canopy table t (dict of columns), with
    off_* the crown spots of the same table with the rule off, blocked the blocked cells of north-up grid tr
    and block site.json's counts. a moved row keeps its crown spot, its base stands on a free cell inside its
    crown radius, its lean is atan(offset / height) and at most the cap, no two bases are under the floor
    where one was moved, and the mean offset is the rule's to a share."""
    problems = []
    e, n = np.asarray(t["east_m"], np.float64), np.asarray(t["north_m"], np.float64)
    te, tn = np.asarray(t["trunk_east_m"], np.float64), np.asarray(t["trunk_north_m"], np.float64)
    mine = np.isin(t["rule"], TO.RULES)
    if e.shape != np.shape(off_east) or not (np.array_equal(e, off_east) and np.array_equal(n, off_north)):
        problems.append("a crown spot is not where the table with the trunk offset off has it")
    move = np.hypot(te - e, tn - n)
    r, c = NC.cell_of(tr, blocked.shape, te, tn)
    on = int(blocked[r, c][mine].sum())
    if on:
        problems.append(f"{on} offset trunks stand on a ribbon, water or a building")
    over = int((move[mine] > np.asarray(t["crown_radius_m"])[mine] + OT.CHECK_DIST_TOL_M).sum())
    if over:
        problems.append(f"{over} trunks stand further off their crown spot than its crown radius")
    lean, _ = NC.lean_of(te, tn, e, n, t["height_m"])
    worst = float(np.max(np.abs(lean - t["lean_deg"])[mine], initial=0.0))
    if worst > NT.LEAN_TOL_DEG:
        problems.append(f"an offset tree's lean is {worst:.4f} degrees off atan(offset / height)")
    steep = int((np.asarray(t["lean_deg"])[mine] > NT.LEAN_MAX_DEG + NT.LEAN_TOL_DEG).sum())
    if steep:
        problems.append(f"{steep} offset trees lean past {NT.LEAN_MAX_DEG:g} degrees")
    closest = None
    if len(te) > 1:
        xy = np.column_stack([te, tn])
        d, j = spatial.cKDTree(xy).query(xy, k=2)
        pair = mine | mine[j[:, 1]]
        closest = float(d[pair, 1].min()) if pair.any() else None
    if closest is not None and closest < OT.FLOOR_M - NT.SPACING_TOL_M:
        problems.append(f"two trunk bases stand {closest:.3f} m apart, one of them offset, under "
                        f"{OT.FLOOR_M} m")
    mean = float(move[mine].mean()) if mine.any() else None
    if mean is None:
        problems.append("the trunk offset moved no tree")
    elif abs(mean - OT.OFFSET_MEAN_M) > OT.CHECK_MEAN_TOL * OT.OFFSET_MEAN_M:
        problems.append(f"the mean offset is {mean:.3f} m, over {OT.CHECK_MEAN_TOL * 100:g}% off "
                        f"{OT.OFFSET_MEAN_M} m")
    got = {"offset": int((t["rule"] == TO.RULES[0]).sum()), "off_road": int((t["rule"] == TO.RULES[1]).sum())}
    for k, v in got.items():
        if block.get(k) != v:
            problems.append(f"the table gives {k} {v}, site.json lists {block.get(k)}")
    return problems, {**got, "mean_offset_m": mean, "largest_offset_m": float(move[mine].max(initial=0.0)),
                      "closest_base_m": closest, "worst_lean_off_deg": worst}


@REGISTRY.check(
    "trees.trunk_offset", "lane tp: every offset tree keeps its crown spot, its base stands on a free cell "
    "inside its crown radius, its lean is atan(offset / height) and at most 25 degrees, no two bases are "
    "under 1.0 m where one was offset, the mean offset is 1.05 m within 20 percent and site.json's counts "
    "match",
    stage="gating", threshold=OT.FLOOR_M, unit="m",
)
def trunk_offset(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    block = trunk_offset_block(pkg)
    if block is None:
        return no_result("no result: the trunk offset was off for this package, nothing to check")
    t = canopy_trees(pkg)
    off = rebuild(pkg, pkg.request.seed, trunk_offset=False, understory=False)
    problems, m = trunk_offset_problems(t, off.east, off.north, blocked_cells(pkg),
                                        site_grid(pkg.request).transform, block)
    note = (f"{m['offset']} offset and {m['off_road']} off road, mean offset {m['mean_offset_m']} m, largest "
            f"{m['largest_offset_m']:.3f} m, closest base pair {m['closest_base_m']} m")
    return Outcome(not problems, m["closest_base_m"], _first(problems, note), TREES)


def understory_problems(east, north, height, canopy: np.ndarray, blocked: np.ndarray, tr, trunk_e, trunk_n,
                        trunk_r, target: int, no_variant: int, min_h: float, slope: np.ndarray | None = None,
                        buildings: list | None = None) -> tuple[list[str], dict]:
    """pure: what is wrong with the understory's stems (site metres) on a canopy grid of north-up transform
    tr. the count with the stems dropped for want of a variant is the target within a share, no stem stands
    off forest ground (so none on a blocked cell), two stems keep the spacing, each is between the floor
    height and the cap over its point, and none is too near a canopy trunk."""
    east, north, height = (np.asarray(a, np.float64) for a in (east, north, height))
    pitch = abs(tr.a)
    rows, cols = canopy.shape
    r = np.clip(np.floor((north - tr.f) / tr.e).astype(np.int64), 0, rows - 1)
    c = np.clip(np.floor((east - tr.c) / tr.a).astype(np.int64), 0, cols - 1)
    problems = []
    got = len(east) + int(no_variant)
    off = abs(got - target) / max(target, 1)
    if off > UT.CHECK_COUNT_TOL:
        problems.append(f"{len(east)} stems and {no_variant} dropped for no variant are {off * 100:.1f}% off "
                        f"the target {target}, over {UT.CHECK_COUNT_TOL * 100:g}%")
    margin = int(round(UT.BLOCKED_MARGIN_M / pitch))
    shut = (ndimage.binary_dilation(blocked, structure=np.ones((3, 3), bool), iterations=margin)
            if margin > 0 else blocked)
    n = int(shut[r, c].sum())
    if n:
        problems.append(f"{n} stems stand on a blocked cell or within {UT.BLOCKED_MARGIN_M:g} m of one")
    if buildings:
        inside = np.zeros(len(east), bool)
        for poly in buildings:
            inside |= shapely.contains_xy(poly, east, north)
        if inside.any():
            problems.append(f"{int(inside.sum())} stems stand inside a building outline")
    if slope is not None:
        n = int((NC.footprint_slope(slope, tr, east, north, 0.0) > NT.STABLE_SLOPE_MAX_DEG).sum())
        if n:
            problems.append(f"{n} stems stand on ground over {NT.STABLE_SLOPE_MAX_DEG:g} degrees")
    n = int((~tree_understory.forest_ground(canopy, blocked, pitch, slope)[r, c]).sum())
    if n:
        problems.append(f"{n} stems stand off forest ground or on a blocked cell")
    nn = spatial.cKDTree(np.column_stack([east, north])).query(np.column_stack([east, north]), k=2)[0][:, 1] \
        if len(east) > 1 else np.zeros(0)
    if len(nn) and nn.min() < UT.SPACING_M * (1 - 1e-9):
        problems.append(f"two stems stand {nn.min():.3f} m apart, under {UT.SPACING_M} m")
    cap = tree_understory.height_cap(canopy, pitch)[r, c]
    n = int(((height > cap + UT.CHECK_HEIGHT_TOL_M) | (height < min_h - UT.CHECK_HEIGHT_TOL_M)).sum())
    if n:
        problems.append(f"{n} stems are over {UT.HEIGHT_CAP_SHARE} of the canopy over them or under "
                        f"{min_h} m")
    n = int((~tree_understory.trunk_clear(east, north, trunk_e, trunk_n, trunk_r)).sum())
    if n:
        problems.append(f"{n} stems stand within {UT.TRUNK_CLEAR_SHARE} crown radii of a canopy trunk")

    def pct(a, p):
        return [round(float(v), 3) for v in np.percentile(a, p)] if len(a) else None
    return problems, {"stems": len(east), "no_variant": int(no_variant), "target": int(target),
                      "count_off": round(off, 4),
                      "nn_mean_m": round(float(nn.mean()), 3) if len(nn) else None,
                      "nn_min_m": round(float(nn.min()), 3) if len(nn) else None,
                      "height_p5_p50_p95_m": pct(height, [5, 50, 95])}


@REGISTRY.check(
    "trees.understory", "lane us: the understory's stems with those dropped for no variant are the stand "
    "table's target within 5 percent, none stands off forest ground, on a blocked cell or within 1 m of one, "
    "inside a building outline or on ground over 45 degrees, two keep 1.0 m apart, each is between the floor "
    "height and 0.7 of the highest canopy in a 5 m disk, and none is near a canopy trunk",
    stage="gating", threshold=UT.CHECK_COUNT_TOL, unit="share",
)
def understory(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    block = understory_block(pkg)
    if block is None:
        return no_result("no result: the understory was off for this package, nothing to check")
    t = pkg.trees
    u = t["origin"] == "understory"
    canopy, g = layer(pkg, "canopy"), site_grid(pkg.request)
    blocked = blocked_cells(pkg)
    ft = layer(pkg, "forest_type")
    group = forest_group(ft if ft is not None else np.zeros(canopy.shape, np.int64), layer(pkg, "biome"))
    slope = layer(pkg, "slope")
    forest = tree_understory.forest_ground(canopy, blocked, pkg.request.pitch_m, slope)
    target = sum(tree_understory.targets(forest, group, pkg.request.pitch_m, tree_understory.stand_table(),
                                         block["density_scale"], block["min_height_m"]).values())
    c = ~u
    problems, m = understory_problems(t["east_m"][u], t["north_m"][u], t["height_m"][u], canopy, blocked,
                                      g.transform, t["trunk_east_m"][c], t["trunk_north_m"][c],
                                      t["crown_radius_m"][c], target, block["no_variant"],
                                      block["min_height_m"], slope, building_polygons(pkg))
    ha = float(forest.sum()) * pkg.request.pitch_m**2 / 10_000
    m["per_ha"] = round(m["stems"] / max(ha, 1e-9), 1)
    note = (f"{m['stems']} stems ({m['per_ha']} per ha of {ha:.1f} ha forest ground) and {m['no_variant']} "
            f"with no variant for a target of {target}, nearest neighbour mean {m['nn_mean_m']} m, height p5 "
            f"p50 p95 {m['height_p5_p50_p95_m']} m")
    return Outcome(not problems, m["count_off"], _first(problems, note), TREES)


def _csv_rows(pkg: SitePackage) -> tuple[list[str], list[list[str]]]:
    rows = list(csv.reader(io.StringIO(pkg.path(TREES_CSV).read_text(encoding="utf-8"))))
    return (rows[0], rows[1:]) if rows else ([], [])


def species_problems(t: dict, off: dict, imi: np.ndarray, ridge: np.ndarray, stream: np.ndarray,
                     table: dict | None = None) -> tuple[list[str], dict]:
    """pure: what is wrong between a tree table with rule n2 on (t) and the same table with it off (off).
    both are dicts of columns (east_m, north_m, height_m, crown_radius_m, origin, species, forest_group).
    imi, ridge and stream are per tree of t. table is nature_tuning.N2_SPECIES."""
    table = NT.N2_SPECIES if table is None else table
    problems, m = [], {}
    same = len(t["species"]) == len(off["species"]) and all(
        np.array_equal(t[c], off[c]) for c in ("east_m", "north_m", "height_m", "crown_radius_m", "origin"))
    if not same:
        problems.append("a measured column (position, height, crown, origin) differs from the table with "
                        "rule n2 off")
        return problems, m
    group, sp, drawn = np.asarray(t["forest_group"]), np.asarray(t["species"]), np.asarray(off["species"])
    moved = {}
    for g in np.unique(group):
        a, b = sp[group == g], drawn[group == g]
        if {k: int((a == k).sum()) for k in np.unique(a)} != {k: int((b == k).sum()) for k in np.unique(b)}:
            moved[int(g)] = True
    if moved:
        problems.append(f"species counts differ from picker 1's in groups {sorted(moved)}")
    rho = {}
    for g in np.unique(group):
        sel = (group == g) & np.array([table.get(x, {}).get("optimum_imi") is not None for x in sp])
        opt = np.array([table[x]["optimum_imi"] for x in sp[sel]], dtype=np.float64)
        if len(np.unique(opt)) >= 2 and len(np.unique(imi[sel])) >= 2:
            rho[int(g)] = float(stats.spearmanr(imi[sel], opt)[0])
    m["spearman"] = {str(k): round(v, 4) for k, v in rho.items()}
    low = {k: round(v, 3) for k, v in rho.items() if v < NT.N2_SPEARMAN_FLOOR}
    if low:
        problems.append(f"rank agreement under {NT.N2_SPEARMAN_FLOOR} in groups {low}")
    oak_groups = [g for g, mix in TT.MIX.items() if "oak" in mix]
    inb = np.isin(group, oak_groups)
    cls = np.digitize(imi, NT.N2_CLASS_BREAKS[:2])
    share = [float((sp[inb & (cls == c)] == "oak").mean()) if (inb & (cls == c)).any() else None
             for c in range(3)]
    m["oak_share_xeric_intermediate_mesic"] = [None if v is None else round(v, 4) for v in share]
    if None in share:
        problems.append("a moisture class holds no tree of an oak group")
    elif not share[0] > share[1] > share[2] or (share[0] - share[2]) * 100 < NT.N2_OAK_GAP_POINTS:
        problems.append(f"oak share {[round(v * 100) for v in share]} percent does not fall xeric to mesic "
                        f"by {NT.N2_OAK_GAP_POINTS:g} points")
    hem = sp == "hemlock"
    if hem.any():
        m["hemlock_on_ridge"] = round(float(ridge[hem].mean()), 4)
        if m["hemlock_on_ridge"] > NT.N2_HEMLOCK_RIDGE_MAX:
            problems.append(f"{m['hemlock_on_ridge'] * 100:.1f}% of hemlock is on a ridge, over "
                            f"{NT.N2_HEMLOCK_RIDGE_MAX * 100:g}%")
    syc = sp == "sycamore"
    if syc.any():
        m["sycamore_in_buffer"] = round(float(stream[syc].mean()), 4)
        if m["sycamore_in_buffer"] < NT.N2_SYCAMORE_STREAM_MIN:
            problems.append(f"{m['sycamore_in_buffer'] * 100:.1f}% of sycamore is in the stream buffer, "
                            f"under {NT.N2_SYCAMORE_STREAM_MIN * 100:g}%")
    return problems, m


@REGISTRY.check(
    "trees.species", "rule n2: the measured columns equal the table with the rule off, every group keeps "
    "its species counts, each group's species follow the moisture index (spearman over the floor), oak falls "
    "from xeric to mesic, hemlock stays off ridges and sycamore stays by the streams",
    stage="measured", threshold=NT.N2_SPEARMAN_FLOOR, unit="rho",
)
def species(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    nat = pkg.manifest["trees"].get("nature", {})
    if "species" not in nat:
        return no_result("no result: rule n2 was off for this package, nothing to check")
    t = canopy_trees(pkg)
    off = rebuild(pkg, pkg.request.seed, nature=nat.get("on", True), species_rule=False, moisture_layer=None,
                  understory=False)
    offd = {"east_m": off.east, "north_m": off.north, "height_m": off.height, "crown_radius_m": off.crown,
            "origin": np.array([ORIGINS[o] for o in off.origin], dtype=object),
            "species": np.array([TT.SPECIES[s] for s in off.species], dtype=object)}
    an = moisture.analyse(pkg.height(), pkg.request.pitch_m)
    r, c = cells_of(pkg, t["east_m"], t["north_m"])
    ridge = moisture.upsample_nearest(an.ridge, pkg.height().shape, an.k)[r, c]
    stream = stream_cells(pkg)[r, c]
    problems, m = species_problems(t, offd, np.asarray(t["imi"], dtype=np.float64), ridge, stream)
    low = min(m.get("spearman", {"-": 0.0}).values())
    note = (f"spearman {m.get('spearman')}, oak share {m.get('oak_share_xeric_intermediate_mesic')}, "
            f"hemlock on ridge {m.get('hemlock_on_ridge')}, sycamore in buffer {m.get('sycamore_in_buffer')}")
    return Outcome(not problems, low, _first(problems, note), TREES)
