"""lane gg block 2 part c, the cost rows read and judged, pure, no unreal. used by gg_fixture_mcp.py.

profile()   one GPU profiler capture (the engine's PerfToolset TriggerGPUProfile answer, a tree of
            {Name, InclusiveMs, Children}) to the graphics queue's total, its biggest nodes, and the passes
            one level under the scene render (part e).
median_passes()  each pass's median over a row's captures.
over()      each cost row's GPU ms over the same session's floor (the median of the grass off rows in the same
            post state, a row with none is void).
proof()     the measure's proof: off and on in turn, n times each, on a load known to be heavy. it passes
            when every on row reads over the floor by at least min_over_ms and the repeats of each side agree
            within repeat_tol of their mean. the numbers are in gg_cost.json.
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def tuning():
    return json.loads((HERE / "gg_cost.json").read_text(encoding="utf-8"))


def _roots(answer):
    """the list of queue roots inside a tool answer, wherever the registry put it."""
    if isinstance(answer, str):
        try:
            answer = json.loads(answer)
        except ValueError:
            return []
    if isinstance(answer, list):
        if answer and all(isinstance(x, dict) and "InclusiveMs" in x for x in answer):
            return answer
        for x in answer:
            got = _roots(x)
            if got:
                return got
    if isinstance(answer, dict):
        for v in answer.values():
            got = _roots(v)
            if got:
                return got
    return []


def _fork(node):
    """step down through single-child wrappers ("Frame n" and the like) to the first node that splits."""
    while len(node.get("Children", [])) == 1:
        node = node["Children"][0]
    return node


def _biggest(node, top):
    kids = sorted(node.get("Children", []), key=lambda c: -float(c.get("InclusiveMs", 0.0)))
    return [[c.get("Name", ""), round(float(c.get("InclusiveMs", 0.0)), 3)] for c in kids[:top]]


def _find(node, word):
    """the first node, breadth first, whose name holds word."""
    todo = [node]
    while todo:
        n = todo.pop(0)
        if word in n.get("Name", "").lower():
            return n
        todo += n.get("Children", [])
    return None


def _passes(sr, n, inner="Scene"):
    """the scene render's passes: under its wrappers the render graph puts most passes in one "Scene" scope
    and a few (streaming) beside it, so the scope is opened and its siblings kept beside its children."""
    if sr is None:
        return []
    node = _fork(sr)
    if node.get("Name") == inner:
        return _biggest(node, n)
    flat = []
    for c in node.get("Children", []):
        flat += c.get("Children", []) if c.get("Name") == inner else [c]
    return _biggest({"Children": flat}, n)


def profile(answer, top=8, passes=12, scene="scenerender"):
    """the graphics queue's ms, its top nodes, and the scene render's own passes one level under it (part e),
    biggest first, on the graphics queue and on the async compute queue. None when the answer holds no
    tree."""
    roots = _roots(answer)
    if not roots:
        return None
    by = {r.get("Name", ""): r for r in roots}
    g = next((r for n, r in by.items() if "graphics" in n.lower()), roots[0])
    c = next((r for n, r in by.items() if "compute" in n.lower()), None)
    node = _fork(g)
    sr = _find(node, scene)
    return {"graphics_ms": round(float(g.get("InclusiveMs", 0.0)), 3),
            "queues": {n: round(float(r.get("InclusiveMs", 0.0)), 3) for n, r in by.items()},
            "top": _biggest(node, top),
            "scene_ms": round(float(sr.get("InclusiveMs", 0.0)), 3) if sr else None,
            "passes": _passes(sr, passes),
            "compute_passes": _passes(_find(c, scene), passes) if c else []}


def median_passes(profiles, key="passes"):
    """each pass's median ms over the captures that hold it, biggest first, so one capture's odd frame
    does not set the breakdown."""
    seen = {}
    for p in profiles:
        for name, ms in (p or {}).get(key, []):
            seen.setdefault(name, []).append(ms)
    rows = [[n, round(statistics.median(v), 3), len(v)] for n, v in seen.items()]
    return sorted(rows, key=lambda r: -r[1])


def median_of(profiles, key="graphics_ms"):
    vals = [p[key] for p in profiles if p and p.get(key) is not None]
    return round(statistics.median(vals), 3) if vals else None


def post(row, name):
    """the row's post processing ms from its pass list, None when the row has none."""
    for p in row.get("profile_passes") or []:
        if p[0] == name:
            return p[1]
    return None


def over(rows, key="GPUTime", floor_tag="grass_off", t=None):
    """each row with key_over_floor: its key minus the median of the floor rows (tag starts with floor_tag) in
    its own post state. the post pass flips between two states on its own and a row read against a floor in
    the other state is void: it gets void and void_why and no number. a row with no post reading is read
    against all the floors and marked post_unreadable so it can be counted. rows without the key are left."""
    t = t or tuning()
    floors = [r for r in rows if r.get("tag", "").startswith(floor_tag) and r.get(key) is not None]
    base = statistics.median(f[key] for f in floors) if floors else None
    out, void, unread = [], 0, 0
    for r in rows:
        r = dict(r)
        if floors and r.get(key) is not None:
            p = post(r, t["post_pass"])
            mates = floors if p is None else [f for f in floors if post(f, t["post_pass"]) is not None
                                              and abs(post(f, t["post_pass"]) - p) <= t["post_tol_ms"]]
            if p is None:
                r["post_unreadable"], unread = True, unread + 1
            if mates:
                r[f"{key}_over_floor"] = round(r[key] - statistics.median(f[key] for f in mates), 3)
            else:
                r["void"], void = True, void + 1
                r["void_why"] = (f"post {p} ms, no floor row within {t['post_tol_ms']} ms of it, "
                                 f"floors read {sorted({post(f, t['post_pass']) for f in floors}, key=str)}")
        out.append(r)
    return {"floor": round(base, 3) if base is not None else None, "rows": out, "void": void,
            "unreadable": unread}


def spread(vals):
    """the largest distance from the mean, as a share of the mean."""
    m = statistics.mean(vals)
    return max(abs(v - m) for v in vals) / m if m else float("inf")


def proof(off, on, t=None, void=()):
    """off and on: the same measure's readings, grass off and on in turn. void lists the tags of readings
    over() found void: any of them and the proof is not ok. returns the verdict and why."""
    t = t or tuning()
    if void:
        return {"ok": False, "why": f"void readings (post pass in the other state): {list(void)}"}
    if len(off) < t["repeats"] or len(on) < t["repeats"] or None in off or None in on:
        return {"ok": False, "why": f"want {t['repeats']} readings each side, got {off} and {on}"}
    floor, load = statistics.mean(off), statistics.mean(on)
    s_off, s_on = spread(off), spread(on)
    seen = min(on) - max(off)
    ok = seen >= t["min_over_ms"] and s_off <= t["repeat_tol"] and s_on <= t["repeat_tol"]
    return {"ok": ok, "floor": round(floor, 3), "load": round(load, 3), "over": round(load - floor, 3),
            "worst_gap": round(seen, 3), "spread_off": round(s_off, 3), "spread_on": round(s_on, 3),
            "why": "the load reads over the floor and the repeats agree" if ok else
            f"gap {seen:.2f} ms (want {t['min_over_ms']}), spreads {s_off:.2f} and {s_on:.2f} "
            f"(want {t['repeat_tol']})"}
