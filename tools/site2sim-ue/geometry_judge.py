#!/usr/bin/env python3
"""lane gg: tells ground that is geometry from a flat material, from two frames of one pose. pure, no unreal.

check A, nanite cover: in the nanite mask view (green is nanite, red is not) the green share of the ground
pixels. the landscape is not nanite, so a bare floor reads red and nanite cover reads green.
check B, depth fit: a float scene depth frame (cm along the view axis) is unprojected to view space, a plane
is fitted to each tile and its rms (cm, along the plane's normal) kept. a flat floor fits its plane to well
under a millimetre whatever its slope in the view, cover with real relief does not. a normal map does not
move depth, so it cannot fool this one.
each check can read the whole frame or a column range of it, so a map that sets cover by half is judged
half by half. numbers live in geometry_judge.json.

    python geometry_judge.py judge <results.json>
reads the frames named in results.json, writes the verdicts back into it, prints one PASS or FAIL line.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def config():
    return json.loads((HERE / "geometry_judge.json").read_text(encoding="utf-8"))


# check A

def nanite_share(rgb, cfg, cols=None):
    """green and red pixel counts and the green share of the two, in a column range or the whole frame."""
    a = np.asarray(rgb, float)[..., :3]
    if cols is not None:
        a = a[:, cols[0]:cols[1]]
    r, g = a[..., 0], a[..., 1]
    lo, k = cfg["nanite_channel_min"], cfg["nanite_dominance"]
    green = int(((g >= lo) & (g >= k * r)).sum())
    red = int(((r >= lo) & (r >= k * g)).sum())
    n = green + red
    return {"green": green, "red": red, "share": green / n if n else None}


# check B

def view_points(depth, fov_deg):
    """view space points (x right, y up, z forward, cm) of a scene depth frame. fov is horizontal, as the
    engine's. depth is the distance along the view axis, so each pixel's ray is scaled by it."""
    d = np.asarray(depth, float)
    h, w = d.shape
    t = np.tan(np.radians(fov_deg) / 2.0)
    u = (2.0 * (np.arange(w) + 0.5) / w - 1.0) * t
    v = (1.0 - 2.0 * (np.arange(h) + 0.5) / h) * t * h / w
    return np.stack([u[None, :] * d, v[:, None] * d, d], axis=-1)


def tile_rms(depth, fov_deg, cfg):
    """(rms cm per tile, nan where the tile is left out, and each tile's first column). the rms is the
    square root of the smallest eigenvalue of the tile's point covariance: the mean squared distance to the
    best plane."""
    d = np.asarray(depth, float)
    ts = cfg["tile_px"]
    h, w = d.shape
    ny, nx = h // ts, w // ts
    p = view_points(d, fov_deg)[:ny * ts, :nx * ts]
    dd = d[:ny * ts, :nx * ts]
    p = p.reshape(ny, ts, nx, ts, 3).transpose(0, 2, 1, 3, 4).reshape(ny, nx, ts * ts, 3)
    ok = ((dd > 0) & (dd <= cfg["max_depth_cm"]) & np.isfinite(dd)).reshape(ny, ts, nx, ts).all(axis=(1, 3))
    c = p - p.mean(axis=2, keepdims=True)
    cov = np.einsum("yxni,yxnj->yxij", c, c) / (ts * ts)
    rms = np.sqrt(np.clip(np.linalg.eigvalsh(cov)[..., 0], 0.0, None))
    rms[~ok] = np.nan
    return rms, np.arange(nx) * ts


def depth_fit(depth, fov_deg, cfg, cols=None):
    """the tiles inside a column range (whole tiles only), their rms and the share over rough_cm."""
    rms, x0 = tile_rms(depth, fov_deg, cfg)
    keep = np.ones(rms.shape[1], bool)
    if cols is not None:
        keep = (x0 >= cols[0]) & (x0 + cfg["tile_px"] <= cols[1])
    r = rms[:, keep]
    r = r[np.isfinite(r)]
    if not r.size:
        return {"tiles": 0, "rough_share": None, "median_cm": None, "max_cm": None}
    return {"tiles": int(r.size), "rough_share": float((r > cfg["rough_cm"]).mean()),
            "median_cm": float(np.median(r)), "p90_cm": float(np.percentile(r, 90)), "max_cm": float(r.max())}


# halves and verdicts

def halves(width, cfg):
    """the column ranges of the west (left) and east (right) half, a band around the middle left out. the
    frames look north along the map's middle line, so the left of the frame is the west."""
    band = int(round(width * cfg["mid_band"]))
    mid = width // 2
    return {"west": (0, mid - band), "east": (mid + band, width)}


def verdict(value, want, cfg, check):
    """'pass' when a frame that should show cover does, 'flat' when one that should not does not.
    want is 'cover' or 'flat'. a None value (no ground pixels) is a fail."""
    if value is None:
        return False
    if want == "cover":
        return value >= cfg[f"{check}_pass_min"]
    return value <= cfg[f"{check}_flat_max"]


def judge_frame(mask_png, depth_f32, meta, want, cfg, region=None):
    """check A and B on one pose. meta has width, height and fov. region is 'west', 'east' or None."""
    from PIL import Image

    with Image.open(mask_png) as im:
        rgb = np.asarray(im.convert("RGB"))
    depth = np.fromfile(depth_f32, np.float32).reshape(meta["height"], meta["width"])
    cols = halves(meta["width"], cfg)[region] if region else None
    a = nanite_share(rgb, cfg, cols)
    b = depth_fit(depth, meta["fov"], cfg, cols)
    return {"want": want, "region": region or "all", "a": a, "b": b,
            "a_ok": verdict(a["share"], want, cfg, "a"), "b_ok": verdict(b["rough_share"], want, cfg, "b")}


def judge(results_path):
    cfg = config()
    res = json.loads(Path(results_path).read_text(encoding="utf-8"))
    out = []
    for c in res["cases"]:
        v = judge_frame(c["mask"], c["depth"], c["meta"], c["want"], cfg, c.get("region"))
        out.append({"name": c["name"], **v})
    res["verdicts"] = out
    Path(results_path).write_text(json.dumps(res, indent=2), encoding="utf-8")
    bad = [f"{v['name']} {k}" for v in out for k in ("a", "b") if not v[f"{k}_ok"]]
    for v in out:
        print(f"{v['name']:28s} want {v['want']:5s} A share {v['a']['share']}  B rough share "
              f"{v['b']['rough_share']} median {v['b']['median_cm']} cm  A {v['a_ok']} B {v['b_ok']}")
    if bad:
        print(f"FAIL geometry judge - {len(bad)} of {2 * len(out)} checks: {', '.join(bad)}")
        return 1
    print(f"PASS geometry judge - {2 * len(out)} checks on {len(out)} frames")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "judge":
        sys.exit(judge(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
