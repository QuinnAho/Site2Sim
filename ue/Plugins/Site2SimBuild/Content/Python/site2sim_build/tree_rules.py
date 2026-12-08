"""the tree step's pure parts, no unreal: which rows to place, how they fall into tiles, what each instance
is, and the checks on the variants. every number comes from build.json, trees.csv or tuning.py.

a row is a trees.csv row as a dict of strings. a tree's variant, yaw, scale and base height are the package's
(the pipeline's process/tree_place.py), so nothing here works them out, it only reads and groups them.

a tree the cliff rule moved (rule n1_moved, process/nature_cliffs.py), or whose base the trunk offset stood off
its crown (trunk_offset or trunk_off_road, process/trunk_offset.py), stands at its trunk columns instead, spun
by its yaw about its own trunk, then tilted by lean_deg toward its crown top (place_of). the rotation is worked
here in plain python as an FQuat would be, tilt times yaw, and handed to the engine as a Rotator, so the
maths is tested offline. quaternions are (x, y, z, w) in the level frame (X east, Y south, Z up).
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


# the cliff rule's mark on a moved tree, the trunk offset's two, and the columns they need. a table without them
# builds upright
MOVED = "n1_moved"
LEANING = (MOVED, "trunk_offset", "trunk_off_road")
LEAN_COLUMNS = ("trunk_x_cm", "trunk_y_cm", "trunk_base_z_cm", "lean_deg")


def quat_mul(a, b):
    """a * b as FQuat's operator*: the rotation b, then a."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def quat_about(axis, deg):
    """the rotation by deg about a unit axis, as FQuat(axis, angle)."""
    h = math.radians(deg) / 2.0
    s = math.sin(h)
    return axis[0] * s, axis[1] * s, axis[2] * s, math.cos(h)


def rotate(q, v):
    """v turned by q, as FQuat::RotateVector."""
    x, y, z, w = q
    tx, ty, tz = 2.0 * (y * v[2] - z * v[1]), 2.0 * (z * v[0] - x * v[2]), 2.0 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz),
            v[2] + w * tz + (x * ty - y * tx))


def rotator_of(q):
    """(pitch, yaw, roll) in degrees of q, FQuat4d::Rotator's formula (UnrealMath.cpp)."""
    x, y, z, w = q
    sing = z * x - w * y
    yaw = math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))
    if abs(sing) > 0.4999995:
        sign = 1.0 if sing > 0 else -1.0
        return 90.0 * sign, (sign * 2.0 * math.degrees(math.atan2(x, w)) + 180.0) % 360.0 - 180.0, 0.0
    pitch = math.degrees(math.asin(2.0 * sing))
    roll = math.degrees(math.atan2(-2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y)))
    return pitch, yaw, roll


def quat_of_rotator(pitch, yaw, roll):
    """FRotator3d::Quaternion's scalar formula, the way back, for the checks."""
    sp, cp = math.sin(math.radians(pitch % 360.0) / 2), math.cos(math.radians(pitch % 360.0) / 2)
    sy, cy = math.sin(math.radians(yaw % 360.0) / 2), math.cos(math.radians(yaw % 360.0) / 2)
    sr, cr = math.sin(math.radians(roll % 360.0) / 2), math.cos(math.radians(roll % 360.0) / 2)
    return (cr * sp * sy - sr * cp * cy, -cr * sp * cy - sr * cp * sy, cr * cp * sy - sr * sp * cy,
            cr * cp * cy + sr * sp * sy)


def lean_quat(yaw_deg, lean_deg, dx, dy):
    """spun by yaw about Z, then tilted lean_deg toward the level direction (dx, dy) about Z x d, which takes
    the up axis to (dx sin, dy sin, cos) and leaves the trunk's own spin as the yaw."""
    d = math.hypot(dx, dy)
    spin = quat_about((0.0, 0.0, 1.0), yaw_deg)
    if lean_deg == 0.0 or d == 0.0:
        return spin
    return quat_mul(quat_about((-dy / d, dx / d, 0.0), lean_deg), spin)


def _has(row, keys):
    return all(row.get(k) not in (None, "") for k in keys)


def place_of(row):
    """(x, y, base_z, pitch, yaw, roll) of one row's instance, the one rule that turns a row into a transform.
    a moved tree stands at its trunk and leans toward its crown top, the direction taken from trunk to top in
    level cm, so no compass frame comes in. every other tree, and every tree of a table without the trunk
    columns, is today's: its own place, upright, pitch and roll exactly 0."""
    x, y, z, yaw = float(row["x_cm"]), float(row["y_cm"]), float(row["base_z_cm"]), float(row["yaw_deg"])
    if row.get("rule") not in LEANING or not _has(row, LEAN_COLUMNS):
        return x, y, z, 0.0, yaw, 0.0
    tx, ty, tz, lean = (float(row[k]) for k in LEAN_COLUMNS)
    if lean == 0.0 or (x == tx and y == ty):
        return tx, ty, tz, 0.0, yaw, 0.0
    pitch, yaw2, roll = rotator_of(lean_quat(yaw, lean, x - tx, y - ty))
    return tx, ty, tz, pitch, yaw2, roll


def parse(row):
    """(id, variant, x, y, base_z, yaw, scale) of one trees.csv row."""
    return (int(row["id"]), row["variant"], float(row["x_cm"]), float(row["y_cm"]), float(row["base_z_cm"]),
            float(row["yaw_deg"]), float(row["scale"]))


def tile_of(x, y, origin, tile_cm):
    """the (column, row) of the tile a point is in, counted from the landscape's corner."""
    return int(math.floor((x - origin[0]) / tile_cm)), int(math.floor((y - origin[1]) / tile_cm))


def tiles(rows, bounds, origin, tile_cm, known):
    """(tile, variant) -> trees sorted by id, over the rows inside bounds. a tree is (id, x, y, base_z, pitch,
    yaw, roll, scale) as place_of has it, in the tile of where it stands. the box is held to the row's own
    place, as the judge's is. a row whose variant is not in known fails, named, so a package and its
    build.json cannot drift."""
    out, unknown = {}, set()
    for r in rows:
        tid, v, x, y, _, _, s = parse(r)
        if not inside(x, y, bounds):
            continue
        if v not in known:
            unknown.add(v)
            continue
        px, py, pz, pitch, yaw, roll = place_of(r)
        out.setdefault((tile_of(px, py, origin, tile_cm), v), []).append((tid, px, py, pz, pitch, yaw, roll, s))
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


def dump_row(tid, variant, x, y, z, yaw, scale, ground_z, quat=None):
    """one instance as the judge's dump has it (trees_judge.py), rounded to a hundredth of a cm or degree.
    quat, its rotation (x, y, z, w) in level space, goes in to 7 places when given, for the lean check."""
    out = {"id": int(tid), "variant": variant, "x": round(x, 2), "y": round(y, 2), "z": round(z, 2),
           "yaw": round(yaw, 3), "scale": round(scale, 6),
           "ground_z": None if ground_z is None else round(ground_z, 2)}
    if quat is not None:
        out["quat"] = [round(float(c), 7) for c in quat]
    return out
