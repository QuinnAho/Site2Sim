"""the full weight judge, outside the engine: every vertex of every paint layer the read-back wrote, against
the package's masks.

THE DUMP (the contract with the Unreal half). one file per paint layer, w_merged_<layer>.bin in the run
folder: the landscape's merged weights, vertices x vertices bytes, row major, row 0 north, 0 to 255, the
same grid and order as the package's unreal/layer_<layer>.png.

the rule: a layer value off its mask by more than the tolerance (out of 255) fails. the line counts the
vertices with any layer over and names the worst. the rule is a pure function on arrays, only load reads
files.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np


def load(dump_dir, pkg_dir, paint_layers, vertices) -> tuple[dict, dict]:
    """(masks, merged) as uint8 arrays per layer name. a missing dump file is a missing layer."""
    from PIL import Image

    masks, merged = {}, {}
    for p in paint_layers:
        masks[p["name"]] = np.asarray(Image.open(Path(pkg_dir) / p["file"]))
        f = Path(dump_dir) / f"w_merged_{p['name']}.bin"
        if f.exists():
            merged[p["name"]] = np.fromfile(f, np.uint8).reshape(vertices, vertices)
    return masks, merged


def judge(masks: dict, merged: dict, tol: float) -> tuple[bool, str, dict]:
    """(ok, line, numbers) for merged weights against the masks, both {layer: 2d array out of 255}."""
    missing = [n for n in masks if n not in merged]
    if missing:
        return False, f"FAIL full weights: {len(missing)} layers not dumped, first {missing[0]}", {}
    names = list(masks)
    shape = next(iter(masks.values())).shape
    bad_shape = [n for n in names if merged[n].shape != shape or masks[n].shape != shape]
    if bad_shape:
        return False, f"FAIL full weights: {bad_shape[0]} is {merged[bad_shape[0]].shape}, want {shape}", {}
    err = np.stack([np.abs(merged[n].astype(np.int16) - masks[n].astype(np.int16)) for n in names])
    over = err > tol
    verts = int(over.any(axis=0).sum())
    values = int(over.sum())
    k, r, c = np.unravel_index(int(np.argmax(err)), err.shape)
    worst = int(err[k, r, c])
    at = {"layer": names[k], "row": int(r), "col": int(c), "got": int(merged[names[k]][r, c]),
          "want": int(masks[names[k]][r, c])}
    nums = {"vertices": int(shape[0] * shape[1]), "layers": len(names), "off_vertices": verts,
            "off_values": values, "worst": worst, "worst_at": at}
    total = shape[0] * shape[1]
    if verts:
        w = nums["worst_at"]
        return False, (f"FAIL full weights: {verts} of {total} vertices ({values} layer values) off by more "
                       f"than {tol:g} of 255, worst {w['layer']} at row {w['row']} col {w['col']}: "
                       f"{w['got']} want {w['want']}"), nums
    return True, (f"PASS full weights: {total} vertices x {len(names)} layers within {tol:g} of 255 "
                  f"(worst {worst})"), nums
