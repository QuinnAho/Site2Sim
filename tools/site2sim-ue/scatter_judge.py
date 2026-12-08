"""the scatter judge, outside the engine: an instance dump held to the package's paint masks and heights.

THE DUMP (the contract with the Unreal half). a JSON file holding one list, one object per stored instance:

    [{"class": "lady_fern", "x": -5120.0, "y": -66000.0, "z": 27410.5}, ...]

class is a class name from build.json's scatter block. x, y, z are the instance's place in level centimetres,
the frame unreal/trees.csv uses: X east, Y south, Z up. z is the instance's pivot. grass classes are not
stored instances and are not in the dump. two dumps from two builds with one seed are compared by place.

four rules, one verdict line:
  weights  99% or more of each class's instances sit where one of its layers' weight is inside the class's
           weight range
  ground   every instance is within 1 m of the ground under it, plus the class's sink_cm
  counts   each stored class holds its budget (density times the patch area where its layers' highest weight,
           read bilinearly, is inside its weight range)
           give or take the larger of budget_tolerance of it and budget_slack_min instances
  repeat   a second dump with the same seed has the same counts and every place within 1 cm

the numbers (99%, 1 m, the tolerance, 1 cm) are s2sue.json's "scatter" block, passed in as cfg. the rules
are pure functions on arrays and dicts. only load_package reads files.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

GRASS = "grass"


def load_package(folder) -> dict:
    """the package's own files: build.json, the paint masks as 0 to 1 floats and the ground height in cm."""
    from PIL import Image

    folder = Path(folder)
    build = json.loads((folder / "unreal" / "build.json").read_text(encoding="utf-8"))

    def png(rel):
        with Image.open(folder / rel) as im:
            return np.asarray(im).copy()

    masks = {p["name"]: png(p["file"]).astype(np.float64) / 255.0 for p in build["paint_layers"]}
    enc = build["height_encoding"]
    raw = png(build["heightmap"]["file"]).astype(np.float64)
    ground = enc["z0_m"] * 100.0 + (raw - enc["mid_value"]) * enc["scale_z"] / enc["steps_per_scale"]
    # one 0 to 1 grid per cover group, the channel its group names in its image
    cover = {}
    gc = build.get("ground_cover")
    if gc:
        images = {f["file"]: png(f["file"]) for f in gc["files"]}
        for g in gc["groups"]:
            cover[g["group"]] = images[g["file"]][..., "rgba".index(g["channel"])].astype(np.float64) / 255.0
    return {"build": build, "masks": masks, "ground_cm": ground, "cover": cover}


def sample(grid: np.ndarray, x_cm, y_cm, origin_cm, scale_cm: float) -> np.ndarray:
    """a bilinear read of a vertex grid (row 0 north) at engine places. nan outside the grid."""
    c = (np.asarray(x_cm, float) - origin_cm[0]) / scale_cm
    r = (np.asarray(y_cm, float) - origin_cm[1]) / scale_cm
    h, w = grid.shape
    out = np.full(c.shape, np.nan)
    inside = (c >= 0) & (c <= w - 1) & (r >= 0) & (r <= h - 1)
    c, r = c[inside], r[inside]
    c0 = np.minimum(np.floor(c).astype(int), w - 2)
    r0 = np.minimum(np.floor(r).astype(int), h - 2)
    fc, fr = c - c0, r - r0
    top = grid[r0, c0] * (1 - fc) + grid[r0, c0 + 1] * fc
    bot = grid[r0 + 1, c0] * (1 - fc) + grid[r0 + 1, c0 + 1] * fc
    out[inside] = top * (1 - fr) + bot * fr
    return out


def _by_class(dump: list[dict]) -> dict[str, np.ndarray]:
    out: dict[str, list] = {}
    for d in dump:
        out.setdefault(d["class"], []).append((d["x"], d["y"], d["z"]))
    return {k: np.array(v, float).reshape(-1, 3) for k, v in out.items()}


def budgets(scatter: dict, masks: dict, origin_cm, scale_cm: float, sub: int,
            extent_cm=None) -> dict[str, float]:
    """stored instances per class: density times the area where the highest weight of its layers, read
    bilinearly the way the engine reads it, is inside the class's weight range. the area is counted on
    sub x sub points per cell over the patch (or extent_cm, the whole landscape, when there is none).
    grass classes are drawn by the engine's grass system and have no budget."""
    patch = scatter.get("patch")
    x0, x1, y0, y1 = ((patch["x_min_cm"], patch["x_max_cm"], patch["y_min_cm"], patch["y_max_cm"]) if patch
                      else extent_cm)
    step = scale_cm / sub
    xs, ys = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(y0, y1, step) + step / 2)
    cell_m2 = (step / 100.0) ** 2
    out = {}
    for c in scatter["classes"]:
        if c["branch"] == GRASS:
            continue
        w = np.max([sample(masks[layer], xs, ys, origin_cm, scale_cm) for layer in c["layers"]], axis=0)
        lo, hi = c["weight"]
        out[c["class"]] = c["density_per_m2"] * float(((w >= lo) & (w <= hi)).sum()) * cell_m2
    return out


def weight_fails(by_class, classes, masks, origin_cm, scale_cm, share_min):
    fails = []
    for c in classes:
        pts = by_class.get(c["class"])
        if pts is None or not len(pts):
            continue
        w = np.max([sample(masks[layer], pts[:, 0], pts[:, 1], origin_cm, scale_cm) for layer in c["layers"]],
                   axis=0)
        lo, hi = c["weight"]
        good = (w >= lo) & (w <= hi)
        share = float(good.sum()) / len(pts)
        if share < share_min:
            fails.append(f"{c['class']}: {share:.1%} of {len(pts)} sit in weight {lo:g} to {hi:g} on "
                         f"{'/'.join(c['layers'])}, want {share_min:.0%}")
    return fails


def ground_fails(by_class, classes, ground_cm, origin_cm, scale_cm, tol_cm):
    fails = []
    for c in classes:
        pts = by_class.get(c["class"])
        if pts is None or not len(pts):
            continue
        g = sample(ground_cm, pts[:, 0], pts[:, 1], origin_cm, scale_cm)
        off = np.abs(pts[:, 2] - g)
        limit = tol_cm + c["sink_cm"]
        bad = ~(off <= limit)
        if bad.any():
            worst = float(np.nanmax(off)) if not np.isnan(off).all() else float("nan")
            fails.append(f"{c['class']}: {int(bad.sum())} of {len(pts)} are off the ground by more than "
                         f"{limit / 100:g} m, worst {worst / 100:.2f} m")
    return fails


def count_fails(by_class, budget, tolerance, slack_min):
    fails = []
    for name, b in budget.items():
        n = len(by_class.get(name, ()))
        slack = max(tolerance * b, slack_min)
        if abs(n - b) > slack:
            fails.append(f"{name}: {n} instances, budget {b:.0f} give or take {slack:.0f}")
    return fails


def repeat_fails(a, b, tol_cm):
    fails = []
    for name in sorted(set(a) | set(b)):
        pa, pb = a.get(name, np.empty((0, 3))), b.get(name, np.empty((0, 3)))
        if len(pa) != len(pb):
            fails.append(f"{name}: {len(pa)} instances, then {len(pb)} on the second build")
            continue
        order_a = np.lexsort((pa[:, 2], pa[:, 1], pa[:, 0]))
        order_b = np.lexsort((pb[:, 2], pb[:, 1], pb[:, 0]))
        d = np.abs(pa[order_a] - pb[order_b]).max() if len(pa) else 0.0
        if d > tol_cm:
            fails.append(f"{name}: places differ by up to {d:.1f} cm between the two builds, want {tol_cm:g}")
    return fails


def plant_classes(build: dict, drawn=()) -> list[dict]:
    """the cover classes the plant branch stores: enabled static rows of the pcg groups, each with its
    group's patch box and the rate the step bakes (the row's density times its knob)."""
    gc = build.get("ground_cover") or {}
    pcg = {g["group"] for g in gc.get("groups", []) if g["route"] == "pcg" and g["group"] not in drawn}
    params = (build.get("scatter") or {}).get("parameters", {})
    return [{**c, "rate": c["density_per_m2"] * params.get(c["density_param"], 1.0)}
            for c in gc.get("classes", []) if c["group"] in pcg and c["enabled"] and c["kind"] == "static"]


def cover_fails(by_class, plants, cover, origin_cm, scale_cm, box_cm, tolerance, slack_min):
    """the cover rule on each plant class: none where its group's map reads 0, and the count within the
    tolerance of its rate times the map summed over the patch. the slack is at least 3 binomial spreads."""
    import cover_judge as CJ  # same folder

    fails = {"zero": [], "counts": []}
    for c in plants:
        grid = cover[c["group"]]
        pts = by_class.get(c["class"], np.empty((0, 3)))
        want = CJ.expected_count(grid, c["rate"], origin_cm, scale_cm, box_cm)
        z = CJ.zero_hits(grid, pts, origin_cm, scale_cm) if len(pts) else 0
        if z:
            fails["zero"].append(f"{c['class']}: {z} of {len(pts)} stand where {c['group']}'s cover is 0")
        f = CJ.count_fail(c["class"], len(pts), want, tolerance, max(slack_min, 3.0 * np.sqrt(want)))
        if f:
            fails["counts"].append(f)
    return fails


def judge(dump: list[dict], pkg: dict, cfg: dict, dump_again: list[dict] | None = None,
          plants: dict | None = None) -> tuple[bool, str]:
    """the verdict line and whether it passes. dump_again is the second build with the same seed, or None
    and then the repeat rule is reported as not run, which is not a pass of that rule. plants says whether the
    plant branch was built ({"on": bool, "replaced": [branch, ...]}), and then the branches it replaced are
    not judged and the cover classes are held to their maps instead of the paint weights."""
    scatter = pkg["build"]["scatter"]
    on = bool(plants and plants.get("on"))
    gone = set(plants.get("replaced", ())) if on else set()
    classes = [c for c in scatter["classes"] if c["branch"] != GRASS and c["branch"] not in gone]
    cover_rows = plant_classes(pkg["build"], plants.get("grass_drawn", ())) if on else []
    known = {c["class"] for c in classes} | {c["class"] for c in cover_rows}
    by = _by_class(dump)
    scale = pkg["build"]["scale_cm"]["x"]
    origin = (pkg["build"]["location_cm"]["x"], pkg["build"]["location_cm"]["y"])
    problems = {"weights": [], "ground": [], "counts": [], "repeat": [], "cover": []}
    for name in sorted(set(by) - known):
        problems["weights"].append(f"{name}: not a stored class in build.json")
    by = {k: v for k, v in by.items() if k in known}
    problems["weights"] += weight_fails(by, classes, pkg["masks"], origin, scale, cfg["weight_share_min"])
    problems["ground"] = ground_fails(by, classes, pkg["ground_cm"], origin, scale, cfg["ground_tol_cm"])
    n = pkg["build"]["landscape"]["vertices"]
    extent = (origin[0], origin[0] + (n - 1) * scale, origin[1], origin[1] + (n - 1) * scale)
    budget = budgets({**scatter, "classes": classes}, pkg["masks"], origin, scale, cfg["budget_subsamples"],
                     extent)
    problems["counts"] = count_fails(by, budget, cfg["budget_tolerance"], cfg["budget_slack_min"])
    if cover_rows:
        patch = scatter.get("patch")
        box = (patch["x_min_cm"], patch["x_max_cm"], patch["y_min_cm"], patch["y_max_cm"]) if patch else None
        cf = cover_fails(by, cover_rows, pkg["cover"], origin, scale, box, cfg["cover_tolerance"],
                         cfg["budget_slack_min"])
        problems["cover"] = cf["zero"]
        problems["counts"] += cf["counts"]
        problems["ground"] += ground_fails(by, cover_rows, pkg["ground_cm"], origin, scale,
                                           cfg["ground_tol_cm"])
    if dump_again is not None:
        again = {k: v for k, v in _by_class(dump_again).items() if k in known}
        problems["repeat"] = repeat_fails(by, again, cfg["repeat_tol_cm"])
    ok = not any(problems.values()) and dump_again is not None
    parts = []
    for rule in ("weights", "ground", "counts", "repeat") + (("cover",) if cover_rows else ()):
        if rule == "repeat" and dump_again is None:
            parts.append("repeat not run")
        elif problems[rule]:
            parts.append(f"{rule} FAIL, {problems[rule][0]}" + (f" (+{len(problems[rule]) - 1})"
                                                              if len(problems[rule]) > 1 else ""))
        else:
            parts.append(f"{rule} ok")
    total = sum(len(v) for v in by.values())
    head = "PASS" if ok else "FAIL"
    return ok, f"{head} scatter: {total} instances in {len(by)} classes, " + ", ".join(parts)
