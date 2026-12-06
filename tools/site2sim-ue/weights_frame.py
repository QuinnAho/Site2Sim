#!/usr/bin/env python3
"""the weight check from the research: no layer's colour may sit on ground where its paint weight is 0.

the level is built with tuning.GROUND_DEBUG_WEIGHTS naming up to three layers, which the ground material
then draws as flat red, green and blue (every other layer black, no specular), with the height blend and
the noisy band as they are. a frame from straight above is taken with `s2sue frames`. this traces each
pixel's ray onto the package's height image, reads the three layers' weights round the hit, and counts
the pixels whose channel shows a layer that weighs 0 on every vertex round it (margin vertices more,
for the ray's error). a pixel shows a layer when its channel is over a threshold.

    python weights_frame.py <frame.png> --package <sites/id> --poses <poses.json> --pose <name>
        --layers a,b,c [--threshold 40] [--margin 1]

the last line is PASS|FAIL weights_frame - note. numpy and pillow.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def basis(rot):
    """forward, right, up of an unreal camera rotator (degrees), roll 0. engine axes: x, y, z with y to
    the right of x."""
    p, y = math.radians(rot["pitch"]), math.radians(rot["yaw"])
    fwd = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    right = np.array([-math.sin(y), math.cos(y), 0.0])
    up = np.cross(fwd, right)
    return fwd, right, up


def rays(pose):
    """a unit direction per pixel, (h, w, 3). unreal's field of view is the horizontal one."""
    w, h = pose["width"], pose["height"]
    fwd, right, up = basis(pose["rotation"])
    t = math.tan(math.radians(pose["fov"]) / 2)
    u = ((np.arange(w) + 0.5) / w * 2 - 1) * t
    v = ((np.arange(h) + 0.5) / h * 2 - 1) * t * h / w
    d = fwd[None, None, :] + u[None, :, None] * right[None, None, :] - v[:, None, None] * up[None, None, :]
    return d / np.linalg.norm(d, axis=2, keepdims=True)


class Ground:
    """the package's height image as engine cm, read bilinear, and its vertex grid."""

    def __init__(self, heights, location_cm, scale_cm, z_step_cm, mid):
        self.h, self.loc, self.scale = heights.astype(np.float64), location_cm, scale_cm
        self.z_step, self.mid = z_step_cm, mid

    def cell(self, x, y):
        """the vertex column and row as floats."""
        return (x - self.loc["x"]) / self.scale["x"], (y - self.loc["y"]) / self.scale["y"]

    def z(self, x, y):
        c, r = self.cell(x, y)
        n = self.h.shape[0]
        c, r = np.clip(c, 0, n - 1.001), np.clip(r, 0, n - 1.001)
        c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
        fc, fr = c - c0, r - r0
        v = (self.h[r0, c0] * (1 - fc) * (1 - fr) + self.h[r0, c0 + 1] * fc * (1 - fr)
             + self.h[r0 + 1, c0] * (1 - fc) * fr + self.h[r0 + 1, c0 + 1] * fc * fr)
        return self.loc["z"] + (v - self.mid) * self.z_step


def hits(cam, dirs, ground, rounds=8):
    """where each ray meets the ground, by fixed point on the height: fine for a view from well above."""
    z = np.full(dirs.shape[:2], ground.z(np.array(cam["x"]), np.array(cam["y"])))
    for _ in range(rounds):
        t = (z - cam["z"]) / dirs[..., 2]
        x, y = cam["x"] + t * dirs[..., 0], cam["y"] + t * dirs[..., 1]
        z = ground.z(x, y)
    return x, y


def support_max(weights, ground, x, y, margin):
    """the largest weight on the vertices round each hit, widened by margin vertices."""
    c, r = ground.cell(x, y)
    n = weights.shape[0]
    c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
    best = np.zeros(c.shape)
    for dr in range(-margin, 2 + margin):
        for dc in range(-margin, 2 + margin):
            rr, cc = np.clip(r0 + dr, 0, n - 1), np.clip(c0 + dc, 0, n - 1)
            best = np.maximum(best, weights[rr, cc])
    return best


def judge(img, weights, ground, pose, threshold, margin):
    """(fails, facts) for up to three layers, one per colour channel in order."""
    dirs = rays(pose)
    if dirs[..., 2].max() >= 0:
        return ["the pose sees the sky, the weight check wants a view of the ground only"], []
    x, y = hits(pose["location"], dirs, ground)
    fails, facts = [], []
    for ch, (name, w) in enumerate(weights):
        shown = img[..., ch] > threshold
        zero = support_max(w, ground, x, y, margin) == 0
        bad = int((shown & zero).sum())
        on_zero = img[..., ch][zero]
        on_full = img[..., ch][support_max(w, ground, x, y, 0) == 255] if (w == 255).any() else np.array([])
        fact = (f"{name}: {bad} pixels on weight 0 of {int(zero.sum())}, channel on weight 0 max "
                f"{int(on_zero.max()) if on_zero.size else 0}, on weight 255 median "
                f"{int(np.median(on_full)) if on_full.size else 0}, shown on {int(shown.sum())}")
        (fails if bad else facts).append(fact)
        if not shown.any():
            fails.append(f"{name}: its colour shows nowhere, so the frame proves nothing")
    return fails, facts


def load_package(pkg):
    b = json.loads((Path(pkg) / "unreal" / "build.json").read_text(encoding="utf-8"))
    he = b["height_encoding"]
    heights = np.array(Image.open(Path(pkg) / b["heightmap"]["file"]))
    ground = Ground(heights, b["location_cm"], b["scale_cm"], he["step_cm"], he["mid_value"])
    files = {p["name"]: Path(pkg) / p["file"] for p in b["paint_layers"]}
    return ground, files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("frame")
    ap.add_argument("--package", required=True)
    ap.add_argument("--poses", required=True)
    ap.add_argument("--pose", required=True)
    ap.add_argument("--layers", required=True, help="up to three layer names, red, green, blue")
    ap.add_argument("--threshold", type=int, default=40)
    ap.add_argument("--margin", type=int, default=1)
    a = ap.parse_args(argv)
    try:
        pose = next(p for p in json.loads(Path(a.poses).read_text(encoding="utf-8"))["poses"]
                    if p["name"] == a.pose)
        ground, files = load_package(a.package)
        names = a.layers.split(",")
        weights = [(n, np.array(Image.open(files[n]))) for n in names]
        img = np.array(Image.open(a.frame).convert("RGB"))
        fails, facts = judge(img, weights, ground, pose, a.threshold, a.margin)
    except (OSError, KeyError, StopIteration, ValueError) as e:
        fails, facts = [f"setup error: {type(e).__name__}: {e}"], []
    for f in facts + fails:
        print(f)
    ok = not fails
    print(f"{'PASS' if ok else 'FAIL'} weights_frame - " + "; ".join(fails or facts))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
