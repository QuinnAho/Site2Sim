"""the read-back, run inside unreal in its own process by `uekit.py run`: load a built level and read it at
the package's checkpoints. it judges nothing, judge.py does that outside the engine.

env: S2S_CHECKPOINTS (unreal/checkpoints.json), S2S_LEVEL, S2S_READBACK_OUT (where the readings go).
reads per height point the merged height and the stored edit layer's height from the landscape's own
data, and the height a straight-down trace hits. per weight point, each paint layer's merged weight.
"""

import json
import os
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
EDIT_LAYER = "Layer"
MERGED = ""  # an empty edit layer name reads the merged result


def config():
    with open(os.path.join(HERE, "s2sue.json"), encoding="utf-8") as f:
        return json.load(f)


def timed(sec, name, fn, *args):
    print(f"site2sim readback: {name}", flush=True)
    t = time.perf_counter()
    try:
        return fn(*args)
    finally:
        sec[name] = round(time.perf_counter() - t, 3)


def trace(world, x, y, top, bottom):
    hit = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(x, y, top), unreal.Vector(x, y, bottom), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True, [], unreal.DrawDebugTrace.NONE, True)
    # HitResult hides its fields from python, to_tuple hands them out in BreakHitResult's order
    p = hit.to_tuple() if hit is not None else None
    if not p or not p[0]:
        return None, None
    return p[5].z, (p[9].get_name() if p[9] else None)


def material(ls, sec):
    """the landscape's material as the saved level has it: its path, what a fresh compile says, and the
    textures its sample nodes read with how many samplers they take. read off the nodes, because outside
    a landscape the layer blend compiles to nothing, and the per-component instances the landscape makes
    for each mix of layers are not reachable from python. nothing is saved."""
    mat = ls.get_editor_property("landscape_material")
    if mat is None:
        return None
    mel = unreal.MaterialEditingLibrary
    errors = timed(sec, "recompile_material", mel.recompile_material, mat)
    own_sampler = unreal.SamplerSourceMode.SSM_FROM_TEXTURE_ASSET
    textures, own = set(), set()
    for e in mel.get_material_expressions(mat):
        if isinstance(e, unreal.MaterialExpressionTextureSample):
            t = e.get_editor_property("texture")
            if t is not None:
                textures.add(t.get_path_name())
                if e.get_editor_property("sampler_source") == own_sampler:
                    # a sample with its texture's own sampler takes one of the limited slots
                    own.add(t.get_path_name())
    return {"path": mat.get_path_name(), "errors": [str(e) for e in errors], "samplers": len(own),
            "nodes": mel.get_num_material_expressions(mat), "textures": sorted(textures)}


def read(cps, level, cfg, sec, out):
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not timed(sec, "load_level", lvl.load_level, level):
        raise RuntimeError(f"load_level failed for {level}")
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    guids = [d.get_editor_property("guid") for d in descs]
    timed(sec, "load_actors", unreal.WorldPartitionBlueprintLibrary.load_actors, guids)
    out["actor_descs"] = len(guids)
    found = les.get_landscapes()
    if not found:
        raise RuntimeError("no landscape in the loaded level")
    out["landscapes"] = len(found)
    ls = found[0]
    res = les.get_landscape_resolution(ls)
    out["resolution"] = [res.x, res.y]
    at = ls.get_actor_location()
    out["actor_location_cm"] = [at.x, at.y, at.z]
    out["paint_layers"] = [str(n) for n in les.get_target_layer_names(ls)]
    merged = timed(sec, "get_heightmap_data:merged", les.get_heightmap_data, ls, MERGED)
    stored = timed(sec, "get_heightmap_data:stored", les.get_heightmap_data, ls, EDIT_LAYER)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    heights = []
    t = time.perf_counter()
    for p in cps["heights"]:
        i = p["row"] * res.x + p["col"]
        z, actor = trace(world, p["x_cm"], p["y_cm"], cfg["trace_top_cm"], cfg["trace_bottom_cm"])
        heights.append({"name": p["name"], "merged_cm": merged[i], "stored_cm": stored[i], "trace_cm": z,
                        "trace_actor": actor})
    sec["traces"] = round(time.perf_counter() - t, 3)
    out["heights"] = heights
    weights = [{"name": p["name"], "merged": {}} for p in cps["weights"]]
    for layer in cps["paint_layers"]:
        data = timed(sec, f"get_weightmap_data:merged:{layer}", les.get_weightmap_data, ls, MERGED, layer)
        for w, p in zip(weights, cps["weights"], strict=True):
            w["merged"][layer] = data[p["row"] * res.x + p["col"]]
    out["weights"] = weights
    out["material"] = material(ls, sec)
    # the player start: a straight-down trace from it must find the ground just below
    starts = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
              if isinstance(a, unreal.PlayerStart)]
    out["starts"] = []
    for s in starts:
        at = s.get_actor_location()
        z, actor = trace(world, at.x, at.y, at.z, cfg["trace_bottom_cm"])
        out["starts"].append({"name": s.get_name(), "location_cm": [at.x, at.y, at.z], "ground_cm": z,
                              "ground_actor": actor})


def main():
    level, out_path = os.environ["S2S_LEVEL"], os.environ["S2S_READBACK_OUT"]
    with open(os.environ["S2S_CHECKPOINTS"], encoding="utf-8") as f:
        cps = json.load(f)
    sec, out = {}, {"level": level}
    error = None
    try:
        read(cps, level, config(), sec, out)
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-2000:]
    out["seconds"], out["error"] = sec, error
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    note = f"read {len(out.get('heights', []))} heights and {len(out.get('weights', []))} weight points"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        metrics = {"seconds": sec, "error": error, "resolution": out.get("resolution")}
        note = note if not error else f"readback failed: {error}"
        json.dump({"note": note, "metrics": metrics}, f, indent=2)
    if error:
        raise RuntimeError(error)


main()
