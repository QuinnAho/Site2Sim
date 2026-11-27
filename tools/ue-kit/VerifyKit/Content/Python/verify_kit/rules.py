"""pure helpers for the VerifyKit tools. no unreal import, so the kit's offline tests run them."""
import re


def count_by_class(class_names):
    counts = {}
    for n in class_names:
        counts[n] = counts.get(n, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def merge_bounds(boxes):
    """one box around (min xyz, max xyz) boxes, or None when there are none."""
    boxes = list(boxes)
    if not boxes:
        return None
    lo = [min(b[0][i] for b in boxes) for i in range(3)]
    hi = [max(b[1][i] for b in boxes) for i in range(3)]
    return {"min": dict(zip("xyz", lo, strict=True)), "max": dict(zip("xyz", hi, strict=True))}


def desc_list(result):
    """actor descs from get_actor_descs, which may hand back the list alone or with its success flag."""
    if result is None:
        return []
    if isinstance(result, tuple):
        lists = [r for r in result if isinstance(r, list | tuple)]
        return list(lists[-1]) if lists else []
    return list(result)


def check_points(xs, ys, limit):
    if len(xs) != len(ys):
        raise ValueError(f"xs has {len(xs)} values and ys has {len(ys)}, they must match")
    if not xs:
        raise ValueError("no points given")
    if len(xs) > limit:
        raise ValueError(f"{len(xs)} points is over the limit of {limit} per call")


def editor_world(entries):
    """the world reference of the editor world in a ListWorlds answer."""
    for e in entries or []:
        kind = str(e.get("worldType", "")).split(":")[-1].lower()
        if kind == "editor":
            w = e.get("world")
            return w if isinstance(w, dict) else {"refPath": w}
    raise ValueError("ListWorlds names no editor world")


def find_image(value):
    """(mime type, base64 data) of the first image object anywhere in a tool's JSON answer."""
    if isinstance(value, dict):
        keys = {k.lower(): k for k in value}
        if "data" in keys and "mimetype" in keys and isinstance(value[keys["data"]], str):
            return value[keys["mimetype"]], value[keys["data"]]
        value = list(value.values())
    if isinstance(value, list):
        for v in value:
            found = find_image(v)
            if found:
                return found
    return None


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._") or "pose"


def capture_args(world, location, rotation, fov, mode, width, height, screen_percentage):
    """arguments for SceneCaptureToolset.Capture, in the shape a working call used."""
    return {"world": world,
            "camera": {"location": location, "rotation": rotation, "projectionMode": "Perspective",
                       "fOV": fov},
            "mode": mode,
            "options": {"width": width, "height": height, "screenPercentage": screen_percentage,
                        "visualizationSubMode": ""}}
