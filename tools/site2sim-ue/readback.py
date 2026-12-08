"""the read-back, run inside unreal in its own process by `uekit.py run`: load a built level and read it at
the package's checkpoints. it judges nothing, judge.py does that outside the engine.

env: S2S_CHECKPOINTS (unreal/checkpoints.json), S2S_LEVEL, S2S_READBACK_OUT (where the readings go),
S2S_WEIGHTS_OUT (optional, a folder for every layer's merged weights, weights_judge.py's dump),
S2S_TREES_OUT and S2S_TREES_VARIANTS (optional, trees_judge.py's dump and a JSON object of variant to path).
reads per height point the merged height and the stored edit layer's height from the landscape's own
data, and the height a straight-down trace hits. per weight point, each paint layer's merged weight.
"""

import json
import math
import os
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
# the build plugin's tuning names the light step's tag and the variables to read
sys.path.insert(0, os.path.join(HERE, "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python"))
from site2sim_build import scatter_dump, trees_dump  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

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


def write_weights(path, data):
    with open(path, "wb") as f:
        f.write(bytes(int(round(v * 255)) for v in data))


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
    textures, own, beside = set(), set(), {}
    folder = mat.get_path_name().rsplit("/", 1)[0] + "/"
    for e in mel.get_material_expressions(mat):
        if isinstance(e, unreal.MaterialExpressionTextureSample):
            t = e.get_editor_property("texture")
            if t is not None:
                textures.add(t.get_path_name())
                if e.get_editor_property("sampler_source") == own_sampler:
                    # a sample with its texture's own sampler takes one of the limited slots
                    own.add(t.get_path_name())
                if t.get_path_name().startswith(folder):
                    # a texture the build made from the package (the wet score): its size and encoding
                    c = t.get_editor_property("compression_settings")
                    beside[t.get_name()] = {"size": [t.blueprint_get_size_x(), t.blueprint_get_size_y()],
                                            "srgb": bool(t.get_editor_property("srgb")),
                                            "compression": getattr(c, "name", str(c))}
    return {"path": mat.get_path_name(), "errors": [str(e) for e in errors], "samplers": len(own),
            "nodes": mel.get_num_material_expressions(mat), "textures": sorted(textures), "made": beside}


def light():
    """what the light step made, read off the actors carrying its tag, and the console variables that say
    which lumen tracing, shadows and megalights the project runs. judged in judge.light_fails."""
    tag = T.TAG_PREFIX + "step_light"
    actors = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
              if tag in [str(t) for t in a.get_editor_property("tags")]]
    got = {"tagged": len(actors), "suns": [], "sky_lights": [], "fogs": [], "volumes": [], "clouds": 0}
    for a in actors:
        if isinstance(a, unreal.DirectionalLight):
            c = a.light_component
            got["suns"].append({"lux": c.get_editor_property("intensity"),
                                "atmosphere_sun": c.get_editor_property("atmosphere_sun_light"),
                                "disc_deg": c.get_editor_property("light_source_angle")})
        elif isinstance(a, unreal.SkyLight):
            c = a.get_editor_property("light_component")
            got["sky_lights"].append({"real_time_capture": c.get_editor_property("real_time_capture")})
        elif isinstance(a, unreal.ExponentialHeightFog):
            c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            got["fogs"].append({"density": c.get_editor_property("fog_density"),
                                "volumetric": c.get_editor_property("enable_volumetric_fog")})
        elif isinstance(a, unreal.PostProcessVolume):
            st = a.get_editor_property("settings")
            method = st.get_editor_property("auto_exposure_method")
            manual = (st.get_editor_property("override_auto_exposure_method")
                      and method == unreal.AutoExposureMethod.AEM_MANUAL)
            hist = (st.get_editor_property("override_auto_exposure_method")
                    and method == unreal.AutoExposureMethod.AEM_HISTOGRAM)
            phys = bool(st.get_editor_property("override_auto_exposure_apply_physical_camera_exposure")
                        and st.get_editor_property("auto_exposure_apply_physical_camera_exposure"))
            f, sh, iso = (st.get_editor_property(k) for k in
                          ("depth_of_field_fstop", "camera_shutter_speed", "camera_iso"))
            got["volumes"].append({
                "unbound": a.get_editor_property("unbound"),
                "method": "manual" if manual else "histogram" if hist else str(method),
                "min_ev100": st.get_editor_property("auto_exposure_min_brightness"),
                "max_ev100": st.get_editor_property("auto_exposure_max_brightness"),
                "physical_camera": phys, "ev100": math.log2(f * f * sh * 100.0 / max(1.0, iso)),
                "gi": str(st.get_editor_property("dynamic_global_illumination_method")),
                "reflections": str(st.get_editor_property("reflection_method"))})
        elif isinstance(a, unreal.VolumetricCloud):
            got["clouds"] += 1
    got["cvars"] = {c: unreal.SystemLibrary.get_console_variable_int_value(c)
                    for c in T.LIGHT_READBACK_CVARS}
    return got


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
    weights_out = os.environ.get("S2S_WEIGHTS_OUT")
    for layer in cps["paint_layers"]:
        data = timed(sec, f"get_weightmap_data:merged:{layer}", les.get_weightmap_data, ls, MERGED, layer)
        for w, p in zip(weights, cps["weights"], strict=True):
            w["merged"][layer] = data[p["row"] * res.x + p["col"]]
        if weights_out:
            # the engine hands out weight / 255 as floats, so rounding gives the stored byte back
            path = os.path.join(weights_out, f"w_merged_{layer}.bin")
            timed(sec, f"write_weights:{layer}", write_weights, path, data)
    out["weights"] = weights
    out["material"] = material(ls, sec)
    out["light"] = timed(sec, "light", light)
    # the scatter: every instance's class and place for the judge, and one facts row per component
    scatter_out = os.environ.get("S2S_SCATTER_OUT")
    if scatter_out:
        rows, facts = timed(sec, "scatter_dump", scatter_dump.read, scatter_dump.volumes())
        with open(scatter_out, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        out["scatter"] = {"instances": len(rows), "components": facts}
    # the trees: every instance's row id, place, yaw, scale and the ground traced under it, for the judge
    trees_out = os.environ.get("S2S_TREES_OUT")
    if trees_out:
        top, bottom = cfg["trace_top_cm"], cfg["trace_bottom_cm"]
        inst, facts, hits = timed(sec, "trees_dump", trees_dump.read, top, bottom)
        variants = json.loads(os.environ["S2S_TREES_VARIANTS"])
        dump = {"bounds_m": trees_dump.bounds_m(variants), "instances": inst}
        with open(trees_out, "w", encoding="utf-8") as f:
            json.dump(dump, f)
        out["trees"] = {"instances": len(inst), "components": len(facts), "trace_hits": hits,
                        "bounds_m": dump["bounds_m"], "facts": facts[:8]}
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
