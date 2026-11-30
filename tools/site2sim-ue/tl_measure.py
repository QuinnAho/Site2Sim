"""lane tl step 1, run inside unreal by `uekit.py run`: load tree assets and read each one's bounds with
foliage, the way step_trees.measured_bounds_m reads them. it judges nothing and saves nothing.

env: S2S_TL_VARIANTS (a JSON file of variant to engine path), S2S_TL_OUT (where the readings go).
per variant: loaded or not, the seconds the load took, height box_extent.z * 2 and width the mean of
box_extent.x * 2 and box_extent.y * 2, in metres, and the two widths apart.
"""

import json
import os
import time
import traceback

import unreal

CM_PER_M = 100.0


def measure(variants, out):
    lib = unreal.EditorAssetLibrary
    for v, path in variants.items():
        print(f"site2sim tl_measure: {v} {path}", flush=True)
        t = time.perf_counter()
        asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
        row = {"variant": v, "path": path, "loaded": asset is not None,
               "load_sec": round(time.perf_counter() - t, 2)}
        if asset is not None:
            e = asset.get_bounds().box_extent
            wx, wy = e.x * 2 / CM_PER_M, e.y * 2 / CM_PER_M
            row.update(cls=asset.get_class().get_name(), height_m=round(e.z * 2 / CM_PER_M, 3),
                       width_m=round((wx + wy) / 2, 3), width_x_m=round(wx, 3), width_y_m=round(wy, 3))
        out["variants"].append(row)


def main():
    with open(os.environ["S2S_TL_VARIANTS"], encoding="utf-8") as f:
        variants = json.load(f)
    out, error = {"variants": []}, None
    t = time.perf_counter()
    try:
        measure(variants, out)
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-2000:]
    out["seconds"], out["error"] = round(time.perf_counter() - t, 2), error
    with open(os.environ["S2S_TL_OUT"], "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    loaded = sum(r["loaded"] for r in out["variants"])
    note = f"measured {loaded} of {len(variants)} variants" if not error else f"tl_measure failed: {error}"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": {"seconds": out["seconds"], "loaded": loaded}}, f, indent=2)
    if error:
        raise RuntimeError(error)


main()
