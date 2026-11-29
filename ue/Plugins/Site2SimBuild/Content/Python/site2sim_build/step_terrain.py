"""step: the landscape, its height image and its paint layers, exactly as build.json states them."""

import unreal

from site2sim_build import common
from site2sim_build import tuning as T

NAME = "step_terrain"
# the layer infos stay: the editor still holds them after the landscape goes, and deleting them then
# fails with an ensure. a rerun loads and reuses them
CLEAR_FOLDER = False


def centre_cm(b):
    """create_landscape takes the landscape's centre, build.json the actor's corner on vertex 0, 0.
    half the quads per axis apart, in the build file's own scale."""
    loc, sc, n = b["location_cm"], b["scale_cm"], b["landscape"]["vertices"]
    half = (n - 1) / 2
    return unreal.Vector(loc["x"] + half * sc["x"], loc["y"] + half * sc["y"], loc["z"])


def set_merge_cvars(ctx):
    """the merge runs later, when something reads or saves the landscape, so the variables stay set for
    the rest of the build process"""
    for name, value in T.LANDSCAPE_MERGE_CVARS.items():
        unreal.SystemLibrary.execute_console_command(None, f"{name} {value}")
        got = unreal.SystemLibrary.get_console_variable_int_value(name)
        if got != value:
            raise RuntimeError(f"{name} is {got} after setting it to {value}")
        ctx.out[f"cvar:{name}"] = got


def run(ctx):
    b = ctx.build
    set_merge_cvars(ctx)
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    lay, hm, sc, rot = b["landscape"], b["heightmap"], b["scale_cm"], b["rotation_deg"]
    if hm["flip_x"] or hm["flip_y"]:
        # the recipe imports north up as is. a flip is a package change, not an engine one
        raise RuntimeError("build.json asks for a flipped height image, which this step does not do")
    landscape = ctx.timed(
        "create_landscape", les.create_landscape, centre_cm(b),
        unreal.Rotator(roll=rot["roll"], pitch=rot["pitch"], yaw=rot["yaw"]),
        unreal.Vector(sc["x"], sc["y"], sc["z"]),
        unreal.IntPoint(lay["components"], lay["components"]), lay["sections"], lay["quads_per_section"],
        None, T.WORLD_PARTITION_GRID_SIZE)
    if landscape is None:
        raise RuntimeError("create_landscape returned None")
    res = les.get_landscape_resolution(landscape)
    ctx.out["resolution"] = [res.x, res.y]
    if [res.x, res.y] != [lay["vertices"], lay["vertices"]]:
        raise RuntimeError(f"landscape is {res.x} x {res.y}, build.json wants {lay['vertices']}")
    at = landscape.get_actor_location()
    ctx.out["actor_location_cm"] = [at.x, at.y, at.z]
    want = b["location_cm"]
    off = max(abs(at.x - want["x"]), abs(at.y - want["y"]), abs(at.z - want["z"]))
    if off > T.LOCATION_TOL_CM:
        raise RuntimeError(f"the landscape actor is at {ctx.out['actor_location_cm']}, build.json says {want}")
    folder = ctx.folder(NAME)
    infos = {}
    for p in b.get("paint_layers", []):
        n = p["name"]
        # a rerun cannot delete the layer infos while the editor still holds them, so it reuses them
        path = f"{folder}/{n}_LayerInfo"
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            infos[n] = ctx.timed(f"load_target_layer_info:{n}", unreal.EditorAssetLibrary.load_asset, path)
        else:
            infos[n] = ctx.timed(f"create_target_layer_info:{n}", les.create_target_layer_info, n, folder)
        ctx.timed(f"add_target_layer:{n}", les.add_target_layer, landscape, n, None)
        ctx.timed(f"set_target_layer_info:{n}", les.set_target_layer_info, landscape, n, infos[n])
    ctx.out["target_layers"] = [str(x) for x in les.get_target_layer_names(landscape)]
    ctx.timed("import_heightmap_from_file", les.import_heightmap_from_file, landscape, T.EDIT_LAYER,
              ctx.file(hm["file"]), False, False)
    for p in b.get("paint_layers", []):
        ctx.timed(f"import_weightmap_from_file:{p['name']}", les.import_weightmap_from_file, landscape,
                  T.EDIT_LAYER, p["name"], ctx.file(p["file"]), False, False)
    # the landscape and every streaming proxy it made carry the tag, so a rerun finds them all
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    proxies = [a for a in actors if isinstance(a, unreal.LandscapeStreamingProxy)]
    for a in [landscape, *proxies]:
        common.mark(a, NAME)
    ctx.out["landscape"] = landscape.get_name()
    ctx.out["proxies"] = len(proxies)
    for n, info in infos.items():
        ctx.out[f"save_layer_info:{n}"] = unreal.EditorAssetLibrary.save_loaded_asset(info, False)
