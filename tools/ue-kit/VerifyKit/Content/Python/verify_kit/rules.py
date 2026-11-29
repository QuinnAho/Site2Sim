"""pure helpers for the VerifyKit tools. no unreal import, so the kit's offline tests run them."""
import math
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


def shutter_for_ev100(ev100, fstop, iso):
    """the shutter speed, in 1/s as the engine's CameraShutterSpeed takes it, that gives ev100 at an
    f-stop and iso. the engine's own formula (PostProcessEyeAdaptation.cpp, CalculateManualAutoExposure):
    ev100 = log2(fstop^2 * shutter * 100 / iso)."""
    if fstop <= 0 or iso <= 0:
        raise ValueError(f"f-stop {fstop} and iso {iso} must be above 0")
    return 2.0 ** ev100 * iso / (100.0 * fstop * fstop)


def ev100_of(fstop, shutter, iso):
    return math.log2(fstop * fstop * shutter * 100.0 / max(1.0, iso))


def clip_fails(name, st, white_limit, black_limit):
    """a frame fails when more than white_limit of its pixels are pure white or more than black_limit
    pure black. st is pixels.stats of the frame."""
    fails = []
    if st["white"] > white_limit:
        fails.append(f"{name}: {st['white']:.1%} of pixels pure white, the limit is {white_limit:.0%}")
    if st["black"] > black_limit:
        fails.append(f"{name}: {st['black']:.1%} of pixels pure black, the limit is {black_limit:.0%}")
    return fails


def exposure_fails(bright, dark, ratio_range, white_limit, black_limit):
    """the same pose at two exposures, bright the lower ev100. each is {"stats", "region"}: neither
    may clip, and the linear luminance of the region must fall by a factor inside ratio_range.
    (fails, ratio)."""
    fails = clip_fails("bright", bright["stats"], white_limit, black_limit)
    fails += clip_fails("dark", dark["stats"], white_limit, black_limit)
    lo = dark["region"]["luminance"]
    ratio = bright["region"]["luminance"] / lo if lo > 0 else math.inf
    if not ratio_range[0] <= ratio <= ratio_range[1]:
        fails.append(f"the region's luminance falls by {ratio:.2f}x, want {ratio_range[0]:g} to "
                     f"{ratio_range[1]:g}x")
    return fails, ratio


def redness(reg, dark_floor):
    """red over green in linear light. a region darker than dark_floor counts as neutral, 1."""
    r, g, _ = reg["linear"]
    if reg["luminance"] < dark_floor:
        return 1.0
    return r / g if g > 0 else math.inf


def bounce_fails(on, off, min_gain, min_redder, dark_floor):
    """a face only bounce light reaches, with global illumination on and off (pixels.region of each).
    with it on the face must be at least min_gain times as bright and its red over green at least
    min_redder above. (fails, facts)."""
    fails = []
    gain = on["luminance"] / off["luminance"] if off["luminance"] > 0 else math.inf
    if on["luminance"] < dark_floor or gain < min_gain:
        fails.append(f"the face is {gain:.2f}x as bright with global illumination on "
                     f"(luminance {on['luminance']:.4f} against {off['luminance']:.4f}), want {min_gain:g}x")
    r_on, r_off = redness(on, dark_floor), redness(off, dark_floor)
    if r_on - r_off < min_redder:
        fails.append(f"red over green is {r_on:.2f} on and {r_off:.2f} off, "
                     f"want at least {min_redder:g} more")
    return fails, {"gain": gain, "redness_on": r_on, "redness_off": r_off}


def settle_fails(diff, limit):
    """two captures in a row from one pose, their mean absolute difference as a share of the range."""
    return [] if diff < limit else [f"two captures in a row differ by {diff:.2%}, the limit is {limit:.0%}"]


def fill_fails(shade, sun, ratio_range, white_limit, black_limit):
    """open shade that sees the sky against sunlit ground in one frame. each is {"stats", "region"}
    with the frame's pixels.stats and the region's pixels.region. the frame may not clip, and the
    shade's linear luminance over the sun's must fall inside ratio_range, e.g. 1/11 to 1/3. (fails, ratio)."""
    fails = clip_fails("frame", sun["stats"], white_limit, black_limit)
    hi = sun["region"]["luminance"]
    ratio = shade["region"]["luminance"] / hi if hi > 0 else 0.0
    if not ratio_range[0] <= ratio <= ratio_range[1]:
        fails.append(f"shade over sun is 1/{1 / ratio if ratio > 0 else math.inf:.1f}, want "
                     f"1/{1 / ratio_range[1]:g} to 1/{1 / ratio_range[0]:g}")
    return fails, ratio


PNG_END = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def png_complete(data):
    """a png file is whole once it ends on its IEND chunk. the engine writes screenshots after the draw."""
    return data[:8] == b"\x89PNG\r\n\x1a\n" and data.endswith(PNG_END)


def route_name(name):
    """a capture route's name, checked, since it names a module route_<name>.py."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name or ""):
        raise ValueError(f"capture route {name!r} is not a route name (lowercase letters, digits, _)")
    return name


def capture_args(world, location, rotation, fov, mode, width, height, screen_percentage):
    """arguments for SceneCaptureToolset.Capture, in the shape a working call used."""
    return {"world": world,
            "camera": {"location": location, "rotation": rotation, "projectionMode": "Perspective",
                       "fOV": fov},
            "mode": mode,
            "options": {"width": width, "height": height, "screenPercentage": screen_percentage,
                        "visualizationSubMode": ""}}
