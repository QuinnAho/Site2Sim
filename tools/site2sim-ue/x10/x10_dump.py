"""x10 step 4: dump every asset under the PCG folder to one json file each. loads and reads only.

env X10_OUT is the dump folder, X10_ROOT the content folder (default from x10.json). the run fails when
the asset count is outside the limits or more graphs fail to load than x10.json allows. every failure
is written to failures.json with the engine's reason when there is one.
"""
import json
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x10_walk as w  # noqa: E402

T = w.TUNING
out = os.environ["X10_OUT"]
root = os.environ.get("X10_ROOT", T["dump_root"])
os.makedirs(out, exist_ok=True)

assets = w.list_assets(root)
index, failures, t0 = [], [], time.monotonic()
limit_ok = T["expected_assets_min"] <= len(assets) <= T["expected_assets_max"]
if not limit_ok:
    w.sentinel({"note": f"stop: {len(assets)} assets under {root}, limits "
                f"{T['expected_assets_min']}..{T['expected_assets_max']}"})
    raise RuntimeError(f"{len(assets)} assets under {root}, outside the limits")

for i, ad in enumerate(assets):
    pkg = str(ad.package_name)
    cls = str(ad.asset_class_path.asset_name)
    path = f"{pkg}.{ad.asset_name}"
    entry = {"package": pkg, "asset_class": cls}
    try:
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if asset is None:
            raise RuntimeError("load_asset returned None")
        if cls in T["skip_classes"]:
            data = {"kind": "skipped", "class": cls}
        else:
            data = w.dump_any(asset)
        data["asset"] = path
        with open(os.path.join(out, w.out_name(pkg)), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, default=str)
        entry["kind"] = data["kind"]
    except Exception as e:  # noqa: BLE001 - one bad asset must not stop the walk
        entry["failed"] = f"{type(e).__name__}: {e}"[:400]
        entry["trace"] = traceback.format_exc()[-600:]
        failures.append(entry)
    index.append(entry)
    if i % 10 == 0:
        unreal.log(f"x10 dump {i}/{len(assets)} {pkg} {time.monotonic() - t0:.0f}s")

failed_graphs = [f for f in failures if f["asset_class"] == "PCGGraph"]
with open(os.path.join(out, "_index.json"), "w", encoding="utf-8") as f:
    json.dump({"root": root, "count": len(assets), "failed": len(failures),
               "failed_graphs": len(failed_graphs), "entries": index}, f, indent=1)
with open(os.path.join(out, "_failures.json"), "w", encoding="utf-8") as f:
    json.dump(failures, f, indent=1)
graphs = sum(1 for e in index if e.get("kind") == "graph")
w.sentinel({"note": f"dumped {len(assets) - len(failures)} of {len(assets)} assets, {graphs} graphs, "
            f"{len(failures)} failed ({len(failed_graphs)} graphs)",
            "metrics": {"assets": len(assets), "graphs": graphs, "failed": len(failures),
                        "failed_graphs": len(failed_graphs)}})
if len(failed_graphs) > T["max_failed_graphs"]:
    raise RuntimeError(f"{len(failed_graphs)} graphs failed to load, limit {T['max_failed_graphs']}")
