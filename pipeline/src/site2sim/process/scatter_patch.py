"""the scatter's patch: a square of ground, picked from the paint masks and the tree table.

pure functions on arrays, plus a small command line that reads a processed package and prints the pick.
the square is searched outward from a target, in steps of step_m, and the nearest one that holds enough
layers and enough trees wins. positions are engine centimetres, X east and Y south, the frame trees.csv uses.

    python -m site2sim.process.scatter_patch <site folder> <x_cm> <y_cm>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from site2sim.process import scatter_tuning as T


def _integral(a: np.ndarray) -> np.ndarray:
    out = np.zeros((a.shape[0] + 1, a.shape[1] + 1), np.int64)
    out[1:, 1:] = a.astype(np.int64).cumsum(0).cumsum(1)
    return out


def _window_sums(ii: np.ndarray, rows: np.ndarray, cols: np.ndarray, n: int) -> np.ndarray:
    r, c = rows[:, None], cols[None, :]
    return ii[r + n, c + n] - ii[r, c + n] - ii[r + n, c] + ii[r, c]


def pick_patch(masks: dict[str, np.ndarray], tree_px: np.ndarray, origin_cm: tuple[float, float],
               scale_cm: float, target_cm: tuple[float, float], size_m: float, step_m: float,
               min_layers: int, min_share: float, min_trees: int, max_radius_m: float) -> dict | None:
    """the nearest square that qualifies, or None.

    masks: layer name to a uint8 weight image, row 0 north. tree_px: (n, 2) array of (row, col) of each
    tree in pixel units. origin_cm: engine cm of pixel (0, 0). a square qualifies when at least min_layers
    layers each hold min_share of its area (weight over 255) and it holds min_trees trees.
    returns the bounds in engine cm, each layer's share, the tree count and the distance to the target.
    """
    names = list(masks)
    h, w = masks[names[0]].shape
    n = int(round(size_m * 100 / scale_cm))
    step = max(1, int(round(step_m * 100 / scale_cm)))
    rows = np.arange(0, h - n + 1, step)
    cols = np.arange(0, w - n + 1, step)
    if not len(rows) or not len(cols):
        return None
    shares = {}
    for name in names:
        shares[name] = _window_sums(_integral(masks[name]), rows, cols, n) / (255.0 * n * n)
    held = sum((s >= min_share).astype(int) for s in shares.values())
    hist = np.zeros((h, w), np.int32)
    if len(tree_px):
        r = np.clip(np.floor(tree_px[:, 0]).astype(int), 0, h - 1)
        c = np.clip(np.floor(tree_px[:, 1]).astype(int), 0, w - 1)
        np.add.at(hist, (r, c), 1)
    trees = _window_sums(_integral(hist), rows, cols, n)
    cx = origin_cm[0] + (cols[None, :] + n / 2) * scale_cm
    cy = origin_cm[1] + (rows[:, None] + n / 2) * scale_cm
    dist_m = np.hypot(cx - target_cm[0], cy - target_cm[1]) / 100.0
    ok = (held >= min_layers) & (trees >= min_trees) & (dist_m <= max_radius_m)
    if not ok.any():
        return None
    # nearest wins, ties go to the north-west by the scan order
    flat = np.where(ok, dist_m, np.inf).ravel()
    i = int(np.argmin(flat))
    ri, ci = divmod(i, len(cols))
    x0 = origin_cm[0] + cols[ci] * scale_cm
    y0 = origin_cm[1] + rows[ri] * scale_cm
    return {
        "x_min_cm": float(x0), "x_max_cm": float(x0 + n * scale_cm),
        "y_min_cm": float(y0), "y_max_cm": float(y0 + n * scale_cm),
        "shares": {k: round(float(v[ri, ci]), 4) for k, v in shares.items()},
        "trees": int(trees[ri, ci]),
        "distance_m": round(float(dist_m[ri, ci]), 1),
    }


def pick_for_package(folder: Path, target_cm: tuple[float, float]) -> dict | None:
    """the pick on a processed package's own files, with the numbers in tuning data."""
    from site2sim.package.unreal import read_png8

    folder = Path(folder)
    build = json.loads((folder / "unreal" / "build.json").read_text(encoding="utf-8"))
    scale = build["scale_cm"]["x"]
    origin = (build["location_cm"]["x"], build["location_cm"]["y"])
    masks = {p["name"]: read_png8(folder / p["file"]) for p in build["paint_layers"]}
    rows = np.genfromtxt(folder / "unreal" / "trees.csv", delimiter=",", names=True, dtype=None,
                         encoding="utf-8", usecols=("x_cm", "y_cm"))
    tree_px = np.column_stack([(rows["y_cm"] - origin[1]) / scale, (rows["x_cm"] - origin[0]) / scale])
    return pick_patch(masks, tree_px, origin, scale, target_cm, T.PATCH_SIZE_M, T.PATCH_STEP_M,
                      T.PATCH_MIN_LAYERS, T.PATCH_MIN_SHARE, T.PATCH_MIN_TREES, T.PATCH_MAX_RADIUS_M)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: python -m site2sim.process.scatter_patch <site folder> <x_cm> <y_cm>")
        return 2
    got = pick_for_package(Path(argv[0]), (float(argv[1]), float(argv[2])))
    if got is None:
        print(f"no square within {T.PATCH_MAX_RADIUS_M:g} m holds {T.PATCH_MIN_LAYERS} layers at "
              f"{T.PATCH_MIN_SHARE:.0%} and {T.PATCH_MIN_TREES} trees")
        return 1
    print(f"bounds x {got['x_min_cm']:.0f} to {got['x_max_cm']:.0f} cm, y {got['y_min_cm']:.0f} to "
          f"{got['y_max_cm']:.0f} cm, {got['distance_m']} m from the target")
    print("shares " + ", ".join(f"{k} {v:.1%}" for k, v in got["shares"].items()))
    print(f"trees {got['trees']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
