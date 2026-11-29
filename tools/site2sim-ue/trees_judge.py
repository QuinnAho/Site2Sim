"""the trees judge, outside the engine: an instance dump held to the package's tree table.

THE DUMP (the contract with the Unreal half). a JSON file holding one object:

    {"bounds_m": {"english_oak_a": 17.79, ...},
     "instances": [{"id": 12, "variant": "english_oak_a", "x": -5120.0, "y": -66000.0, "z": 27410.5,
                    "yaw": 143.2, "scale": 1.12, "ground_z": 27425.0}, ...]}

bounds_m is each variant's bounds height with foliage as the engine reads it from the loaded asset, in metres.
an instance is one placed tree: id is its row in unreal/trees.csv, variant a variant name from build.json's
trees block, x, y, z its place in level centimetres (X east, Y south, Z up, z the instance's pivot, the base),
yaw its rotation about Z in degrees, scale its uniform scale, and ground_z the ground traced straight down
at its centre in the built level. two dumps from two builds with one seed are compared by id.

five rules, one verdict line:
  count   the instances equal the rows inside build.json's trees.bounds (the whole table when it is null),
          per variant, and no id is twice
  place   every instance is within place_tol_cm of its row in X, Y and base Z, and yaw_tol_deg of its yaw
  height  the variant's bounds height read in the engine, times the instance's scale, is within
          height_rel_tol of the row's height
  ground  the traced ground at the centre is at or above the base, and no more than ground_over_max_cm above
  repeat  a second dump with the same seed has the same ids, variants and every place within repeat_tol_cm

the numbers are passed in as cfg: place_tol_cm, yaw_tol_deg, height_rel_tol, ground_over_max_cm and
repeat_tol_cm.
the rules are pure functions on arrays and dicts. only load_package reads files.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np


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
    return {"build": build, "rows": rows}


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
    off = np.max(np.abs(np.column_stack([a["x"] - rows["x_cm"][r], a["y"] - rows["y_cm"][r],
                                         a["z"] - rows["base_z_cm"][r]])), axis=1)
    bad = ~(off <= tol_cm)
    if bad.any():
        fails.append(f"{int(bad.sum())} of {len(r)} are off their row by more than {tol_cm:g} cm, worst "
                     f"{float(np.nanmax(off)):.1f} cm")
    d = np.abs((a["yaw"] - rows["yaw_deg"][r] + 180.0) % 360.0 - 180.0)
    badyaw = ~(d <= yaw_tol_deg)
    if badyaw.any():
        fails.append(f"{int(badyaw.sum())} of {len(r)} are turned more than {yaw_tol_deg:g} degrees off "
                     f"their row, worst {float(np.nanmax(d)):.2f}")
    return fails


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
