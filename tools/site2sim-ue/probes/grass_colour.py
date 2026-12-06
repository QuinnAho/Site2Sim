"""how the grass meshes' colour agrees with the ground under them, from a before (no grass) and after frame
pair of one pose. measures only: the meshes are never tinted to today's ground (the ground is being calibrated
on its own lane).

    uv run python ../tools/site2sim-ue/probes/grass_colour.py <before.png> <after.png> [--litter x0,y0,x1,y1]
grass pixels are the ones the grass changed (summed rgb difference over THRESH) in the frame's lower half
(the near ground), the ground under them the same pixels in the before frame. --litter names a box of the
after frame on the forest floor beside the lawn: its pixels the grass did not change are the litter ground.
for each: mean rgb, brightness (rec. 709 luma of the 8 bit values) and saturation (hsv, (max - min) / max).
"""

import argparse
import sys

import numpy as np
from PIL import Image

THRESH = 60


def facts(px):
    px = np.asarray(px, float).reshape(-1, 3)
    luma = px @ np.array([0.2126, 0.7152, 0.0722])
    mx, mn = px.max(axis=1), px.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)
    return {"n": len(px), "rgb": px.mean(0).round(1).tolist(), "brightness": round(float(luma.mean()), 1),
            "saturation": round(float(sat.mean()), 3)}


def measure(before, after, litter_box=None):
    h = before.shape[0]
    changed = np.abs(after - before).sum(axis=2) > THRESH
    near = np.zeros_like(changed)
    near[h // 2:] = True
    m = changed & near
    out = {"grass_share_lower_half": round(float(m[h // 2:].mean()), 3)}
    if not m.any():
        return out
    out["grass"], out["ground_under"] = facts(after[m]), facts(before[m])
    if litter_box:
        x0, y0, x1, y1 = litter_box
        box = np.zeros_like(changed)
        box[y0:y1, x0:x1] = True
        out["litter_beside"] = facts(after[box & ~changed])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--litter", help="x0,y0,x1,y1 in after frame pixels")
    a = ap.parse_args()
    b, f = (np.asarray(Image.open(p).convert("RGB"), float) for p in (a.before, a.after))
    box = [int(v) for v in a.litter.split(",")] if a.litter else None
    r = measure(b, f, box)
    for k, v in r.items():
        print(f"{k}: {v}")
    g, u = r.get("grass"), r.get("ground_under")
    if g:
        print(f"grass over ground: brightness {g['brightness'] / u['brightness']:.2f}, "
              f"saturation {g['saturation'] / u['saturation']:.2f}")
        if "litter_beside" in r:
            lt = r["litter_beside"]
            print(f"grass over litter: brightness {g['brightness'] / lt['brightness']:.2f}, "
                  f"saturation {g['saturation'] / lt['saturation']:.2f}")
    return 0 if g else 1


if __name__ == "__main__":
    sys.exit(main())
