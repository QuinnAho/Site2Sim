"""pure rules for the scatter step: no unreal import, so the gate can test them outside the engine.

which installed meshes a class uses, which classes a branch places, the patch's box, the tree points in it,
the per-class numbers the graph's nodes get, and the instance dump the check reads. the step and the
branches only gather inputs, call these and build nodes.
"""

import math
import random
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
