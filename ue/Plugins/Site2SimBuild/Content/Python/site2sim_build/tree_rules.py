"""the tree step's pure parts, no unreal: which rows to place, how they fall into tiles, what each instance
is, and the checks on the variants. every number comes from build.json, trees.csv or tuning.py.

a row is a trees.csv row as a dict of strings. a tree's variant, yaw, scale and base height are the package's
(the pipeline's process/tree_place.py), so nothing here works them out, it only reads and groups them.
"""

import math

CM_PER_M = 100.0
# every instance component carries this tag plus its variant, which the check reads
VARIANT_TAG = "s2s.trees."


def variants(trees):
    """variant name -> {"path", "bounds_height_m"} from build.json's trees block, or {} with no assets."""
    return {a["variant"]: {"path": a["path"], "bounds_height_m": float(a["bounds_height_m"])}
            for a in trees.get("assets") or []}


def bounds_problems(want, measured_m, tol):
    """one message per variant that is not installed (measured None) or whose bounds height in the engine is
    off build.json's by more than tol, as a share. want is variants(), measured_m maps to metres or None."""
    out = []
    for v, a in sorted(want.items()):
        got = measured_m.get(v)
        if got is None:
            out.append(f"{v}: no asset at {a['path']}, install its pack (site.json tree_assets has the link)")
        elif abs(got - a["bounds_height_m"]) > tol * a["bounds_height_m"]:
            out.append(f"{v}: bounds height {got:.2f} m in the engine, build.json says "
                       f"{a['bounds_height_m']:.2f} m (tolerance {tol:.0%}) at {a['path']}")
    return out


def inside(x, y, bounds):
    """the judge's box rule: min inclusive, max exclusive. a null box is the whole site."""
    if not bounds:
        return True
    return bounds["x_min_cm"] <= x < bounds["x_max_cm"] and bounds["y_min_cm"] <= y < bounds["y_max_cm"]


def parse(row):
    """(id, variant, x, y, base_z, yaw, scale) of one trees.csv row."""
    return (int(row["id"]), row["variant"], float(row["x_cm"]), float(row["y_cm"]), float(row["base_z_cm"]),
            float(row["yaw_deg"]), float(row["scale"]))


def tile_of(x, y, origin, tile_cm):
    """the (column, row) of the tile a point is in, counted from the landscape's corner."""
    return int(math.floor((x - origin[0]) / tile_cm)), int(math.floor((y - origin[1]) / tile_cm))


def tiles(rows, bounds, origin, tile_cm, known):
    """(tile, variant) -> trees sorted by id, over the rows inside bounds. a tree is (id, x, y, base_z, yaw,
    scale). a row whose variant is not in known fails, named, so a package and its build.json cannot drift."""
    out, unknown = {}, set()
    for r in rows:
        tid, v, x, y, z, yaw, s = parse(r)
        if not inside(x, y, bounds):
            continue
        if v not in known:
            unknown.add(v)
            continue
        out.setdefault((tile_of(x, y, origin, tile_cm), v), []).append((tid, x, y, z, yaw, s))
    if unknown:
        raise ValueError(f"trees.csv names variants build.json's trees block does not: {sorted(unknown)}")
    return {k: sorted(t) for k, t in sorted(out.items())}


def tile_centre(tile, origin, tile_cm):
    """the tile's middle in level cm, x and y."""
    return origin[0] + (tile[0] + 0.5) * tile_cm, origin[1] + (tile[1] + 0.5) * tile_cm


def tile_label(prefix, tile):
    return f"{prefix}_{tile[0]:02d}_{tile[1]:02d}"


def counts(groups):
    """variant -> number of trees, over every tile."""
    out = {}
    for (_, v), trees in groups.items():
        out[v] = out.get(v, 0) + len(trees)
    return dict(sorted(out.items()))


def variant_of(tags):
    """the variant name in a component's tags, or None."""
    for t in tags:
        if t.startswith(VARIANT_TAG):
            return t[len(VARIANT_TAG):]
    return None


def dump_row(tid, variant, x, y, z, yaw, scale, ground_z):
    """one instance as the judge's dump has it (trees_judge.py), rounded to a hundredth of a cm or degree."""
    return {"id": int(tid), "variant": variant, "x": round(x, 2), "y": round(y, 2), "z": round(z, 2),
            "yaw": round(yaw, 3), "scale": round(scale, 6),
            "ground_z": None if ground_z is None else round(ground_z, 2)}
