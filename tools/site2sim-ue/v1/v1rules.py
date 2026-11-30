"""lane v1's pure rules: girth from height, the grown set's plan, trunk width from mesh points, and
silhouette masks. standard library only, no engine, so the gate tests them.
"""
import math


def fvs_dbh_cm(height_m, f):
    """breast height diameter in cm for a tree height in m, by the FVS Wykoff form.

    HT_ft = base + exp(b1 + b2 / (DBH_in + 1)), solved for DBH. the curve flattens toward its top, where
    the diameter runs off to infinity, so above knee_m the diameter goes on in a straight line with the
    curve's slope at the knee. None at or below breast height.
    """
    def on_curve(h):
        ht = h * f["ft_per_m"] - f["base_ft"]
        if ht <= 0:
            return None
        d = math.log(ht)
        if d >= f["b1"]:
            return None
        return (f["b2"] / (d - f["b1"]) - 1.0) * f["cm_per_in"]

    knee = f["knee_m"]
    if height_m <= knee:
        dbh = on_curve(height_m)
        return None if dbh is None or dbh <= 0 else dbh
    step = 0.01
    slope = (on_curve(knee) - on_curve(knee - step)) / step
    return on_curve(knee) + slope * (height_m - knee)


def spread(lo, hi, n):
    """n values from lo to hi, evenly spaced, ends included."""
    if n == 1:
        return [lo]
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def line_through(x0, y0, x1, y1):
    """(a, b) of y = a + b x through two points."""
    if x1 == x0:
        raise ValueError("two points with the same x make no line")
    b = (y1 - y0) / (x1 - x0)
    return y0 - b * x0, b


def invert(line, y):
    a, b = line
    if b == 0:
        raise ValueError("a flat line cannot be inverted")
    return (y - a) / b


def plan(g, f, height_line, width_line, limits):
    """the grown set: per tree a seed, a target height and trunk width, and the grower values for them.

    height_line maps PlantTargetLength (m) to the exported bounds height (m), width_line maps
    IncrementalRadius (m) to trunk width at breast height (cm). both are measured in the setter proof.
    limits clamps the grower values to the range the engine takes.
    """
    rows = []
    for i, h in enumerate(spread(g["height_m"][0], g["height_m"][1], g["count"])):
        dbh = fvs_dbh_cm(h, f)
        length = invert(height_line, h)
        radius = invert(width_line, dbh)
        rows.append({
            "name": f"oak_{i + 1:02d}",
            "seed": g["seed_base"] + i * g["seed_step"],
            "target_height_m": round(h, 2),
            "target_dbh_cm": round(dbh, 1),
            "plant_target_length_m": round(min(max(length, limits["length_m"][0]), limits["length_m"][1]), 3),
            "incremental_radius_m": round(min(max(radius, limits["radius_m"][0]), limits["radius_m"][1]), 5),
        })
    return rows


def trunk_width_cm(points, at_cm, half_cm):
    """trunk width at a height above the lowest point, from mesh vertex points (x, y, z) in cm.

    takes the vertices in the slab at_cm +- half_cm above the base, keeps the cluster around the trunk (the
    points within 3 times the median distance of the slab's middle, so a low branch does not count), and
    gives twice the median distance from that cluster's middle. None when the slab is empty.
    """
    if not points:
        return None
    base = min(p[2] for p in points)
    slab = [p for p in points if abs(p[2] - base - at_cm) <= half_cm]
    if len(slab) < 3:
        return None

    def middle(ps):
        return sorted(p[0] for p in ps)[len(ps) // 2], sorted(p[1] for p in ps)[len(ps) // 2]

    def dists(ps, c):
        return sorted(math.hypot(p[0] - c[0], p[1] - c[1]) for p in ps)

    c = middle(slab)
    med = dists(slab, c)[len(slab) // 2]
    core = [p for p in slab if math.hypot(p[0] - c[0], p[1] - c[1]) <= 3 * med] or slab
    c = middle(core)
    d = dists(core, c)
    return 2 * d[len(d) // 2]


def mask_box(mask):
    """(top, bottom, left, right) of the set cells of a mask (rows of 0 or 1), bottom and right exclusive."""
    rows = [i for i, r in enumerate(mask) if any(r)]
    if not rows:
        return None
    cols = [j for j in range(len(mask[0])) if any(r[j] for r in mask)]
    return rows[0], rows[-1] + 1, cols[0], cols[-1] + 1


def normalise(mask, size):
    """the mask cropped to its box and scaled to size rows, width by the same factor, nearest cell.

    centred on the box's middle column in a size x size grid, so two trees of any height line up on their
    base and their middle.
    """
    box = mask_box(mask)
    if box is None:
        return [[0] * size for _ in range(size)]
    top, bottom, left, right = box
    k = (bottom - top) / size
    mid = (left + right) / 2
    out = []
    for i in range(size):
        src_i = min(bottom - 1, top + int(i * k))
        row = []
        for j in range(size):
            src_j = int(mid + (j - size / 2) * k)
            row.append(1 if left <= src_j < right and mask[src_i][src_j] else 0)
        out.append(row)
    return out


def overlap(a, b):
    """intersection over union of two masks of one size. 1.0 for two empty masks."""
    inter = union = 0
    for ra, rb in zip(a, b, strict=True):
        for x, y in zip(ra, rb, strict=True):
            inter += x and y
            union += x or y
    return 1.0 if union == 0 else inter / union


def distinct(masks, same_overlap):
    """how many distinct silhouettes: a mask joins the first group whose first member it overlaps by more
    than same_overlap, else starts a group. returns (count, group index per mask)."""
    heads, groups = [], []
    for m in masks:
        for gi, h in enumerate(heads):
            if overlap(m, h) > same_overlap:
                groups.append(gi)
                break
        else:
            heads.append(m)
            groups.append(len(heads) - 1)
    return len(heads), groups


# part 2, the diagnosis


def flatten(d, pre=""):
    """a nested JSON value as {dotted path: leaf}. list items get [i]."""
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(flatten(v, f"{pre}.{k}" if pre else k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            out.update(flatten(v, f"{pre}[{i}]"))
    else:
        out[pre] = d
    return out


def field_diff(a, b):
    """the dotted paths where two nested values differ, with both sides. a missing path is None."""
    fa, fb = flatten(a), flatten(b)
    return {k: [fa.get(k), fb.get(k)] for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}


def grow_on_length_m(pack_height_cm, scale, factor):
    """the Grower's target length for growing on from the authored oak. the pack's tree is the authored
    skeleton after a Scale node, and the Grower runs before that node, so its own height is the pack
    height over the scale."""
    return round(pack_height_cm / 100.0 / scale * factor, 3)


def diag_poses(cx, cy, height_cm, f):
    """two poses on one tree: side on from -y looking +y, and the same turned 90 degrees, from -x looking
    +x. both at f["distance_per_height"] times the height, at f["z_share"] of the height."""
    d = height_cm * f["distance_per_height"]
    z = height_cm * f["z_share"]
    base = {"fov": f["fov"], "width": f["width"], "height": f["height"]}
    return [
        {"name": "side", "location": {"x": cx, "y": cy - d, "z": z},
         "rotation": {"pitch": 0.0, "yaw": 90.0, "roll": 0.0}, **base},
        {"name": "turned", "location": {"x": cx - d, "y": cy, "z": z},
         "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0}, **base},
    ]


def diag_mesh(case, d, pack_folder, set_folder):
    """the mesh a diag case is measured on: P is the pack oak, O<n> one of part 1's grown oaks, any other
    case its own export in the diag folder. d["borrowed"] maps a case to a mesh an earlier part exported,
    measured again and never exported."""
    if case == "P":
        return f"{pack_folder}/{d['pack_tree']}"
    if case in d.get("borrowed", {}):
        return d["borrowed"][case]
    if case in d["grown_cases"]:
        return f"{set_folder}/{d['grown_cases'][case]}"
    if case in d["cases"]:
        return f"{d['folder']}/{case}"
    raise KeyError(f"no diag case {case}")


def values_off(want, got, tol):
    """the keys whose read back value is not the one set: numbers within tol of the larger of 1 and the
    value, text without case (an enum reads back as its name), anything else equal."""
    off = {}
    for k, w in want.items():
        g = got.get(k)
        if isinstance(w, bool) or isinstance(g, bool):
            # False == 0 in python, so a bool only matches a bool
            same = isinstance(w, bool) and isinstance(g, bool) and w == g
        elif isinstance(w, (int, float)) and isinstance(g, (int, float)):
            same = abs(w - g) <= tol * max(1.0, abs(w))
        elif isinstance(w, str) and isinstance(g, str):
            same = w.lower() == g.lower()
        else:
            same = w == g
        if not same:
            off[k] = [w, g]
    return off


def rel_path(path, root):
    """path with forward slashes, relative to root when under it, so a public note names no local folder."""
    p, r = path.replace("\\", "/"), root.replace("\\", "/").rstrip("/") + "/"
    return p[len(r):] if p.lower().startswith(r.lower()) else p


def result_row(case, run, frames, root):
    """one row of the result table: case, height m, bones, trunk cm, export s, dump path, frame paths.
    run is the case's run record, frames its rows from a frames record or None, paths relative to root."""
    m = (run or {}).get("mesh") or {}

    def num(v, fmt):
        return "none" if v is None else format(v, fmt)

    dump = ((run or {}).get("dump") or {}).get("path")
    shots = [r["tries"][-1]["frame"].get("path") for r in frames or []]
    height = None if m.get("height_cm") is None else m["height_cm"] / 100.0
    return [case, num(height, ".2f"), num(m.get("bones"), ","), num(m.get("trunk_width_cm"), ".1f"),
            num((run or {}).get("export_sec"), ".1f"), rel_path(dump, root) if dump else "none",
            ", ".join(rel_path(p, root) for p in shots if p) or "not taken"]


# part 3, the crown


def percentile(values, q):
    """the q quantile (0 to 1) of values, linear between the two nearest ranks, as numpy's default."""
    if not values:
        raise ValueError("no values")
    v = sorted(values)
    k = (len(v) - 1) * q
    lo = math.floor(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def crown_width_ratio(points, q):
    """crown width over height of a s2s-tree-skeleton/1 tree: twice the q quantile of the points'
    horizontal distance from the root point, over the height (max z minus min z). points are the dump's
    {"parent", "p"} rows, the root is the first with parent -1. None for a flat tree."""
    root = next(p["p"] for p in points if p["parent"] == -1)
    r = [math.hypot(p["p"][0] - root[0], p["p"][1] - root[1]) for p in points]
    z = [p["p"][2] for p in points]
    h = max(z) - min(z)
    return None if h <= 0 else 2 * percentile(r, q) / h


def bounds_width_ratio(mesh):
    """the mesh bounds' width with foliage over its height: the mean of the full x and y widths over the full
    z height, from a measure record's width_x_cm, width_y_cm and height_cm. None when any is missing."""
    x, y, h = mesh.get("width_x_cm"), mesh.get("width_y_cm"), mesh.get("height_cm")
    if x is None or y is None or not h:
        return None
    return (x + y) / 2 / h


def judge_line(stdout):
    """the judge's one PASS or FAIL line for one tree, or None when it printed none or several."""
    lines = [s.strip() for s in stdout.splitlines() if s.startswith(("PASS ", "FAIL "))]
    return lines[0] if len(lines) == 1 else None


def p3_row(case, run, frames, judged, root):
    """one row of part 3's table: case, height m, trunk cm, bones, skeleton width over height, bounds width
    over height, judge line, export s, frame paths. judged is {"line", "width_ratio"} or None."""
    base = result_row(case, run, frames, root)
    j = judged or {}
    w = j.get("width_ratio")
    b = bounds_width_ratio((run or {}).get("mesh") or {})
    return [base[0], base[1], base[3], base[2], "none" if w is None else f"{w:.2f}",
            "none" if b is None else f"{b:.2f}", f"`{j['line']}`" if j.get("line") else "none", base[4],
            base[6]]


def set_columns(grower_sets):
    """seed, cycles, target length m and apical of a set2 case, as table cells, from its grower sets."""
    def cell(key, fmt):
        v = grower_sets.get(key)
        return "none" if v is None else format(v, fmt)

    return [cell("GrowerParams.RandomSeed", "d"), cell("GrowerParams.GrowthCycles", "d"),
            cell("GrowerParams.TrunkGrowth.PlantTargetLength", ".1f"),
            cell("GrowerParams.Phototropism.Apical", ".2f")]


# part 4, the tall trees through the Scale node


def scale_for_height(target_m, rt):
    """Scale_0 for a tree of target height: the base scale 0.95 times the target over the V1 length of 12 m,
    to three places. rt is the real_tree section."""
    return round(rt["scale_base"] * target_m / rt["scale_base_length_m"], 3)


def bechtold_cw_m(dbh_cm, rt):
    """crown width in metres of a northern red oak of that trunk width, Bechtold (2003) equation 4."""
    d_in = dbh_cm / rt["cm_per_in"]
    return (rt["cw_b0_ft"] + rt["cw_b1_ft_per_in"] * d_in) / rt["ft_per_m"]


def fvs_height_m(dbh_cm, rt):
    """height in metres of a northern red oak of that trunk width, FVS Northeast (Wykoff)."""
    d_in = dbh_cm / rt["cm_per_in"]
    return (rt["base_ft"] + math.exp(rt["ht_b0"] + rt["ht_b1"] / (d_in + 1.0))) / rt["ft_per_m"]


def low_limb_share(elevations_deg, floor_deg):
    """the share of limbs whose chord rises less than floor_deg above the horizontal. None for no limbs."""
    if not elevations_deg:
        return None
    return sum(e < floor_deg for e in elevations_deg) / len(elevations_deg)


def ratio(a, b):
    """a over b, None when either is missing or b is zero."""
    return None if a is None or b in (None, 0) else a / b


def count_assembly_nodes(text):
    """the nodes in a Nanite assembly's text form: each carries one PartIndex. 0 for an empty text."""
    return text.count("PartIndex=")


def leaf_density(nodes, bounds_width_m):
    """assembly nodes per square metre of the bounds width squared. None when either is missing or the width
    is not above 0. a number only, no band."""
    if nodes is None or not bounds_width_m or bounds_width_m <= 0:
        return None
    return nodes / (bounds_width_m ** 2)


def set3_row(case, sets, mesh, export_sec, judged, low, frames, nodes=None):
    """one row of part 4's table: case, seed, Scale_0, height m, trunk cm, bones, skeleton W/H, bounds W/H,
    bounds width m, Bechtold width m, width ratio, FVS height m, height ratio, low limb share, leaf density,
    judge line, export s, frames. mesh is the measure record, judged {"line", "width_ratio"}, low a share,
    frames a list of paths, nodes the assembly's node count. every number is real or the word none."""
    rt = sets["rt"]

    def f(v, fmt):
        return "none" if v is None else format(v, fmt)

    h = None if mesh.get("height_cm") is None else mesh["height_cm"] / 100.0
    trunk = mesh.get("trunk_width_cm")
    wx, wy = mesh.get("width_x_cm"), mesh.get("width_y_cm")
    bw = None if wx is None or wy is None else (wx + wy) / 200.0
    cw = None if trunk is None else bechtold_cw_m(trunk, rt)
    fh = None if trunk is None else fvs_height_m(trunk, rt)
    j = judged or {}
    g = sets.get("grower", {})
    ld = leaf_density(nodes, bw)
    return [case, f(g.get("GrowerParams.RandomSeed"), "d"), f((sets.get("scale") or {}).get("Scale"), ".3f"),
            f(h, ".2f"), f(trunk, ".1f"), f(mesh.get("bones"), ","), f(j.get("width_ratio"), ".2f"),
            f(bounds_width_ratio(mesh), ".2f"), f(bw, ".2f"), f(cw, ".2f"), f(ratio(bw, cw), ".2f"),
            f(fh, ".2f"), f(ratio(h, fh), ".2f"), f(low, ".2f"), f(ld, ".2f"),
            f"`{j['line']}`" if j.get("line") else "none", f(export_sec, ".1f"),
            ", ".join(frames) or "not taken"]
