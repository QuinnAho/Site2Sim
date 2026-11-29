"""the checks of lane 1c step 3 for the tree table: where the trees stand, how tall, how many, the
engine's csv, and that the seed alone decides the table.

a package without a trees block passes each with "no tree table" in its evidence.
"""

from __future__ import annotations

import csv
import io

import numpy as np
from scipy import spatial

from site2sim.checks.registry import Outcome, no_result
from site2sim.frames.engine_coords import site_to_engine
from site2sim.process import nature_cliffs as NC
from site2sim.process import nature_tuning as NT
from site2sim.process import tree_fill
from site2sim.process import tree_tuning as TT
from site2sim.process.ribbons import polygon_mask
from site2sim.process.site_grid import site_grid
from site2sim.process.species import forest_group
from site2sim.process.trees import ORIGINS, TREES_CSV, columns_for, tree_table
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


def blocked_cells(pkg: SitePackage) -> np.ndarray:
    """what process kept placed trees off: ribbons, water and buildings, from the package's own files."""
    s = pkg.surfaces
    blocked = (s["asphalt"][0] > 0) | (s["gravel"][0] > 0) | (s["water_bed"][0] > 0)
    g = site_grid(pkg.request)
    for v in pkg.vectors:
        if v["id"] == "building":
            _, geoms, _ = read_site_vector(pkg.path(v["file"]))
            polys = [p for p in geoms if p is not None and p.geom_type in ("Polygon", "MultiPolygon")]
            blocked |= polygon_mask(polys, (g.rows, g.cols), g.transform)
    return blocked


def layer(pkg: SitePackage, lid: str):
    return pkg.rasters[lid][0] if pkg.has_layer(lid) else None


@REGISTRY.check(
    "trees.placement", "every tree is detected or filled, stands inside the site square on a cell with "
    "canopy, no two trees of any kind are closer than the smallest spacing, and the count is the listed one",
    stage="gating", threshold=TT.MIN_SPACING_M, unit="m",
)
def placement(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = pkg.trees
    problems = []
    bad = sorted({str(o) for o in t["origin"]} - set(ORIGINS))
    if bad:
        problems.append(f"origin values {bad[:3]} are not one of {list(ORIGINS)}")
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
    if len(xy) != pkg.manifest["trees"]["count"]:
        problems.append(f"{len(xy)} trees, site.json lists {pkg.manifest['trees']['count']}")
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
    t = pkg.trees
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
    "trees.filled_clear", "no filled tree stands on a road or track ribbon, a car park, water or a building",
    stage="gating", threshold=0, unit="trees",
)
def filled_clear(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    t = pkg.trees
    filled = t["origin"] == "filled"
    r, c = cells_of(pkg, t["east_m"][filled], t["north_m"][filled])
    on = int(blocked_cells(pkg)[r, c].sum())
    return Outcome(on == 0, on, f"{on} of {int(filled.sum())} filled trees on a ribbon, water or a building")


@REGISTRY.check(
    "trees.density", "the stand's tree count is the target density per forest group times its canopy area, "
    "or the detected count where that is more, within 5 percent",
    stage="gating", threshold=T.TREE_DENSITY_TOL, unit="share",
)
def density(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = pkg.trees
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


@REGISTRY.check(
    "trees.seeded", "the table is what the tree rules give from the package's layers and the request's seed, "
    "and another seed moves only the filled trees and the species",
    stage="gating", threshold=0, unit="rows",
)
def seeded(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest or "ground" not in pkg.manifest:
        return NONE
    t = pkg.trees
    args = (layer(pkg, "canopy"), pkg.height(), layer(pkg, "forest_type"), layer(pkg, "biome"),
            blocked_cells(pkg), site_grid(pkg.request))
    seed = pkg.request.seed
    a = tree_table(*args, seed)
    problems = []
    same = (len(a) == len(t["origin"])
            and np.array_equal(a.east, t["east_m"]) and np.array_equal(a.north, t["north_m"])
            and np.array_equal(a.height, t["height_m"]) and np.array_equal(a.crown, t["crown_radius_m"])
            and [TT.SPECIES[s] for s in a.species] == t["species"].tolist()
            and [ORIGINS[o] for o in a.origin] == t["origin"].tolist())
    if not same:
        problems.append(f"the rules give {len(a)} trees with seed {seed}, and they differ from the table's "
                        f"{len(t['origin'])}")
    b = tree_table(*args, seed + 1)
    da, db = a.origin == 0, b.origin == 0
    if not (np.array_equal(a.cell[da], b.cell[db]) and np.array_equal(a.crown[da], b.crown[db])):
        problems.append(f"seed {seed + 1} moves the detected trees")
    if (~da).any() and np.array_equal(a.cell[~da][:100], b.cell[~db][:100]):
        problems.append(f"seed {seed + 1} leaves the filled trees where they were")
    changed = 1.0 - float(np.mean(a.species[da] == b.species[db])) if da.any() else 0.0
    measured = {"rows": len(a), "seed": seed, "detected_species_changed_by_next_seed": round(changed, 4)}
    note = (f"{len(a)} trees rebuilt with seed {seed}. with seed {seed + 1} the detected stay and "
            f"{changed * 100:.0f}% of their species change")
    return Outcome(not problems, measured, _first(problems, note), TREES)


@REGISTRY.check(
    "trees.stand", "detected and filled counts, density per hectare of canopy, the detected share and the "
    "height distributions against the canopy layer's, for a person to judge",
    stage="measured", unit="trees",
)
def stand(pkg: SitePackage) -> Outcome:
    if "trees" not in pkg.manifest:
        return NONE
    t = pkg.trees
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
    bad = sorted({str(r) for r in rule} - set(NC.RULES))
    if bad:
        problems.append(f"rule values {bad[:3]} are not one of {list(NC.RULES)}")
    det = t["origin"] == "detected"
    moved, unmoved = rule == "n1_moved", rule == "n1_unmoved"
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
    n = int((t["lean_deg"] > NT.LEAN_MAX_DEG + NT.LEAN_TOL_DEG).sum() + (t["lean_deg"][~det] > 0).sum())
    if n:
        problems.append(f"{n} trees lean past {NT.LEAN_MAX_DEG:g} degrees, or are filled and lean")
    n = int((unmoved & ~det).sum())
    if n:
        problems.append(f"{n} filled trees are marked unmoved, but a filled one with no ground is dropped")
    n = int((unmoved & ~(steep > NT.STABLE_SLOPE_MAX_DEG)).sum())
    if n:
        problems.append(f"{n} trees are marked unmoved on ground at or under {NT.STABLE_SLOPE_MAX_DEG:g} deg")
    still = ~moved & ((np.abs(te - t["east_m"]) > 0) | (np.abs(tn - t["north_m"]) > 0))
    if still.any():
        problems.append(f"{int(still.sum())} trunks are off their crown top with no move recorded")
    xy = np.column_stack([te, tn])
    closest = float(spatial.cKDTree(xy).query(xy, k=2)[0][:, 1].min()) if len(xy) > 1 else None
    if closest is not None and closest < TT.MIN_SPACING_M - NT.SPACING_TOL_M:
        problems.append(f"two trunks stand {closest:.3f} m apart, under {TT.MIN_SPACING_M} m")
    got = {"moved": int(moved.sum()), "unmoved": int(unmoved.sum()), "dropped": off_count - len(rule),
           "largest_lean_deg": float(t["lean_deg"][det & moved].max(initial=0.0))}
    for k, v in got.items():
        if not np.isclose(block.get(k, np.nan), v, rtol=0, atol=1e-9):
            problems.append(f"the table gives {k} {v}, site.json lists {block.get(k)}")
    detected_move = float(np.hypot(te - t["east_m"], tn - t["north_m"]).max(initial=0.0))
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
    scale = np.array([float(r[head.index("scale")]) for r in body])
    args = (layer(pkg, "canopy"), pkg.height(), layer(pkg, "forest_type"), layer(pkg, "biome"),
            blocked_cells(pkg), site_grid(pkg.request))
    off = tree_table(*args, pkg.request.seed, nature=False)
    off_top = np.column_stack([off.east, off.north])[off.origin == 0]
    problems, m = cliff_problems(t, scale, layer(pkg, "slope"), site_grid(pkg.request).transform, off_top,
                                 len(off), block)
    note = (f"{m['moved']} moved, {m['unmoved']} unmoved, {m['dropped']} dropped, largest lean "
            f"{m['largest_lean_deg']:.2f} degrees, leans within {m['worst_lean_off_deg']:.5f} degrees")
    return Outcome(not problems, m, _first(problems, note), TREES)


def _csv_rows(pkg: SitePackage) -> tuple[list[str], list[list[str]]]:
    rows = list(csv.reader(io.StringIO(pkg.path(TREES_CSV).read_text(encoding="utf-8"))))
    return (rows[0], rows[1:]) if rows else ([], [])
