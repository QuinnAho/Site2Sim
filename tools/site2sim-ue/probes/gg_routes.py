"""lane gg block 2 guards, the routes file read before the editor starts, pure, no unreal. used by
gg_fixture_mcp.py.

tags()       every cost tag a routes doc will produce. the run (floor rows, ab rows) and the check both take
             their tags from here, so they cannot drift.
check()      the problems in a routes doc in plain words, empty when it is fine.
problems()   the same from the file's text, bad json included.
"""
import json
import re

FLOOR = "grass_off"
NO_VIEWPORT = "_noinv"
LABEL = re.compile(r"[\w.-]+\Z")  # a tag becomes part of a file name
ROUTE_KEYS = ("label", "poses", "varieties", "end_cull_m")


def floor_tag(i):
    """the i-th session floor row (0 based): grass_off, grass_off_2, ..."""
    return FLOOR if i == 0 else f"{FLOOR}_{i + 1}"


def occ_tag(label):
    return f"{label}_occ1"


def ab_plan(label, n):
    """the ab rows in the order they run: (kind, tag, viewport invalidated). the label is in the floor tags so
    two routes with ab rows never share one. the second off and on also read once without the invalidation."""
    plan = []
    for i in range(1, n + 1):
        plan.append(("off", f"{FLOOR}_{label}_ab{i}", True))
        if i == 2:
            plan.append(("off", f"{FLOOR}_{label}_ab{i}{NO_VIEWPORT}", False))
        if i < n:
            plan.append(("on", f"{label}_ab{i + 1}", True))
            if i == 1:
                plan.append(("on", f"{label}_ab{i + 1}{NO_VIEWPORT}", False))
    return plan


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def tags(doc):
    """every cost tag the doc will make, in run order. a doc that is not shaped like a routes doc gives []."""
    rs = doc.get("routes") if isinstance(doc, dict) else doc
    floors = doc.get("floor_repeats", 1) if isinstance(doc, dict) else 1
    out = [floor_tag(i) for i in range(floors if _int(floors) and floors > 0 else 0)]
    for r in rs if isinstance(rs, list) else []:
        if not isinstance(r, dict) or not isinstance(r.get("label"), str):
            continue
        label = r["label"]
        if r.get("cost", True):
            out.append(label)
            if _int(r.get("ab_repeats")) and r["ab_repeats"] > 0:
                out += [t for _, t, _ in ab_plan(label, r["ab_repeats"])]
        if r.get("occlusion"):
            out.append(occ_tag(label))
    return out


def duplicates(doc):
    seen, dup = set(), []
    for t in tags(doc):
        if t in seen and t not in dup:
            dup.append(t)
        seen.add(t)
    return dup


EXTRAS = ("scale", "random_turn")


def _extras(x, where):
    """part h2: a row's fifth item, the grass system's own per instance size range and turn."""
    if not isinstance(x, dict) or set(x) - set(EXTRAS):
        return [f"{where}: a variety row's extras is an object with {list(EXTRAS)} only, got {x!r}"]
    bad = []
    s = x.get("scale")
    if s is not None and not (isinstance(s, list) and len(s) == 2 and all(_num(v) for v in s)
                              and 0 < s[0] <= s[1]):
        bad.append(f"{where}: scale must be [lo, hi] with 0 < lo <= hi, got {s!r}")
    if "random_turn" in x and not isinstance(x["random_turn"], bool):
        bad.append(f"{where}: random_turn must be true or false, got {x['random_turn']!r}")
    return bad


def _variety(v, where):
    if not isinstance(v, list) or not 2 <= len(v) <= 5:
        return [f"{where}: a variety row is [mesh, density] up to [mesh, density, end_m, jitter, extras], "
                f"got {v!r}"]
    bad = []
    if not isinstance(v[0], str) or not v[0]:
        bad.append(f"{where}: the mesh path must be text, got {v[0]!r}")
    for name, x in zip(("density", "end_m"), v[1:3], strict=False):
        if not _num(x) or x <= 0:
            bad.append(f"{where}: {name} must be a number over 0, got {x!r}")
    # with extras the jitter may be null, the engine's own then
    if len(v) >= 4 and not (len(v) == 5 and v[3] is None) and (not _num(v[3]) or v[3] < 0):
        bad.append(f"{where}: jitter must be a number of 0 or more, got {v[3]!r}")
    if len(v) == 5:
        bad += _extras(v[4], where)
    return bad


def _route(r, i, pose_names):
    where = f"route {i + 1}"
    if not isinstance(r, dict):
        return [f"{where}: want an object, got {type(r).__name__}"]
    bad = [f"{where}: missing {k}" for k in ROUTE_KEYS if k not in r]
    label = r.get("label")
    if "label" in r:
        where = f"route {label!r}"
        if not isinstance(label, str) or not LABEL.match(label):
            bad.append(f"{where}: the label must be text of letters, digits, _ . - only")
        elif label.startswith(FLOOR):
            bad.append(f"{where}: a label starting with {FLOOR} would be read as a floor row")
    poses = r.get("poses")
    if "poses" in r and not isinstance(poses, list):  # empty is fine, a cost only route has no frames
        bad.append(f"{where}: poses must be a list of pose names")
    for key in ("poses", "check_poses"):
        for n in r.get(key, []) if isinstance(r.get(key, []), list) else []:
            if n not in pose_names:
                bad.append(f"{where}: unknown pose {n!r} in {key}, known are {sorted(pose_names)}")
    vs = r.get("varieties")
    if "varieties" in r and (not isinstance(vs, list) or not vs):
        bad.append(f"{where}: varieties must be a list of rows")
    for v in vs if isinstance(vs, list) else []:
        bad += _variety(v, where)
    if "end_cull_m" in r and (not _num(r["end_cull_m"]) or r["end_cull_m"] <= 0):
        bad.append(f"{where}: end_cull_m must be a number over 0, got {r['end_cull_m']!r}")
    if r.get("start_cull_m") is not None and (not _num(r["start_cull_m"]) or r["start_cull_m"] < 0):
        bad.append(f"{where}: start_cull_m must be a number of 0 or more, got {r['start_cull_m']!r}")
    if "ab_repeats" in r:
        if not _int(r["ab_repeats"]) or r["ab_repeats"] < 1:
            bad.append(f"{where}: ab_repeats must be a whole number over 0, got {r['ab_repeats']!r}")
        elif not r.get("cost", True):
            bad.append(f"{where}: ab_repeats needs the route's own cost row, but cost is off")
    return bad


def check(doc, pose_names):
    """the problems in a routes doc, in plain words. empty means fine."""
    if isinstance(doc, dict):
        rs = doc.get("routes")
        if not isinstance(rs, list):
            return ["a routes object needs a routes list"]
        bad = []
        f = doc.get("floor_repeats", 1)
        if not _int(f) or f < 1:
            bad.append(f"floor_repeats must be a whole number over 0, got {f!r}")
        ev = doc.get("exposure_from_ev100")
        if ev is not None and not _num(ev):
            bad.append(f"exposure_from_ev100 must be a number, got {ev!r}")
    elif isinstance(doc, list):
        rs, bad = doc, []
    else:
        return [f"the file must hold a list of routes or an object with routes, got {type(doc).__name__}"]
    if not rs:
        bad.append("no routes")
    for i, r in enumerate(rs):
        bad += _route(r, i, pose_names)
    labels = [r["label"] for r in rs if isinstance(r, dict) and isinstance(r.get("label"), str)]
    bad += [f"the label {t!r} is used twice" for t in dict.fromkeys(labels) if labels.count(t) > 1]
    if not bad:  # a shape problem would make the tag list wrong, so tags are judged last
        bad += [f"the cost tag {t!r} would be used twice" for t in duplicates(doc)]
    return bad


def problems(text, pose_names):
    """check() on the file's text, bad json read as a problem too."""
    try:
        doc = json.loads(text)
    except ValueError as e:
        return [f"not json: {e}"]
    return check(doc, pose_names)
