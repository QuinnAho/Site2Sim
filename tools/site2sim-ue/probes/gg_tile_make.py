"""lane gg block 2 route 2: litter tiles built by the engine's nanite assembly builder. runs as
`uekit.py run --ue-arg -EnablePlugins=NaniteAssemblyEditorUtils` (commandlet), the plugin on for this run
only. the recipe is gg_tile.json, env GG_TILE (JSON) overrides any of its keys for a tuning round. one tile
per seed, saved as <folder>/<name>_s<seed>. the parts are only read, only the new tiles are saved. layout()
is pure and tested, the rest is glue. the sentinel holds each tile's parts and what the engine said.
"""

import json
import math
import os
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent


def recipe(override=None):
    r = json.loads((HERE / "gg_tile.json").read_text(encoding="utf-8"))
    r.update(override or {})
    return r


def layout(seed, r):
    """the tile's parts for one seed: a list of {kind, mesh (index into leaf_meshes, or None for a twig),
    x, y, z, yaw, pitch, roll} in cm and degrees, about the tile's centre. leaves sit on a jittered grid of
    k x k cells (k the smallest square at or over the count), cells drawn at random, so no two leaves share
    a cell and the cover is even. the tilt is a cone: angle max * sqrt(u), so tilts spread evenly over it."""
    rng = random.Random(seed)
    n, s = int(r["leaves"]), float(r["tile_cm"])
    k = math.ceil(math.sqrt(n)) if n else 0
    cells = rng.sample(range(k * k), n) if n else []
    parts = []
    for c in cells:
        t = r["tilt_max_deg"] * math.sqrt(rng.random())
        phi = rng.uniform(0.0, 2.0 * math.pi)
        parts.append({"kind": "leaf", "mesh": rng.randrange(len(r["leaf_meshes"])),
                      "x": ((c % k) + rng.random()) / k * s - s / 2,
                      "y": ((c // k) + rng.random()) / k * s - s / 2,
                      "z": rng.uniform(*r["lift_cm"]), "yaw": rng.uniform(0.0, 360.0),
                      "pitch": t * math.cos(phi), "roll": t * math.sin(phi)})
    for _ in range(rng.randint(*r["twigs"])):
        parts.append({"kind": "twig", "mesh": None,
                      "x": rng.uniform(-s / 2, s / 2), "y": rng.uniform(-s / 2, s / 2),
                      "z": 0.0, "yaw": rng.uniform(0.0, 360.0), "pitch": 0.0, "roll": 0.0})
    return parts


def build(seed, r):
    import unreal

    eal = unreal.EditorAssetLibrary
    name = f"{r['name']}_s{seed}"
    path = f"{r['folder']}/{name}"
    if not path.startswith("/Game/Sites/_probe/gg_tile/"):
        raise RuntimeError(f"a tile must go under /Game/Sites/_probe/gg_tile/, not {path}")
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    p = unreal.NaniteAssemblyCreateNewParameters()
    p.set_editor_property("target_directory", unreal.DirectoryPath(r["folder"]))
    p.set_editor_property("asset_name", name)
    p.set_editor_property("overwrite_existing", True)
    b = unreal.NaniteAssemblyStaticMeshBuilder.begin_new_static_mesh_assembly_build(p)
    if b is None:
        raise RuntimeError("begin_new_static_mesh_assembly_build gave no builder")
    leaves = [eal.load_asset(m) for m in r["leaf_meshes"]]
    twig = eal.load_asset(r["twig_mesh"])
    parts = layout(seed, r)
    groups = {}
    for q in parts:
        mesh = twig if q["mesh"] is None else leaves[q["mesh"]]
        t = unreal.Transform(location=unreal.Vector(q["x"], q["y"], q["z"]),
                             rotation=unreal.Rotator(roll=q["roll"], pitch=q["pitch"], yaw=q["yaw"]))
        groups.setdefault(mesh.get_path_name(), (mesh, []))[1].append(t)
    added = {k: bool(b.add_assembly_parts(m, ts, unreal.NaniteAssemblyMaterialMergeOptions()))
             for k, (m, ts) in groups.items()}
    done = b.finish_assembly_build()
    ok_finish, mesh = done if isinstance(done, tuple) else (done is not None, done)
    out = {"seed": seed, "path": path, "parts": len(parts), "leaves": sum(q["kind"] == "leaf" for q in parts),
           "twigs": sum(q["kind"] == "twig" for q in parts), "added": added, "finish": bool(ok_finish)}
    if mesh is not None:
        lo, hi = mesh.get_bounding_box().min, mesh.get_bounding_box().max
        out.update(nanite=bool(mesh.get_editor_property("nanite_settings").get_editor_property("enabled")),
                   valid_nanite=mesh.has_valid_nanite_data(),
                   nanite_triangles=mesh.get_num_nanite_triangles(),
                   materials=len(mesh.get_editor_property("static_materials")),
                   bounds_cm=[[round(lo.x), round(lo.y), round(lo.z, 1)],
                              [round(hi.x), round(hi.y), round(hi.z, 1)]],
                   saved=eal.save_asset(path, False))
    out["ok"] = bool(out["finish"] and all(added.values()) and out.get("valid_nanite") and out.get("saved"))
    return out


def main():
    r = recipe(json.loads(os.environ["GG_TILE"]) if os.environ.get("GG_TILE") else None)
    outs = [build(s, r) for s in r["seeds"]]
    ok = all(o["ok"] for o in outs)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(outs)} tiles built" if ok else "tile build FAILED",
                   "metrics": {"recipe": {k: v for k, v in r.items() if k != "_about"}, "tiles": outs}},
                  f, indent=1)
    if not ok:
        raise RuntimeError(f"a tile build failed: {outs}")


if os.environ.get("UEKIT_SENTINEL"):
    main()
