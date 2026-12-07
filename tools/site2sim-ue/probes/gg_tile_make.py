"""lane gg block 2: ground tiles built by the engine's nanite assembly builder. runs as
`uekit.py run --ue-arg -EnablePlugins=NaniteAssemblyEditorUtils` (commandlet), the plugin on for this run
only. the leaf litter recipe gg_tile.json lives with the build (site2sim_build/gg_tile.json, block 3 prep,
read through leaf_tile.py), another recipe is a json file beside this one named by env GG_RECIPE
(gg_lawn.json). env GG_VARIANT picks one of its variants (part f, else its default_variant), and env
GG_TILE (JSON) overrides any of its keys for a tuning round. env GG_ROOT (block 3) moves every probe path of
the recipe under another folder of /Game/Sites/ (the shared one the site build loads), default the probe
folder. one tile per seed, saved as <folder>/<name>_s<seed>. the parts are only read, only the new tiles are
saved. layout() is pure and tested, the rest is glue. the sentinel holds each tile's parts and what the engine
said.
"""

import json
import math
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
from site2sim_build import leaf_tile as L  # noqa: E402

SUBFOLDERS = ("gg_tile", "gg_lawn")
pick_variant = L.pick_variant


def folders(root=L.PROBE_ROOT):
    """the folders a tile may be saved in under a root."""
    root = L.check_root(root)
    return tuple(f"{root}/{s}/" for s in SUBFOLDERS)


# the probe folders, the default
FOLDERS = folders()


def rebased(r, root):
    """the recipe with its folder, part meshes and twig mesh moved from the probe root under root."""
    out = dict(r)
    out["folder"] = L.rebase(r["folder"], root)
    out["part_meshes"] = [L.rebase(m, root) for m in r["part_meshes"]]
    if r.get("twig_mesh"):
        out["twig_mesh"] = L.rebase(r["twig_mesh"], root)
    return out


def recipe(override=None, name="gg_tile.json", variant=None, root=L.PROBE_ROOT):
    raw = L.raw() if name == "gg_tile.json" else json.loads((HERE / name).read_text(encoding="utf-8"))
    r = pick_variant(raw, variant)
    r.update(override or {})
    return rebased(r, root)


def twig_count(seed, r, rng):
    """twig_seeds (a list) gives exactly one twig to those seeds and none to the rest, so one tile in three
    has a branch with seeds 1 to 3. without it, a count drawn inside twigs [lo, hi]."""
    if "twig_seeds" in r:
        return 1 if seed in r["twig_seeds"] else 0
    lo, hi = r.get("twigs", [0, 0])
    return rng.randint(lo, hi)


def needs_twig(r):
    """True when some seed of the recipe lays out a twig, so the twig mesh must exist. a variant with no twig
    seeds has no twig copy under a root other than the probe folder (block 3 run)."""
    if "twig_seeds" in r:
        return any(s in r["twig_seeds"] for s in r["seeds"])
    return r.get("twigs", [0, 0])[1] > 0


def stick_rows(sticks, variant, root=L.PROBE_ROOT):
    """part h2: the sticks out of the baked tile, as their own grass variety rows [mesh, density per 100 m2,
    end_m, jitter, extras], one per stick mesh (leaf_tile.stick_rows): the grass system gives each stick its
    own size inside scale and its own turn. the density is the variant's own, so the sticks thin out with the
    leaves. jitter None is the engine's."""
    return [[s["mesh"], s["density_per_100m2"], s["end_cull_m"], None,
             {"scale": list(s["scale"]), "random_turn": s["random_turn"]}]
            for s in L.stick_rows(sticks, variant, root)]


def layout(seed, r, tops=None):
    """the tile's parts for one seed: a list of {kind, mesh (index into part_meshes, or None for a twig),
    x, y, z, yaw, pitch, roll, sz} in cm and degrees, about the tile's centre. parts sit on a jittered grid
    of k x k cells (k the smallest square at or over the count), cells drawn at random, so no two parts share
    a cell and the cover is even. the mesh is drawn by part_weights (equal without). the tilt is a cone:
    angle max * sqrt(u), so tilts spread evenly over it. sz is the height scale: 1, or with height_cm [lo, hi]
    a height drawn inside it over the mesh's top above its pivot (tops, cm, one per mesh)."""
    rng = random.Random(seed)
    n, s = int(r["parts"]), float(r["tile_cm"])
    meshes = r["part_meshes"]
    weights = r.get("part_weights") or [1.0] * len(meshes)
    if len(weights) != len(meshes):
        raise ValueError(f"{len(weights)} part_weights for {len(meshes)} part_meshes")
    if r.get("height_cm") and (tops is None or len(tops) != len(meshes)):
        raise ValueError("height_cm needs the top of every part mesh")
    k = math.ceil(math.sqrt(n)) if n else 0
    cells = rng.sample(range(k * k), n) if n else []
    parts = []
    for c in cells:
        t = r["tilt_max_deg"] * math.sqrt(rng.random())
        phi = rng.uniform(0.0, 2.0 * math.pi)
        m = rng.choices(range(len(meshes)), weights)[0]
        sz = rng.uniform(*r["height_cm"]) / tops[m] if r.get("height_cm") else 1.0
        parts.append({"kind": "part", "mesh": m,
                      "x": ((c % k) + rng.random()) / k * s - s / 2,
                      "y": ((c // k) + rng.random()) / k * s - s / 2,
                      "z": rng.uniform(*r["lift_cm"]), "yaw": rng.uniform(0.0, 360.0),
                      "pitch": t * math.cos(phi), "roll": t * math.sin(phi), "sz": sz})
    for _ in range(twig_count(seed, r, rng)):
        parts.append({"kind": "twig", "mesh": None,
                      "x": rng.uniform(-s / 2, s / 2), "y": rng.uniform(-s / 2, s / 2),
                      "z": 0.0, "yaw": rng.uniform(0.0, 360.0), "pitch": 0.0, "roll": 0.0, "sz": 1.0})
    return parts


def build(seed, r):
    import unreal

    eal = unreal.EditorAssetLibrary
    name = f"{r['name']}_s{seed}"
    path = f"{r['folder']}/{name}"
    allowed = folders(r.get("root", L.PROBE_ROOT))
    if not path.startswith(allowed):
        raise RuntimeError(f"a tile must go under {allowed}, not {path}")
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    p = unreal.NaniteAssemblyCreateNewParameters()
    p.set_editor_property("target_directory", unreal.DirectoryPath(r["folder"]))
    p.set_editor_property("asset_name", name)
    p.set_editor_property("overwrite_existing", True)
    b = unreal.NaniteAssemblyStaticMeshBuilder.begin_new_static_mesh_assembly_build(p)
    if b is None:
        raise RuntimeError("begin_new_static_mesh_assembly_build gave no builder")
    meshes = [eal.load_asset(m) for m in r["part_meshes"]]
    # a part's top above its pivot, for the height scale
    tops = [m.get_bounding_box().max.z for m in meshes]
    parts = layout(seed, r, tops)
    twig = eal.load_asset(r["twig_mesh"]) if needs_twig(r) and r.get("twig_mesh") else None
    if twig is None and any(q["kind"] == "twig" for q in parts):
        raise RuntimeError("the layout has twigs and the recipe no twig_mesh")
    groups = {}
    for q in parts:
        mesh = twig if q["mesh"] is None else meshes[q["mesh"]]
        t = unreal.Transform(location=unreal.Vector(q["x"], q["y"], q["z"]),
                             rotation=unreal.Rotator(roll=q["roll"], pitch=q["pitch"], yaw=q["yaw"]),
                             scale=unreal.Vector(1.0, 1.0, q["sz"]))
        groups.setdefault(mesh.get_path_name(), (mesh, []))[1].append(t)
    added = {k: bool(b.add_assembly_parts(m, ts, unreal.NaniteAssemblyMaterialMergeOptions()))
             for k, (m, ts) in groups.items()}
    done = b.finish_assembly_build()
    ok_finish, mesh = done if isinstance(done, tuple) else (done is not None, done)
    szs = [q["sz"] for q in parts if q["kind"] == "part"]
    out = {"seed": seed, "path": path, "parts": len(parts), "main_parts": len(szs),
           "twigs": sum(q["kind"] == "twig" for q in parts),
           "per_mesh": [sum(q["mesh"] == i for q in parts) for i in range(len(meshes))],
           "tops_cm": [round(v, 2) for v in tops], "sz_range": [round(min(szs), 3), round(max(szs), 3)] if szs
           else None, "added": added, "finish": bool(ok_finish)}
    if mesh is not None:
        ns = mesh.get_editor_property("nanite_settings")
        if r.get("shape"):
            ns.set_editor_property("shape_preservation", getattr(unreal.NaniteShapePreservation, r["shape"]))
            # the post edit change rebuilds the tile's nanite data with the shape preservation
            mesh.set_editor_property("nanite_settings", ns)
            ns = mesh.get_editor_property("nanite_settings")
        lo, hi = mesh.get_bounding_box().min, mesh.get_bounding_box().max
        out.update(nanite=bool(ns.get_editor_property("enabled")),
                   shape=str(ns.get_editor_property("shape_preservation")),
                   valid_nanite=mesh.has_valid_nanite_data(),
                   nanite_triangles=mesh.get_num_nanite_triangles(),
                   materials=len(mesh.get_editor_property("static_materials")),
                   bounds_cm=[[round(lo.x), round(lo.y), round(lo.z, 1)],
                              [round(hi.x), round(hi.y), round(hi.z, 1)]],
                   saved=eal.save_asset(path, False))
    out["ok"] = bool(out["finish"] and all(added.values()) and out.get("valid_nanite") and out.get("saved"))
    return out


def main():
    root = L.check_root(os.environ.get("GG_ROOT") or L.PROBE_ROOT)
    r = recipe(json.loads(os.environ["GG_TILE"]) if os.environ.get("GG_TILE") else None,
               os.environ.get("GG_RECIPE", "gg_tile.json"), os.environ.get("GG_VARIANT"), root)
    r["root"] = root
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
