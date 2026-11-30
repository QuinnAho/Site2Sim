"""pure rules for the scatter step: no unreal import, so the gate can test them outside the engine.

which installed meshes a class uses, which classes a branch places, the patch's box, the tree points in it,
the per-class numbers the graph's nodes get, and the instance dump the check reads. the step and the
branches only gather inputs, call these and build nodes.
"""

import math
import random
import struct
import zlib

CM_PER_M = 100.0
GRASS = "grass"
# every instance component a class makes carries this tag plus the class name
CLASS_TAG = "s2s.scatter."


def stored_classes(scatter):
    """the classes the graph places: every class but grass, which the engine's grass system draws."""
    return [c for c in scatter["classes"] if c["branch"] != GRASS]


def by_branch(scatter):
    """{branch: [class rows]} in the order build.json lists the branches. a branch with no class is kept,
    so a listed branch always gets its file called."""
    out = {b: [] for b in scatter["branches"]}
    for c in stored_classes(scatter):
        if c["branch"] in out:
            out[c["branch"]].append(c)
    return out


def missing_branches(names, have):
    """branches build.json names that have no file, in its order."""
    return [n for n in names if n not in have]


def find_meshes(scan_id, asset_paths, roots):
    """the static meshes of one installed scan, as object paths, sorted. a scan's folder ends in _<scan id>
    under one of roots, and its meshes sit in a StaticMeshes folder below it."""
    found = set()
    for p in asset_paths:
        path = p.split(".")[0]
        for root in roots:
            if not path.startswith(root + "/"):
                continue
            parts = path[len(root) + 1:].split("/")
            if parts[0].endswith("_" + scan_id) and "StaticMeshes" in parts[1:-1]:
                found.add(f"{path}.{path.rsplit('/', 1)[1]}")
    return sorted(found)


def missing_message(c):
    # short, link first: the kit's one-line verdict cuts a long reason
    return f"{c['class']}: install {c['listing']} ({c['scan_id']})"


def landscape_box(build):
    """the whole landscape as (x_min, x_max, y_min, y_max) in engine cm."""
    loc, sc, n = build["location_cm"], build["scale_cm"], build["landscape"]["vertices"]
    return (loc["x"], loc["x"] + (n - 1) * sc["x"], loc["y"], loc["y"] + (n - 1) * sc["y"])


def patch_box(build):
    """the patch's (x_min, x_max, y_min, y_max) in cm, or the whole landscape when the patch is None."""
    p = build["scatter"].get("patch")
    if not p:
        return landscape_box(build)
    return (p["x_min_cm"], p["x_max_cm"], p["y_min_cm"], p["y_max_cm"])


def volume(build, margin_cm, brush_half_cm):
    """the scatter volume's centre and scale: the patch in x and y, and every height the landscape can
    hold, plus a margin, in z. brush_half_cm is the volume's own half size at scale 1."""
    x0, x1, y0, y1 = patch_box(build)
    enc = build["height_encoding"]
    z0, z1 = enc["min_m"] * CM_PER_M - margin_cm, enc["max_m"] * CM_PER_M + margin_cm
    centre = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    scale = ((x1 - x0) / 2 / brush_half_cm, (y1 - y0) / 2 / brush_half_cm, (z1 - z0) / 2 / brush_half_cm)
    return centre, scale


def trees_near(rows, box, reach_cm):
    """tree points (x, y, z, seed) whose cluster can reach into box: inside it grown by reach_cm. rows are
    trees.csv rows as dicts of strings. the seed is the tree's id, so two runs give each tree the same."""
    x0, x1, y0, y1 = box
    out = []
    for r in rows:
        x, y = float(r["x_cm"]), float(r["y_cm"])
        if x0 - reach_cm <= x <= x1 + reach_cm and y0 - reach_cm <= y <= y1 + reach_cm:
            out.append((x, y, float(r["z_cm"]), int(r["id"])))
    return out


def step_ahead(x, y, yaw_deg, cm):
    """the point cm ahead of (x, y) along yaw_deg. the view camera stands this far in front of its tree, so it
    is not inside the trunk once the tree step places real trees there (lane 2e)."""
    a = math.radians(yaw_deg)
    return x + cm * math.cos(a), y + cm * math.sin(a)


def view_spot(rows, box, inset_cm, near_cm):
    """where the owner's camera stands: the tree inside the patch (kept inset_cm from its edge) with the most
    trees within near_cm (that is forest, not a car park), then the flattest ground round it (least spread of
    tree ground height), then the one nearest the patch middle. a tree's z is the ground under it, and the clusters of plants
    are round the trees, so the view has plants close by. returns (x, y, ground_z, yaw_deg) with the yaw
    toward the patch middle, or None when no tree fits. rows are trees.csv rows as dicts of strings."""
    x0, x1, y0, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pts = [(float(r["x_cm"]), float(r["y_cm"]), float(r["z_cm"]), int(r["id"])) for r in rows]
    inside = [p for p in pts if x0 + inset_cm <= p[0] <= x1 - inset_cm and y0 + inset_cm <= p[1] <= y1 - inset_cm]
    best, best_key = None, None
    for x, y, z, tid in inside:
        zs = [q[2] for q in pts if math.hypot(q[0] - x, q[1] - y) <= near_cm]
        key = (-len(zs), round(max(zs) - min(zs), 3), math.hypot(x - cx, y - cy), tid)
        if best_key is None or key < best_key:
            best, best_key = (x, y, z), key
    if best is None:
        return None
    x, y, z = best
    yaw = math.degrees(math.atan2(cy - y, cx - x)) if (x, y) != (cx, cy) else 0.0
    return (x, y, z, yaw)


def cluster_size(density_per_m2, radius_m):
    """points in one class's cluster around a tree: its density over the cluster's disc. at least one."""
    return max(1, round(density_per_m2 * math.pi * radius_m ** 2))


def cluster_offsets(n, radius_cm, seed):
    """n offsets (x, y) spread evenly over a disc, the same for one seed."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        r, a = radius_cm * math.sqrt(rng.random()), rng.random() * 2 * math.pi
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


PNG_SIGNATURE = bytes([137, 80, 78, 71, 13, 10, 26, 10])


def read_png_gray8(data, max_rows=None):
    """(width, height, rows) of an 8 bit grey png, rows as bytes, the first max_rows of them (all when None).
    no interlace. pillow is not in the engine's python, so the package's paint masks are read here."""
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("not a png")
    pos, idat, head = 8, [], None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + n
    w, h, depth, color, _, _, interlace = head
    if (depth, color, interlace) != (8, 0, 0):
        raise ValueError("want an 8 bit grey png with no interlace")
    raw = zlib.decompress(b"".join(idat))
    rows, prev = [], bytearray(w)
    for r in range(h if max_rows is None else min(h, max_rows)):
        ft, cur = raw[r * (w + 1)], bytearray(raw[r * (w + 1) + 1:(r + 1) * (w + 1)])
        if ft == 1:
            for i in range(1, w):
                cur[i] = (cur[i] + cur[i - 1]) & 255
        elif ft == 2:
            for i in range(w):
                cur[i] = (cur[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(w):
                cur[i] = (cur[i] + (((cur[i - 1] if i else 0) + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(w):
                a, b, c = (cur[i - 1] if i else 0), prev[i], (prev[i - 1] if i else 0)
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        elif ft != 0:
            raise ValueError("bad png filter")
        rows.append(bytes(cur))
        prev = cur
    return w, h, rows


def patch_cells(box, origin_cm, scale_cm, size):
    """((first, last) row, (first, last) column) of the grid vertices inside box, row 0 north."""
    c0, c1 = math.ceil((box[0] - origin_cm[0]) / scale_cm), math.floor((box[1] - origin_cm[0]) / scale_cm)
    r0, r1 = math.ceil((box[2] - origin_cm[1]) / scale_cm), math.floor((box[3] - origin_cm[1]) / scale_cm)
    return (max(r0, 0), min(r1, size - 1)), (max(c0, 0), min(c1, size - 1))


def class_budget(c, grids, box, origin_cm, scale_cm):
    """stored instances the judge holds a class to: its density times the patch area where the highest weight
    of its layers is inside its weight range, counted on the grid's vertices. grids is {layer: rows} from
    read_png_gray8, covering at least the patch's rows."""
    (r0, r1), (c0, c1) = patch_cells(box, origin_cm, scale_cm, len(next(iter(grids.values()))[0]))
    lo, hi = c["weight"]
    n = 0
    for r in range(r0, r1 + 1):
        rows = [grids[layer][r] for layer in c["layers"]]
        for col in range(c0, c1 + 1):
            if lo <= max(row[col] for row in rows) / 255.0 <= hi:
                n += 1
    return c["density_per_m2"] * n * (scale_cm / CM_PER_M) ** 2


def tree_unit(seed, tree_id):
    """a number in 0 to 1 for one tree, the same for one seed and id on every run."""
    return random.Random(seed * 1_000_003 + tree_id).random()


def floor_plan(budget, tree_points, box, radius_cm, seed, raw_per_budget):
    """the forest floor of one class: (cluster offsets, the trees it is copied onto). the points copied into
    the patch aim at the class's budget, whatever the tree count: the budget over the trees inside the patch
    is the points per tree. a fractional share is a cluster of the next whole size on a seeded share of the
    trees (by tree id), so the count is never rounded up. tree_points are (x, y, z, id)."""
    x0, x1, y0, y1 = box
    inside = sum(1 for x, y, _, _ in tree_points if x0 <= x <= x1 and y0 <= y <= y1)
    per_tree = budget * raw_per_budget / inside if inside else 0.0
    if per_tree <= 0:
        return [], []
    size = max(1, math.ceil(per_tree - 1e-9))
    keep = min(1.0, per_tree / size)
    return (cluster_offsets(size, radius_cm, seed),
            [t for t in tree_points if tree_unit(seed, t[3]) < keep])


def slope_floor(slope_max_deg):
    """the lowest up-facing density (cos of the slope) a point keeps."""
    return math.cos(math.radians(slope_max_deg))


def class_seed(name, base):
    """a seed per class from its name, so two classes at one rate do not land on the same points, and
    adding or dropping another class or branch leaves this one's points where they were."""
    return base + zlib.crc32(name.encode("utf-8")) % 1_000_000


def cull_cm(cull_m, cull_scale):
    """(start, end) cull distances in whole cm, scaled."""
    return (int(round(cull_m[0] * CM_PER_M * cull_scale)), int(round(cull_m[1] * CM_PER_M * cull_scale)))


def wants_collision(mesh_height_cm, scale_max, min_cm):
    """only things at least min_cm tall at their largest scale block a body."""
    return mesh_height_cm * scale_max >= min_cm


def class_tag(name):
    return CLASS_TAG + name


def class_of(tags):
    """the class name in a component's tags, or None."""
    for t in tags:
        if t.startswith(CLASS_TAG):
            return t[len(CLASS_TAG):]
    return None


def dump_rows(components):
    """the judge's dump from [(tags, [(x, y, z), ...]), ...]: one row per instance of a tagged component,
    in level cm, rounded to a tenth of a millimetre."""
    rows = []
    for tags, places in components:
        name = class_of(tags)
        if name is None:
            continue
        rows += [{"class": name, "x": round(x, 2), "y": round(y, 2), "z": round(z, 2)} for x, y, z in places]
    return rows


def counts(rows):
    """instances per class, sorted by name."""
    out = {}
    for r in rows:
        out[r["class"]] = out.get(r["class"], 0) + 1
    return dict(sorted(out.items()))


def counts_by_layer(class_counts, classes):
    """instances per paint layer set, a class on two layers counted under both names joined by +."""
    out = {}
    for c in classes:
        key = "+".join(c["layers"])
        out[key] = out.get(key, 0) + class_counts.get(c["class"], 0)
    return out


def class_plan(c, params, meshes, mesh_height_cm, numbers):
    """everything the graph's nodes need for one class, as plain numbers. numbers holds the engine-side
    tuning: cluster_radius_m, cluster_seed, sampler_seed, collision_min_cm. the graph makes the class's
    density and its knob keeps that share of it, so a knob runs from 0 to 1 (a point's density stops at 1)."""
    return {
        "class": c["class"], "layers": list(c["layers"]), "weight": tuple(c["weight"]),
        "param": c["density_param"], "rate": c["density_per_m2"],
        "cluster": cluster_offsets(cluster_size(c["density_per_m2"], numbers["cluster_radius_m"]),
                                   numbers["cluster_radius_m"] * CM_PER_M,
                                   class_seed(c["class"], numbers["cluster_seed"])),
        "seed": class_seed(c["class"], numbers["sampler_seed"]), "slope_floor": slope_floor(c["slope_max_deg"]),
        "scale": tuple(c["scale"]), "sink_cm": c["sink_cm"], "meshes": list(meshes),
        "cull": cull_cm(c["cull_m"], params["CullScale"]),
        "collision": wants_collision(mesh_height_cm, c["scale"][1], numbers["collision_min_cm"]),
        "tag": class_tag(c["class"])}


def param_types(params):
    """the graph parameter type per name: the seed is a whole number, every knob a real one."""
    return {k: ("int" if k == "Seed" else "double") for k in params}


def grass_classes(scatter):
    """the classes the engine's grass system draws, by the paint layer that feeds them."""
    out = {}
    for c in scatter["classes"]:
        if c["branch"] == GRASS:
            for layer in c["layers"]:
                out.setdefault(layer, []).append(c)
    return out


def grass_varieties(c, n_meshes, params):
    """one grass variety per mesh of a grass class: the class's density split evenly over its meshes, in the
    engine's unit (instances per 10 x 10 m), scaled by GrassDensity, with its cull distances and scale."""
    per_100m2 = c["density_per_m2"] * 100.0 * params["GrassDensity"] / n_meshes
    start, end = cull_cm(c["cull_m"], params["CullScale"])
    return {"density_per_100m2": per_100m2, "cull_cm": (start, end), "scale": tuple(c["scale"])}
