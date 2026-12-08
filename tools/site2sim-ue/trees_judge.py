"""the trees judge, outside the engine: an instance dump held to the package's tree table.

THE DUMP (the contract with the Unreal half). a JSON file holding one object:

    {"bounds_m": {"english_oak_a": 17.79, ...},
     "instances": [{"id": 12, "variant": "english_oak_a", "x": -5120.0, "y": -66000.0, "z": 27410.5,
                    "yaw": 143.2, "scale": 1.12, "ground_z": 27425.0,
                    "quat": [0.0, 0.0, 0.79, 0.61]}, ...]}

bounds_m is each variant's bounds height with foliage as the engine reads it from the loaded asset, in metres.
an instance is one placed tree: id is its row in unreal/trees.csv, variant a variant name from build.json's
trees block, x, y, z its place in level centimetres (X east, Y south, Z up, z the instance's pivot, the base),
yaw its rotation about Z in degrees, scale its uniform scale, and ground_z the ground traced straight down
at its centre in the built level, quat its rotation (x, y, z, w) in level space. a dump without quat is an
older one: it passes the lean and crown rules only when no tree leans. two dumps from two builds with one
seed are compared by id.

a tree the cliff rule moved (rule n1_moved, with the trunk columns), or one the trunk offset stood off its
crown (trunk_offset or trunk_off_road), stands at trunk_x_cm, trunk_y_cm,
trunk_base_z_cm, spun by its yaw about its own trunk and tilted lean_deg toward its crown top at x_cm, y_cm.
its yaw is read with the tilt undone. a table without the trunk columns has no moved trees.

seven rules, one verdict line:
  count   the instances equal the rows inside build.json's trees.bounds (the whole table when it is null),
          per variant, and no id is twice
  place   every instance is within place_tol_cm of its row in X, Y and base Z (a moved tree's trunk), and
          yaw_tol_deg of its yaw
  lean    every instance's up axis is its row's lean_deg from vertical (0 for a tree that did not move)
          within lean_tol_deg, and a lean of lean_dir_min_deg or more points within lean_dir_tol_deg of the
          row's compass bearing lean_toward_deg
  crown   a moved tree's top, pivot plus its row's height along the up axis, lands within crown_rel_tol
          times that height of its measured top (x_cm, y_cm) across the ground. the top's z is not held,
          since the trunk stands on other ground than the crown top's
  height  the variant's bounds height read in the engine, times the instance's scale, is within
          height_rel_tol of the row's height
  ground  the traced ground at the centre is at or above the base, and no more than ground_over_max_cm above
  repeat  a second dump with the same seed has the same ids, variants and every place within repeat_tol_cm

the numbers are passed in as cfg: place_tol_cm, yaw_tol_deg, lean_tol_deg, lean_dir_tol_deg,
lean_dir_min_deg, crown_rel_tol, height_rel_tol, ground_over_max_cm and repeat_tol_cm.
the rules are pure functions on arrays and dicts. only load_package reads files.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

MOVED = "n1_moved"
# every rule value whose row stands at its trunk and leans: the cliff rule's and the trunk offset's
LEANING = (MOVED, "trunk_offset", "trunk_off_road")
TRUNK = ("trunk_x_cm", "trunk_y_cm", "trunk_base_z_cm")
LEAN = ("lean_deg", "lean_toward_deg")


def load_package(folder) -> dict:
    """the package's own files: build.json and the tree table's columns as arrays."""
    folder = Path(folder)
    build = json.loads((folder / "unreal" / "build.json").read_text(encoding="utf-8"))
    with open(folder / build["trees"]["file"], newline="", encoding="utf-8") as f:
        body = list(csv.DictReader(f))
    rows = {"id": np.array([int(r["id"]) for r in body], dtype=np.int64),
            "variant": np.array([r["variant"] for r in body], dtype=object)}
    for k in ("x_cm", "y_cm", "height_cm", "yaw_deg", "scale", "base_z_cm"):
        rows[k] = np.array([float(r[k]) for r in body], dtype=np.float64)
    if body and all(k in body[0] for k in (*TRUNK, *LEAN, "rule")):
        for k in (*TRUNK, *LEAN):
            rows[k] = np.array([float(r[k]) if r[k] else np.nan for r in body], dtype=np.float64)
        rows["rule"] = np.array([r["rule"] for r in body], dtype=object)
    return {"build": build, "rows": rows}


def moved(rows: dict) -> np.ndarray:
    """which rows stand at their trunk: the cliff rule's moved ones and the trunk offset's. none in a table
    without the trunk columns."""
    if "rule" not in rows:
        return np.zeros(len(rows["id"]), dtype=bool)
    return np.isin(rows["rule"], LEANING) & ~np.isnan(rows["trunk_x_cm"])


def want_place(rows: dict) -> np.ndarray:
    """(n, 3) where each row's instance stands: the trunk for a moved tree, else its own place."""
    xyz = np.column_stack([rows["x_cm"], rows["y_cm"], rows["base_z_cm"]])
    m = moved(rows)
    if m.any():
        xyz[m] = np.column_stack([rows[k][m] for k in TRUNK])
    return xyz


def want_lean(rows: dict) -> np.ndarray:
    """each row's lean in degrees, 0 for a tree that did not move."""
    m = moved(rows)
    return np.where(m, np.nan_to_num(rows["lean_deg"]), 0.0) if m.any() else np.zeros(len(m))


def rotate(q: np.ndarray, v) -> np.ndarray:
    """v turned by each quaternion (x, y, z, w), as FQuat::RotateVector."""
    u, w = q[:, :3], q[:, 3:4]
    v = np.broadcast_to(np.asarray(v, dtype=np.float64), u.shape)
    t = 2.0 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def axes(q: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """each rotation's up axis, its lean from vertical in degrees, and its spin: the heading of its forward
    axis once the tilt that took Z to up is undone, the yaw about its own trunk."""
    up = rotate(q, (0.0, 0.0, 1.0))
    fwd = rotate(q, (1.0, 0.0, 0.0))
    lean = np.degrees(np.arccos(np.clip(up[:, 2], -1.0, 1.0)))
    k = np.column_stack([up[:, 1], -up[:, 0], np.zeros(len(up))])  # up x Z, its length the sine of the lean
    s = np.linalg.norm(k, axis=1)
    k = np.where(s[:, None] > 1e-12, k / np.where(s > 1e-12, s, 1.0)[:, None], 0.0)
    c = up[:, 2:3]
    f0 = fwd * c + np.cross(k, fwd) * s[:, None] + k * np.sum(k * fwd, axis=1, keepdims=True) * (1.0 - c)
    return up, lean, np.degrees(np.arctan2(f0[:, 1], f0[:, 0]))


def inside(rows: dict, bounds: dict | None) -> np.ndarray:
    """which rows stand inside the trees block's box. a null box is the whole table."""
    if not bounds:
        return np.ones(len(rows["id"]), dtype=bool)
    return ((rows["x_cm"] >= bounds["x_min_cm"]) & (rows["x_cm"] < bounds["x_max_cm"])
            & (rows["y_cm"] >= bounds["y_min_cm"]) & (rows["y_cm"] < bounds["y_max_cm"]))


def _arrays(instances: list[dict]) -> dict:
    n = len(instances)
    out = {"id": np.array([d["id"] for d in instances], dtype=np.int64),
           "variant": np.array([d["variant"] for d in instances], dtype=object)}
    for k in ("x", "y", "z", "yaw", "scale", "ground_z"):
        out[k] = np.array([d.get(k, np.nan) for d in instances], dtype=np.float64).reshape(n)
    out["quat"] = np.array([d.get("quat") or [np.nan] * 4 for d in instances], dtype=np.float64).reshape(n, 4)
    return out


def count_fails(inst: dict, rows: dict, bounds: dict | None) -> list[str]:
    fails = []
    want = rows["variant"][inside(rows, bounds)]
    for v in sorted(set(want.tolist()) | set(inst["variant"].tolist())):
        w, g = int((want == v).sum()), int((inst["variant"] == v).sum())
        if w != g:
            fails.append(f"{v}: {g} instances, the table has {w} rows inside the bounds")
    dup = len(inst["id"]) - len(set(inst["id"].tolist()))
    if dup:
        fails.append(f"{dup} ids are placed more than once")
    return fails


def _match(inst: dict, rows: dict) -> tuple[np.ndarray, np.ndarray]:
    """for each instance the index of its row, and whether it has one."""
    index = {int(i): k for k, i in enumerate(rows["id"])}
    at = np.array([index.get(int(i), -1) for i in inst["id"]], dtype=np.int64)
    return at, at >= 0


def place_fails(inst: dict, rows: dict, tol_cm: float, yaw_tol_deg: float) -> list[str]:
    at, has = _match(inst, rows)
    fails = []
    if not has.all():
        fails.append(f"{int((~has).sum())} instances have no row, first id {int(inst['id'][np.argmin(has)])}")
    a = {k: v[has] for k, v in inst.items()}
    r = at[has]
    if not len(r):
        return fails
    off = np.max(np.abs(np.column_stack([a["x"], a["y"], a["z"]]) - want_place(rows)[r]), axis=1)
    bad = ~(off <= tol_cm)
    if bad.any():
        fails.append(f"{int(bad.sum())} of {len(r)} are off their row by more than {tol_cm:g} cm, worst "
                     f"{float(np.nanmax(off)):.1f} cm")
    # a moved tree's yaw is its spin about its own trunk, read with its tilt undone
    yaw = a["yaw"].copy()
    spun = moved(rows)[r] & ~np.isnan(a["quat"][:, 0])
    if spun.any():
        yaw[spun] = axes(a["quat"][spun])[2]
    d = np.abs((yaw - rows["yaw_deg"][r] + 180.0) % 360.0 - 180.0)
    badyaw = ~(d <= yaw_tol_deg)
    if badyaw.any():
        fails.append(f"{int(badyaw.sum())} of {len(r)} are turned more than {yaw_tol_deg:g} degrees off "
                     f"their row, worst {float(np.nanmax(d)):.2f}")
    return fails


def lean_fails(inst: dict, rows: dict, tol_deg: float, dir_tol_deg: float, dir_min_deg: float) -> list[str]:
    at, has = _match(inst, rows)
    q, r = inst["quat"][has], at[has]
    want = want_lean(rows)[r]
    got = ~np.isnan(q[:, 0])
    fails = []
    blind = ~got & (want > 0.0)
    if blind.any():
        fails.append(f"{int(blind.sum())} leaning trees have no rotation in the dump")
    if not got.any():
        return fails
    up, lean, _ = axes(q[got])
    want, r = want[got], r[got]
    off = np.abs(lean - want)
    bad = ~(off <= tol_deg)
    if bad.any():
        fails.append(f"{int(bad.sum())} of {len(want)} lean more than {tol_deg:g} degrees off their row, "
                     f"worst {float(np.nanmax(off)):.2f}")
    aim = want >= dir_min_deg
    if aim.any():
        # the up axis's compass bearing, level X east and Y south
        bearing = np.degrees(np.arctan2(up[aim, 0], -up[aim, 1])) % 360.0
        d = np.abs((bearing - rows["lean_toward_deg"][r][aim] + 180.0) % 360.0 - 180.0)
        badd = ~(d <= dir_tol_deg)
        if badd.any():
            fails.append(f"{int(badd.sum())} of {int(aim.sum())} lean more than {dir_tol_deg:g} degrees off "
                         f"their bearing, worst {float(np.nanmax(d)):.1f}")
    return fails


def crown_fails(inst: dict, rows: dict, rel_tol: float) -> list[str]:
    at, has = _match(inst, rows)
    m = moved(rows)[at[has]]
    if not m.any():
        return []
    r = at[has][m]
    q = inst["quat"][has][m]
    up = np.tile([0.0, 0.0, 1.0], (len(r), 1))  # a tree with no rotation in the dump is read upright
    got = ~np.isnan(q[:, 0])
    if got.any():
        up[got] = axes(q[got])[0]
    h = rows["height_cm"][r]
    top = np.column_stack([inst["x"][has][m], inst["y"][has][m]]) + h[:, None] * up[:, :2]
    off = np.hypot(top[:, 0] - rows["x_cm"][r], top[:, 1] - rows["y_cm"][r]) / h
    bad = ~(off <= rel_tol)
    if not bad.any():
        return []
    return [f"{int(bad.sum())} of {len(r)} moved trees have their top more than {rel_tol:.0%} of their "
            f"height off the measured top, worst {float(np.nanmax(off)):.1%}"]


def height_fails(inst: dict, rows: dict, bounds_m: dict, rel_tol: float) -> list[str]:
    at, has = _match(inst, rows)
    fails = []
    unknown = [v for v in set(inst["variant"].tolist()) if v not in bounds_m]
    if unknown:
        fails.append(f"no bounds height read for {', '.join(sorted(unknown))}")
    b = np.array([bounds_m.get(v, np.nan) for v in inst["variant"]])[has]
    got = b * inst["scale"][has]
    want = rows["height_cm"][at[has]] / 100.0
    err = np.abs(got - want) / want
    bad = ~(err <= rel_tol) & ~np.isnan(b)
    if bad.any():
        i = int(np.argmax(bad))
        fails.append(f"{int(bad.sum())} of {len(want)} are not the row's height to {rel_tol:.0%}, worst "
                     f"{float(np.nanmax(err)):.1%}, first {got[i]:.2f} m for {want[i]:.2f} m")
    return fails


def ground_fails(inst: dict, over_max_cm: float) -> list[str]:
    over = inst["ground_z"] - inst["z"]
    under = ~(over >= 0.0)
    high = ~(over <= over_max_cm) & ~under
    fails = []
    if under.any():
        fails.append(f"{int(under.sum())} of {len(over)} have their base above the traced ground, worst "
                     f"{float(np.nanmax(-over)) / 100:.2f} m")
    if high.any():
        fails.append(f"{int(high.sum())} of {len(over)} are sunk more than {over_max_cm / 100:g} m under the "
                     f"traced ground, worst {float(np.nanmax(over)) / 100:.2f} m")
    return fails


def repeat_fails(a: dict, b: dict, tol_cm: float) -> list[str]:
    if len(a["id"]) != len(b["id"]):
        return [f"{len(a['id'])} instances, then {len(b['id'])} on the second build"]
    oa, ob = np.argsort(a["id"], kind="stable"), np.argsort(b["id"], kind="stable")
    if not (a["id"][oa] == b["id"][ob]).all():
        return ["the two builds place different ids"]
    if not (a["variant"][oa] == b["variant"][ob]).all():
        return ["the two builds give a tree a different variant"]
    d = np.abs(np.column_stack([a[k][oa] - b[k][ob] for k in ("x", "y", "z")]))
    worst = float(np.nanmax(d)) if d.size else 0.0
    if worst <= tol_cm:
        return []
    return [f"places differ by up to {worst:.1f} cm between the two builds, want {tol_cm:g}"]


def judge(dump: dict, pkg: dict, cfg: dict, dump_again: dict | None = None) -> tuple[bool, str]:
    """the verdict line and whether it passes. dump_again is the second build with the same seed, or None and
    then the repeat rule is reported as not run, which is not a pass of that rule."""
    inst = _arrays(dump["instances"])
    rows, bounds = pkg["rows"], pkg["build"]["trees"].get("bounds")
    again = None if dump_again is None else _arrays(dump_again["instances"])
    problems = {
        "count": count_fails(inst, rows, bounds),
        "place": place_fails(inst, rows, cfg["place_tol_cm"], cfg["yaw_tol_deg"]),
        "lean": lean_fails(inst, rows, cfg["lean_tol_deg"], cfg["lean_dir_tol_deg"], cfg["lean_dir_min_deg"]),
        "crown": crown_fails(inst, rows, cfg["crown_rel_tol"]),
        "height": height_fails(inst, rows, dump["bounds_m"], cfg["height_rel_tol"]),
        "ground": ground_fails(inst, cfg["ground_over_max_cm"]),
        "repeat": [] if again is None else repeat_fails(inst, again, cfg["repeat_tol_cm"]),
    }
    ok = not any(problems.values()) and dump_again is not None
    parts = []
    for rule, found in problems.items():
        if rule == "repeat" and dump_again is None:
            parts.append("repeat not run")
        elif found:
            parts.append(f"{rule} FAIL, {found[0]}" + (f" (+{len(found) - 1})" if len(found) > 1 else ""))
        else:
            parts.append(f"{rule} ok")
    kinds = len(set(inst["variant"].tolist()))
    head = "PASS" if ok else "FAIL"
    return ok, f"{head} trees: {len(inst['id'])} instances in {kinds} variants, " + ", ".join(parts)
