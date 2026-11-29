"""the tree form judge, outside the engine: does a branch skeleton follow nature's rules.

INPUTS, both read into one Tree (metres, Z up, positions relative to the base, a parent index per point):
  a skeleton dump, {"schema": "s2s-tree-skeleton/1", "tree": name, "source": "bones" | "growth_json",
                    "units": "m", "up": "z",
                    "points": [{"id", "parent", "p": [x, y, z], "r": metres or null}]}
  a PVE growth json (the engine's sample files): positions in metres with Y up, so Y and Z are swapped,
  radius in pscale. a branch is a list of points, and its first point sits on top of a point of the parent
  branch (same position, the parent's bud number is branchSourceBudNumber), so that point is its parent.

BRANCH ORDER. at a junction the child that continues keeps the parent's order (largest radius when radii
exist, else the largest subtree length), the others get order + 1. the trunk is order 0.

THE MEASURES T1 to T8 (docs/03 - Research/Tree Form Rules.md) are pure functions on a Structure. each returns
numbers, never a verdict. judge() holds the numbers against a band per measure and gives one line.
"major" branches are those with a path length of at least params.min_branch_len_frac of the tree height, so
twigs do not decide the chord, first branch and azimuth numbers.
only load_dump, load_growth_json and main read files. every design number comes in as params or bands.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SCHEMA = "s2s-tree-skeleton/1"

# which unit family each banded measure is in, so the baseline knows its margin floor and clip
UNITS = {
    "t1_down_o1": "share", "t1_down_o2": "share", "t1_chord_down_o1": "share", "t1_chord_down_o2": "share",
    "t1_elev_o1": "deg", "t1_elev_o2": "deg",
    "t2_s_median": "ratio", "t2_s_p90": "ratio",
    "t3_taper_viol": "share", "t3_child_thicker": "share",
    "t4_mean_o1": "deg", "t4_std_o1": "deg", "t4_mean_o2": "deg",
    "t5_ratio_o1": "ratio", "t5_ratio_o2": "ratio", "t5_a": "ratio",
    "t6_first_branch": "ratio", "t6_widest_h": "ratio",
    "t8_resultant": "ratio",
}

SIGNED = ("t1_elev_o1", "t1_elev_o2")   # the only banded numbers that can be below zero


@dataclass
class Tree:
    name: str
    source: str
    pos: np.ndarray            # (n, 3) metres, Z up
    parent: np.ndarray         # (n,) index, -1 for a root
    radius: np.ndarray | None  # (n,) metres, or None when the source has none


# ---------------------------------------------------------------- readers

def load_dump(path) -> Tree:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA:
        raise ValueError(f"{path}: schema is {d.get('schema')!r}, want {SCHEMA}")
    pts = d["points"]
    index = {p["id"]: i for i, p in enumerate(pts)}
    if len(index) != len(pts):
        raise ValueError(f"{path}: duplicate point ids")
    parent = np.array([index[p["parent"]] if p["parent"] != -1 else -1 for p in pts], dtype=np.int64)
    pos = np.array([p["p"] for p in pts], dtype=np.float64)
    r = [p.get("r") for p in pts]
    radius = None if any(v is None for v in r) else np.array(r, dtype=np.float64)
    return Tree(d.get("tree", Path(path).stem), d.get("source", "bones"), pos, parent, radius)


def tree_from_growth(d: dict, name: str) -> Tree:
    """a PVE growth json (already parsed) as a Tree. Y and Z swapped, no axis negated."""
    raw = np.array(d["points"]["positions"], dtype=np.float64)
    pos = raw[:, [0, 2, 1]]
    attrs = d["points"]["attributes"]
    radius = np.array(attrs["pscale"]["values"], dtype=np.float64)
    bud = np.array(attrs["budNumber"]["values"], dtype=np.int64)
    prims = d["primitives"]["points"]
    pa = d["primitives"]["attributes"]
    number = pa["branchNumber"]["values"]
    parent_number = pa["branchParentNumber"]["values"]
    source_bud = pa["branchSourceBudNumber"]["values"]
    row_of = {num: i for i, num in enumerate(number)}
    parent = np.full(len(pos), -1, dtype=np.int64)
    for i, pts in enumerate(prims):
        for a, b in zip(pts[:-1], pts[1:], strict=True):
            parent[b] = a
        host = row_of.get(parent_number[i])
        if host is None or host == i or not pts:
            continue
        cand = np.array(prims[host], dtype=np.int64)
        same = cand[bud[cand] == source_bud[i]]
        if len(same) == 0:
            same = cand
        gap = np.linalg.norm(pos[same] - pos[pts[0]], axis=1)
        parent[pts[0]] = same[int(np.argmin(gap))]
    roots = np.flatnonzero(parent < 0)
    if len(roots):
        pos = pos - pos[roots[0]]
    return Tree(name, "growth_json", pos, parent, radius)


def load_growth_json(path) -> Tree:
    path = Path(path)
    return tree_from_growth(json.loads(path.read_text(encoding="utf-8")), path.stem)


# ---------------------------------------------------------------- structure

@dataclass
class Structure:
    tree: Tree
    params: dict
    kids: list
    topo: list
    seglen: np.ndarray
    order: np.ndarray
    branches: list     # dicts: order, base (junction point), nodes (chain), length
    branch_of: np.ndarray
    height: float


def structure(tree: Tree, params: dict) -> Structure:
    par = tree.parent
    n = len(par)
    kids = [[] for _ in range(n)]
    topo = [int(i) for i in np.flatnonzero(par < 0)]
    for i in range(n):
        if par[i] >= 0:
            kids[par[i]].append(i)
    for i in topo:                       # grows while it is walked, a breadth first order
        topo.extend(kids[i])
    if len(topo) != n:
        raise ValueError(f"{tree.name}: {n - len(topo)} points are not reachable from a root")
    seglen = np.zeros(n)
    has = par >= 0
    seglen[has] = np.linalg.norm(tree.pos[has] - tree.pos[par[has]], axis=1)
    sub = seglen.copy()
    for i in reversed(topo):
        if par[i] >= 0:
            sub[par[i]] += sub[i]
    rad = tree.radius
    order = np.zeros(n, dtype=np.int64)
    for p in topo:
        ks = kids[p]
        if not ks:
            continue
        cont = max(ks, key=lambda c: (rad[c] if rad is not None else 0.0, sub[c]))
        for c in ks:
            order[c] = order[p] + (0 if c == cont else 1)

    def chain(c):
        nodes = [c]
        while True:
            nxt = [k for k in kids[nodes[-1]] if order[k] == order[c]]
            if not nxt:
                return nodes
            nodes.append(nxt[0])

    branches = []
    for r in np.flatnonzero(par < 0):
        for k in kids[r]:
            if order[k] == 0:
                branches.append({"order": 0, "base": int(r), "nodes": chain(k)})
    for c in range(n):
        if par[c] >= 0 and order[c] > order[par[c]]:
            branches.append({"order": int(order[c]), "base": int(par[c]), "nodes": chain(c)})
    branch_of = np.full(n, -1, dtype=np.int64)
    for bi, b in enumerate(branches):
        b["length"] = float(seglen[b["nodes"]].sum())
        branch_of[b["nodes"]] = bi
    z = tree.pos[:, 2]
    height = float(z.max() - z[topo[0]]) if n else 0.0
    return Structure(tree, params, kids, topo, seglen, order, branches, branch_of, height)


def major(s: Structure, order: int) -> list:
    """the branches of one order long enough to count (and with a chord that is not a point)."""
    eps = s.params["eps_m"]
    floor = s.params["min_branch_len_frac"] * s.height
    out = []
    for b in s.branches:
        if b["order"] != order or b["length"] < floor:
            continue
        chord = s.tree.pos[b["nodes"][-1]] - s.tree.pos[b["base"]]
        if np.linalg.norm(chord) > eps:
            out.append((b, chord))
    return out


# ---------------------------------------------------------------- measures

def _share(num, den):
    return None if den <= 0 else float(num / den)


def measure_t1(s: Structure) -> dict:
    """T1 direction by order: down share of length, mean elevation (deg, by length), chords pointing down."""
    t = s.tree
    has = t.parent >= 0
    ok = has & (s.seglen > s.params["eps_m"])
    idx = np.flatnonzero(ok)
    ln = s.seglen[idx]
    dz = t.pos[idx, 2] - t.pos[t.parent[idx], 2]
    od = s.order[idx]
    k = int(s.order.max()) + 1
    tot = np.bincount(od, weights=ln, minlength=k)
    down = np.bincount(od[dz < 0], weights=ln[dz < 0], minlength=k)
    elev = np.degrees(np.arcsin(np.clip(dz / ln, -1, 1)))
    eavg = np.bincount(od, weights=ln * elev, minlength=k)
    by_down = [_share(down[i], tot[i]) for i in range(k)]
    by_elev = [None if tot[i] <= 0 else float(eavg[i] / tot[i]) for i in range(k)]
    out = {"by_order_down": by_down, "by_order_elev": by_elev}
    for o in (1, 2):
        out[f"t1_down_o{o}"] = by_down[o] if o < k else None
        out[f"t1_elev_o{o}"] = by_elev[o] if o < k else None
        chords = major(s, o)
        if chords:
            e = [math.degrees(math.asin(max(-1.0, min(1.0, c[2] / np.linalg.norm(c))))) for _, c in chords]
            out[f"t1_chord_down_o{o}"] = float(np.mean([v < 0 for v in e]))
        else:
            out[f"t1_chord_down_o{o}"] = None
        out[f"n_chords_o{o}"] = len(chords)
    return out


def junction_ratios(s: Structure) -> list:
    """S = sum(r_child^2) / r_parent^2 at each junction of two or more children. needs radii."""
    r = s.tree.radius
    return [float(sum(r[c] ** 2 for c in ks) / r[p] ** 2)
            for p, ks in enumerate(s.kids) if len(ks) >= 2 and r[p] > 0]


def measure_t2(s: Structure) -> dict:
    """T2 pipe model. none without radii."""
    if s.tree.radius is None:
        return {"t2_s_median": None, "t2_s_p90": None, "n_junctions": 0}
    v = junction_ratios(s)
    if not v:
        return {"t2_s_median": None, "t2_s_p90": None, "n_junctions": 0}
    return {"t2_s_median": float(np.median(v)), "t2_s_p90": float(np.percentile(v, 90)),
            "n_junctions": len(v)}


def measure_t3(s: Structure) -> dict:
    """T3 taper: share of chain steps where the radius rises past the slack, and of junction children thicker
    than their parent. none without radii."""
    r = s.tree.radius
    if r is None:
        return {"t3_taper_viol": None, "t3_child_thicker": None}
    par = s.tree.parent
    slack = 1.0 + s.params["taper_slack"]
    tol = 1.0 + s.params["junction_tol"]
    steps = [c for c in range(len(par)) if par[c] >= 0 and s.order[c] == s.order[par[c]] and r[par[c]] > 0]
    rising = sum(1 for c in steps if r[c] > slack * r[par[c]])
    kid = [c for p, ks in enumerate(s.kids) if len(ks) >= 2 for c in ks]
    thick = sum(1 for c in kid if r[c] > tol * r[par[c]])
    return {"t3_taper_viol": _share(rising, len(steps)), "t3_child_thicker": _share(thick, len(kid))}


def _dir_from(s: Structure, a: int, nodes) -> np.ndarray | None:
    """direction from point a to the first of nodes that is not on top of it."""
    for q in nodes:
        d = s.tree.pos[q] - s.tree.pos[a]
        if np.linalg.norm(d) > s.params["eps_m"]:
            return d
    return None


def branch_angles(s: Structure) -> dict:
    """angle in degrees between each branch's first real segment and the parent's segment arriving at the
    junction, by the branch's order."""
    t = s.tree
    out: dict = {}
    for b in s.branches:
        if b["order"] == 0:
            continue
        p = b["base"]
        d1 = _dir_from(s, p, b["nodes"])
        q = int(t.parent[p])
        up = []
        while q >= 0:
            up.append(q)
            q = int(t.parent[q])
        d0 = _dir_from(s, p, up)
        if d1 is None or d0 is None:
            continue
        d0 = -d0                         # from the parent's earlier point into the junction
        cos = float(np.dot(d0, d1) / (np.linalg.norm(d0) * np.linalg.norm(d1)))
        out.setdefault(b["order"], []).append(math.degrees(math.acos(max(-1.0, min(1.0, cos)))))
    return out


def measure_t4(s: Structure) -> dict:
    a = branch_angles(s)
    o1, o2 = a.get(1, []), a.get(2, [])
    return {"t4_mean_o1": float(np.mean(o1)) if o1 else None, "t4_std_o1": float(np.std(o1)) if o1 else None,
            "t4_mean_o2": float(np.mean(o2)) if o2 else None}


def measure_t5(s: Structure) -> dict:
    """T5 length ratios child / parent branch by order, and the exponent a in L = k * d^a (radii only)."""
    ratios: dict = {}
    for b in s.branches:
        if b["order"] == 0:
            continue
        host = s.branches[s.branch_of[b["base"]]] if s.branch_of[b["base"]] >= 0 else None
        if host is None or host["length"] <= 0:
            continue
        ratios.setdefault(b["order"], []).append(b["length"] / host["length"])
    out = {f"t5_ratio_o{o}": (float(np.mean(ratios[o])) if o in ratios else None) for o in (1, 2)}
    out["t5_a"] = None
    r = s.tree.radius
    if r is not None:
        pairs = [(2 * r[b["nodes"][0]], b["length"]) for b in s.branches
                 if b["order"] >= 1 and b["length"] > 0 and r[b["nodes"][0]] > 0]
        if len(pairs) >= s.params["min_fit_branches"]:
            d, ln = np.log([p[0] for p in pairs]), np.log([p[1] for p in pairs])
            if np.ptp(d) > 0:
                out["t5_a"] = float(np.polyfit(d, ln, 1)[0])
    return out


def measure_t6(s: Structure) -> dict:
    """T6 crown: lowest major order 1 branch height over tree height, and the widest point height."""
    t = s.tree
    h = s.height
    if h <= 0:
        return {"t6_first_branch": None, "t6_widest_h": None}
    z0 = t.pos[s.topo[0], 2]
    o1 = major(s, 1)
    first = min(((t.pos[b["base"], 2] - z0) / h for b, _ in o1), default=None)
    rad = np.hypot(t.pos[:, 0] - t.pos[s.topo[0], 0], t.pos[:, 1] - t.pos[s.topo[0], 1])
    widest = float((t.pos[int(np.argmax(rad)), 2] - z0) / h)
    return {"t6_first_branch": None if first is None else float(first), "t6_widest_h": widest}


def measure_t8(s: Structure) -> dict:
    """T8 azimuth spread of major order 1 branches: resultant length, 0 is spread evenly, 1 is one side."""
    az = [math.atan2(c[1], c[0]) for _, c in major(s, 1) if math.hypot(c[0], c[1]) > s.params["eps_m"]]
    if len(az) < s.params["min_azimuth_branches"]:
        return {"t8_resultant": None, "n_azimuth": len(az)}
    return {"t8_resultant": float(math.hypot(np.mean(np.cos(az)), np.mean(np.sin(az)))), "n_azimuth": len(az)}


def measure_tree(tree: Tree, params: dict) -> dict:
    """every measure of one tree in one dict. the keys in UNITS are the banded ones, the rest is context."""
    s = structure(tree, params)
    m: dict = {"name": tree.name, "source": tree.source, "points": len(tree.parent),
               "branches": len(s.branches), "max_order": int(s.order.max()) if len(s.order) else 0,
               "height_m": s.height, "has_radius": tree.radius is not None}
    for f in (measure_t1, measure_t2, measure_t3, measure_t4, measure_t5, measure_t6, measure_t8):
        m.update(f(s))
    return m


# ---------------------------------------------------------------- judge

def group_of(name: str, bands: dict) -> str | None:
    """the species group of a tree name. group_map is an ordered list of [key, group]: the first key found in
    the lowercased name wins, so a specific key (sapling, dead, cypress) sits above the generic /tree_.
    a plain dict is read in its own order."""
    low = name.lower()
    rules = bands["group_map"]
    for key, group in (rules.items() if isinstance(rules, dict) else rules):
        if key in low:
            return group
    return None


def _median(rows: list, key: str):
    v = [r[key] for r in rows if r.get(key) is not None and not math.isnan(r[key])]
    return (float(np.median(v)), len(v)) if v else (None, 0)


def source_check(rows: list, bands: dict, cfg: dict) -> dict:
    """do bones and growth json measure a species alike. pure.
    rows: measure dicts with name, source ("bones" or "growth_json"), group. bands: group -> measure -> lo/hi.
    cfg: {"max_share_of_band", "species": {label: {"samples": key, "packs": key}}}, keys are lowercase
    substrings of the tree name.
    per measure and species: the median from each source and the gap as a share of the group's band width.
    status is ok, no_radius (bones have none), no_band, or pending (a side has no tree yet).
    a measure is mixable when every ok species is under the limit and at least one is ok.
    pending is not a fail."""
    limit = cfg["max_share_of_band"]
    out: dict = {"max_share_of_band": limit, "species": {}, "mixable": {}}
    for label, keys in cfg["species"].items():
        bones = [r for r in rows if r["source"] == "bones" and keys["packs"] in r["name"].lower()]
        js = [r for r in rows if r["source"] != "bones" and keys["samples"] in r["name"].lower()]
        per = {"trees_bones": len(bones), "trees_json": len(js), "measures": {}}
        group = (js or bones or [{}])[0].get("group")
        for key in UNITS:
            mb, nb = _median(bones, key)
            mj, nj = _median(js, key)
            band = bands.get(group, {}).get(key)
            if not bones or not js:
                st = "pending"
            elif mj is not None and mb is None:
                st = "no_radius"
            elif mb is None or mj is None:
                st = "pending"
            elif band is None or band["hi"] <= band["lo"]:
                st = "no_band"
            else:
                st = "ok"
            e = {"status": st, "bones": mb, "json": mj}
            if st == "ok":
                e["diff_share"] = abs(mb - mj) / (band["hi"] - band["lo"])
            per["measures"][key] = e
        out["species"][label] = per
    for key in UNITS:
        es = [p["measures"][key] for p in out["species"].values()]
        ok = [e for e in es if e["status"] == "ok"]
        if ok:
            out["mixable"][key] = all(e["diff_share"] < limit for e in ok)
        elif any(e["status"] == "no_radius" for e in es):
            out["mixable"][key] = False
        else:
            out["mixable"][key] = None
    return out


def judge(name: str, m: dict, band: dict) -> tuple[bool, str]:
    """one PASS or FAIL line. band maps a measure to {"lo", "hi"}. a measure the tree lacks is skipped."""
    bad, used = [], 0
    for key, b in band.items():
        v = m.get(key)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            continue
        used += 1
        if v < b["lo"] or v > b["hi"]:
            bad.append(f"{key.split('_')[0].upper()} {key}={v:.3g} outside {b['lo']:.3g}..{b['hi']:.3g}")
    if bad:
        return False, f"FAIL {name}: " + "; ".join(bad)
    return True, f"PASS {name}: {used} measures inside their bands"


def main(argv=None) -> int:
    """tree_form.py info <file>...   points, branches, max order, height.
    tree_form.py judge <bands.json> <group> <file>...   one line per tree, exit 0 only when all pass."""
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] not in ("info", "judge"):
        print(main.__doc__)
        return 2
    cmd = a[0]
    bands = None
    group = None
    if cmd == "judge":
        bands = json.loads(Path(a[1]).read_text(encoding="utf-8"))
        group, files = a[2], a[3:]
    else:
        files = a[1:]
    if bands is None:
        bands = json.loads((Path(__file__).parent / "tree_form_bands.json").read_text("utf-8"))
    params = bands["params"]
    allok = True
    for f in files:
        tree = load_growth_json(f) if f.endswith(".json") and _is_growth(f) else load_dump(f)
        m = measure_tree(tree, params)
        if cmd == "info":
            print(f"{tree.name}: points {m['points']}, branches {m['branches']}, max order {m['max_order']}, "
                  f"height {m['height_m']:.2f} m, t1 down o1 {m['t1_down_o1']}, elev o1 {m['t1_elev_o1']}")
        else:
            ok, line = judge(tree.name, m, bands["bands"][group])
            allok &= ok
            print(line)
    return 0 if allok else 1


def _is_growth(path) -> bool:
    with open(path, encoding="utf-8") as fh:
        return '"schema"' not in fh.read(400)


if __name__ == "__main__":
    sys.exit(main())


def bones_only(check: dict) -> list[str]:
    """the measures whose band must come from bones alone: bones and growth json both measured them and
    disagree. grown trees are judged from their bones, so their band follows the bones. a measure bones
    cannot take (no radius) keeps its growth json band. pure."""
    out = []
    for key, mixable in check["mixable"].items():
        measured = any(p["measures"][key]["status"] == "ok" for p in check["species"].values())
        if mixable is False and measured:
            out.append(key)
    return out

