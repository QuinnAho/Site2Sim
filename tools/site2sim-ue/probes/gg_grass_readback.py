"""lane gg block 3 run: read a level's grass type back from the saved asset, to show a build took a tuning
name. read only, runs as `uekit.py run` (commandlet). env GG_GRASS_TYPE is the grass type's content path, the
kit sets UEKIT_SENTINEL. per variety: the mesh, the density per 100 m2, the end cull in m, the size range and
the override materials. nothing is saved."""

import json
import os

import unreal


def per_platform(v):
    return v.get_editor_property("default") if hasattr(v, "get_editor_property") else v


def main():
    path = os.environ["GG_GRASS_TYPE"]
    gt = unreal.EditorAssetLibrary.load_asset(path)
    if gt is None:
        raise RuntimeError(f"no grass type at {path}")
    rows = []
    for v in gt.get_editor_property("grass_varieties"):
        mesh = v.get_editor_property("grass_mesh")
        fi = v.get_editor_property("scale_x")
        density = float(per_platform(v.get_editor_property("grass_density")))
        rows.append({"mesh": mesh.get_path_name() if mesh else None, "density_per_100m2": round(density, 4),
                     "end_cull_m": per_platform(v.get_editor_property("end_cull_distance")) / 100.0,
                     "scale": [round(fi.get_editor_property(k), 3) for k in ("min", "max")],
                     "overrides": [m.get_path_name() if m else None
                                   for m in v.get_editor_property("override_materials")]})
    total = round(sum(r["density_per_100m2"] for r in rows), 4)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(rows)} varieties, total density {total} per 100 m2",
                   "metrics": {"grass_type": path, "varieties": rows}}, f, indent=1)


main()
