"""lane gg block 1, the engine side of the patch fixture. runs inside the kit's windowed editor, called one
function at a time by gg_fixture_mcp.py (JSON in, JSON out, an async function is awaited so the editor ticks).

build     a new level with one flat 126 m landscape (127 x 127 vertices, 1 m quads, nanite off), a sun, a sky
          light and an atmosphere, the cover map as a texture, one grass type with one variety (the nanite
          patch) read from the map's red through the landscape material's grass output
hold      the level viewport realtime on a pose (grass grows only near a view that draws), returns the
          number of grass components on the landscape proxies
depth     a scene capture of the pose's scene depth into a float target, written as raw float32 cm
mask      the engine's capture tool in the nanite mask view (green nanite, red not), as a png
cull, swap_map, console, nanite_stats_shot   the knobs the driver turns between frames
varieties the grass type's varieties (block 2), with an end cull and a shadow switch, per row in part f
base_colour, set_vector, save_assets   part f: the g-buffer's base colour, a tint set live, kept
measure   the cost window (block 2 part c): CSV profiler and GPU profiler captures at a pose
nothing here judges: geometry_judge.py does, outside the engine.
"""
import array
import asyncio
import base64
import os
import runpy

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
EAL = unreal.EditorAssetLibrary
GRASS_NAME = "gg"
FOLDER = "/Game/Sites/_probe/gg_fixture"
CAPTURE_TOOLSET = "SceneCaptureToolset.SceneCaptureToolset"
st = {}


def _world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def console(cmd):
    unreal.SystemLibrary.execute_console_command(_world(), cmd)
    return cmd


def _cover_probe():
    """the cover fixture's map import (no srgb, no mips, nearest, clamp), reused, not copied."""
    if "cover" not in st:
        os.environ["S2S_MODE"] = "frames"
        st["cover"] = runpy.run_path(os.path.join(HERE, "cover_fixture_probe.py"), run_name="gg_cover")
    return st["cover"]


def _set(obj, prop, value, said):
    try:
        obj.set_editor_property(prop, value)
        said[f"{type(obj).__name__}.{prop}"] = "ok"
    except Exception as ex:  # noqa: BLE001 - the probe records what the engine said
        said[f"{type(obj).__name__}.{prop}"] = f"FAILED {type(ex).__name__}: {ex}"[:200]


def _grass_type(fx, said):
    gt = unreal.AssetToolsHelpers.get_asset_tools().create_asset("LGT_gg", FOLDER, unreal.LandscapeGrassType,
                                                                 unreal.LandscapeGrassTypeFactory())
    v = unreal.GrassVariety()
    v.set_editor_property("grass_mesh", EAL.load_asset(fx["mesh"]))
    v.set_editor_property("grass_density", unreal.PerPlatformFloat(fx["density_per_100m2"]))
    v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(int(fx["end_cull_m"] * 100)))
    _set(v, "start_cull_distance", unreal.PerPlatformInt(0), said)
    gt.set_editor_property("grass_varieties", [v])
    EAL.save_loaded_asset(gt, False)
    return gt


def _material(fx, tex, gt, said):
    """lit, a plain soil colour, the map's red into the grass output. the same texture read as
    cover_fixture_probe's material, so a texel stays on its vertex."""
    mel = unreal.MaterialEditingLibrary
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_gg", FOLDER, unreal.Material,
                                                                  unreal.MaterialFactoryNew())
    n = fx["vertices"]
    coords = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeLayerCoords, -900, 0)
    for k, val in (("mapping_type", unreal.TerrainCoordMappingType.TCMT_XY), ("mapping_scale", float(n)),
                   ("mapping_pan_u", 0.5 / n), ("mapping_pan_v", 0.5 / n)):
        _set(coords, k, val, said)
    s = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 0)
    for k, val in (("texture", tex),
                   ("sampler_source", unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS),
                   ("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
                   ("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL), ("const_mip_value", 0)):
        _set(s, k, val, said)
    mel.connect_material_expressions(coords, "", s, "UVs")
    out = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeGrassOutput, -300, 0)
    gi = unreal.GrassInput()
    gi.set_editor_property("name", GRASS_NAME)
    gi.set_editor_property("grass_type", gt)
    out.set_editor_property("grass_types", [gi])
    said["connect tex.R -> grass"] = mel.connect_material_expressions(s, "R", out, GRASS_NAME)
    if fx.get("surface"):
        _surface(mat, fx["surface"], said)
    else:
        soil = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 200)
        soil.set_editor_property("constant", unreal.LinearColor(*fx["soil_rgb"], 1.0))
        mel.connect_material_property(soil, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 350)
        rough.set_editor_property("r", 0.9)
        mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    errors = mel.recompile_material(mat)
    if errors:
        raise RuntimeError(f"the fixture material does not compile: {[str(e) for e in errors][:3]}")
    EAL.save_loaded_asset(mat, False)
    return mat


SURFACE_SAMPLER = {"base_colour": "SAMPLERTYPE_COLOR", "normal": "SAMPLERTYPE_NORMAL",
                   "orm": "SAMPLERTYPE_MASKS"}


def _surface(mat, surface, said):
    """part e: the build's surface in place of the soil colour, read only. its base colour, normal and
    roughness (orm's g) straight down, tiled at the scan's real size as the build tiles it (world xy times
    uv_per_cm). no anti-tile, no parallax: the build's extras are not part of the cost under test."""
    mel = unreal.MaterialEditingLibrary
    wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1200, 400)
    m = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1050, 400)
    for k, v in (("r", True), ("g", True), ("b", False), ("a", False)):
        m.set_editor_property(k, v)
    mel.connect_material_expressions(wp, "", m, "")
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -900, 400)
    uv.set_editor_property("const_b", float(surface["uv_per_cm"]))
    mel.connect_material_expressions(m, "", uv, "A")
    reads = {}
    for i, (key, path) in enumerate(sorted(surface["textures"].items())):
        t = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 400 + 250 * i)
        _set(t, "texture", EAL.load_asset(path), said)
        _set(t, "sampler_type", getattr(unreal.MaterialSamplerType, SURFACE_SAMPLER[key]), said)
        _set(t, "sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, said)
        mel.connect_material_expressions(uv, "", t, "UVs")
        reads[key] = t
    P = unreal.MaterialProperty
    colour, pin = reads["base_colour"], "RGB"
    if surface.get("albedo_gain"):  # part g: the build's lift, a plain multiply of the base colour
        g = surface["albedo_gain"]
        lift = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -350, 400)
        k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -500, 600)
        k.set_editor_property("constant", unreal.LinearColor(g, g, g, 1.0))
        mel.connect_material_expressions(colour, "RGB", lift, "A")
        mel.connect_material_expressions(k, "", lift, "B")
        colour, pin = lift, ""
        said["surface albedo gain"] = g
    said["surface base colour"] = mel.connect_material_property(colour, pin, P.MP_BASE_COLOR)
    if "normal" in reads:
        said["surface normal"] = mel.connect_material_property(reads["normal"], "RGB", P.MP_NORMAL)
    if "orm" in reads:
        said["surface roughness"] = mel.connect_material_property(reads["orm"], "G", P.MP_ROUGHNESS)


def _light(said):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000),
                                     unreal.Rotator(roll=0, pitch=-40, yaw=-60))
    _set(sun.light_component, "atmosphere_sun_light", True, said)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    _set(sky.light_component, "real_time_capture", True, said)
    _set(sky.light_component, "mobility", unreal.ComponentMobility.MOVABLE, said)


def build(fx):
    """the fixture level, from fx (fixture.json's values, with dir). returns what the engine said."""
    said = {}
    if EAL.does_directory_exist(FOLDER):
        EAL.delete_directory(FOLDER)
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not lvl.new_level(fx["level"], True):
        raise RuntimeError(f"new_level failed for {fx['level']}")
    q, n = fx["quad_cm"], fx["vertices"]
    half = (n - 1) * q / 2
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    # create_landscape takes the middle. 1 component of 2 x 2 sections of 63 quads is 127 vertices a side
    ls = les.create_landscape(unreal.Vector(half, half, 0.0), unreal.Rotator(0, 0, 0),
                              unreal.Vector(q, q, 100),
                              unreal.IntPoint(1, 1), 2, (n - 1) // 2, None, 1)
    _set(ls, "enable_nanite", False, said)
    lo, ext = ls.get_actor_bounds(False)
    said["landscape_bounds_cm"] = [[round(lo.x - ext.x), round(lo.y - ext.y)], [round(lo.x + ext.x),
                                                                                round(lo.y + ext.y)]]
    cov = _cover_probe()
    tex = cov["import_map"]({**fx, "map": fx["maps"][fx["map"]]}, "map", FOLDER)
    gt = _grass_type(fx, said)
    st["gt"], st["fx"] = gt.get_path_name(), fx
    ls.set_editor_property("landscape_material", _material(fx, tex, gt, said))
    _light(said)
    said["saved"] = lvl.save_current_level()
    for c in fx["cvars"]:
        console(c)
    console("grass.FlushCache")
    return said


def swap_map(name):
    fx = st["fx"]
    _cover_probe()["import_map"]({**fx, "map": fx["maps"][name]}, "map", FOLDER)
    console("grass.FlushCache")
    return f"map {name} in, flushed"


def cull(end_m):
    """the variety's end cull, then a flush so the grass is built again."""
    gt = EAL.load_asset(st["gt"])
    vs = list(gt.get_editor_property("grass_varieties"))
    vs[0].set_editor_property("end_cull_distance", unreal.PerPlatformInt(int(end_m * 100)))
    gt.set_editor_property("grass_varieties", vs)
    EAL.save_loaded_asset(gt, False)
    console("grass.FlushCache")
    return int(gt.get_editor_property("grass_varieties")[0].get_editor_property("end_cull_distance").default)


def _loc_rot(pose):
    loc, rot = pose["location"], pose["rotation"]
    return (unreal.Vector(loc["x"], loc["y"], loc["z"]),
            unreal.Rotator(roll=rot["roll"], pitch=rot["pitch"], yaw=rot["yaw"]))


def hold(pose):
    loc, rot = _loc_rot(pose)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_set_viewport_realtime(True)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(loc, rot)
    n = 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if isinstance(a, unreal.LandscapeProxy):
            n += len(a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent))
    return n


async def _capture(pose, settle, source):
    """a scene capture of the pose into a float target, settle renders, the pixels as linear colours."""
    loc, rot = _loc_rot(pose)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, loc, rot, transient=True)
    try:
        comp = cap.capture_component2d
        w, h = pose["width"], pose["height"]
        rt = unreal.RenderingLibrary.create_render_target2d(_world(), w, h,
                                                            unreal.TextureRenderTargetFormat.RTF_RGBA32F)
        comp.set_editor_properties({"texture_target": rt, "capture_source": source,
                                    "capture_every_frame": False, "capture_on_movement": False,
                                    "always_persist_rendering_state": True, "fov_angle": pose["fov"]})
        for i in range(settle):
            comp.capture_scene()
            if i % 8 == 7:
                await asyncio.sleep(0.05)
        px = unreal.RenderingLibrary.read_render_target_raw(_world(), rt, False)
        if isinstance(px, tuple):
            # a bool return and the out array: keep the array
            px = next(x for x in px if hasattr(x, "__len__"))
        if len(px) != w * h:
            raise RuntimeError(f"read {len(px)} pixels, want {w * h}")
        return px
    finally:
        cap.destroy_actor()


async def depth(pose, out_path, settle):
    """scene depth (cm along the view axis) into a float target, raw float32 rows top down."""
    px = await _capture(pose, settle, unreal.SceneCaptureSource.SCS_SCENE_DEPTH)
    vals = array.array("f", (c.r for c in px))
    with open(out_path, "wb") as f:
        vals.tofile(f)
    return {"path": out_path, "n": len(vals), "min": min(vals), "max": max(vals)}


async def base_colour(pose, out_path, settle):
    """part f: the g-buffer's base colour (linear, before light) into a float target, raw float32 rgb rows
    top down, read by gg_colour.read_capture."""
    px = await _capture(pose, settle, unreal.SceneCaptureSource.SCS_BASE_COLOR)
    vals = array.array("f")
    for c in px:
        vals.extend((c.r, c.g, c.b))
    with open(out_path, "wb") as f:
        vals.tofile(f)
    return {"path": out_path, "n": len(px)}


def set_vector(paths, name, rgba):
    """part f: one vector parameter on each material instance, live (no shader compile for a value)."""
    mel = unreal.MaterialEditingLibrary
    got = {}
    for p in paths:
        mi = EAL.load_asset(p)
        mel.set_material_instance_vector_parameter_value(mi, name, unreal.LinearColor(*rgba))
        mel.update_material_instance(mi)
        c = mel.get_material_instance_vector_parameter_value(mi, name)
        got[p] = [round(c.r, 4), round(c.g, 4), round(c.b, 4), round(c.a, 4)]
    return got


def set_scalar(paths, name, value):
    """part h: one scalar parameter on each material instance, live, read back (a name the chain does not
    have reads 0)."""
    mel = unreal.MaterialEditingLibrary
    got = {}
    for p in paths:
        mi = EAL.load_asset(p)
        mel.set_material_instance_scalar_parameter_value(mi, name, float(value))
        mel.update_material_instance(mi)
        got[p] = round(mel.get_material_instance_scalar_parameter_value(mi, name), 4)
    return got


def save_assets(paths):
    return {p: bool(EAL.save_asset(p, False)) for p in paths}


async def mask(pose, out_path):
    """the engine's capture tool in the nanite visualisation, sub-mode Mask."""
    from toolset_registry import execute_tool
    from verify_kit import rules

    loc, rot = pose["location"], pose["rotation"]
    worlds = (await execute_tool(CAPTURE_TOOLSET, "ListWorlds", {})).get("returnValue")
    args = rules.capture_args(rules.editor_world(worlds), loc, rot, pose["fov"], "VisualizeNanite",
                              pose["width"], pose["height"], 1.0)
    args["options"]["visualizationSubMode"] = "Mask"
    answer = await execute_tool(CAPTURE_TOOLSET, "Capture", args)
    image = rules.find_image(answer)
    if not image or not image[1]:
        raise RuntimeError(f"no image from the mask capture: {str(answer)[:300]}")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(image[1]))
    rv = answer.get("returnValue") if isinstance(answer, dict) else None
    return {"path": out_path, "warnings": rv.get("warnings", []) if isinstance(rv, dict) else []}


async def viewport_shot(out_path, wait_sec):
    """the level viewport as it draws, with whatever overlay is on (NaniteStats), through the capture tool."""
    from toolset_registry import execute_tool
    from verify_kit import rules

    await asyncio.sleep(wait_sec)
    answer = await execute_tool(CAPTURE_TOOLSET, "CaptureEditorViewport", {})
    image = rules.find_image(answer)
    if not image or not image[1]:
        return {"path": None, "answer": str(answer)[:300]}
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(image[1]))
    return {"path": out_path}


def variety(mesh, density_per_100m2):
    """the one variety's mesh and density, then a flush so the grass is built again."""
    gt = EAL.load_asset(st["gt"])
    vs = list(gt.get_editor_property("grass_varieties"))
    vs[0].set_editor_property("grass_mesh", EAL.load_asset(mesh))
    vs[0].set_editor_property("grass_density", unreal.PerPlatformFloat(density_per_100m2))
    gt.set_editor_property("grass_varieties", vs)
    EAL.save_loaded_asset(gt, False)
    console("grass.FlushCache")
    return f"{mesh} at {density_per_100m2} per 100 m2"


def varieties(rows, end_m, shadow=True, jitter=None, start_m=0.0):
    """block 2: the grass type's varieties, one per [mesh, density per 100 m2] row, all at one end cull and
    one shadow setting, then a flush so the grass is built again. jitter is the grid's placement jitter
    (the engine's default is a jittered grid at 1.0). start_m is the start cull (part e, the tiles' end)."""
    gt = EAL.load_asset(st["gt"])
    vs = []
    for row in rows:
        # part f: a row [mesh, density, end_m, jitter] carries its own end cull and jitter, so the tiles end
        # over a spread of distances
        mesh, density = row[0], row[1]
        row_end = row[2] if len(row) > 2 and row[2] is not None else end_m
        row_jitter = row[3] if len(row) > 3 else jitter
        v = unreal.GrassVariety()
        v.set_editor_property("grass_mesh", EAL.load_asset(mesh))
        v.set_editor_property("grass_density", unreal.PerPlatformFloat(density))
        v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(int(start_m * 100)))
        v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(int(row_end * 100)))
        v.set_editor_property("cast_dynamic_shadow", bool(shadow))
        if row_jitter is not None:
            v.set_editor_property("placement_jitter", float(row_jitter))
        # part h2: a fifth item gives the grass system's own size range (uniform, ScaleX) and turn
        extras = row[4] if len(row) > 4 and row[4] else {}
        if extras.get("scale"):
            fi = unreal.FloatInterval()
            fi.set_editor_property("min", float(extras["scale"][0]))
            fi.set_editor_property("max", float(extras["scale"][1]))
            v.set_editor_property("scaling", unreal.GrassScaling.UNIFORM)
            v.set_editor_property("scale_x", fi)
        if "random_turn" in extras:
            v.set_editor_property("random_rotation", bool(extras["random_turn"]))
        vs.append(v)
    gt.set_editor_property("grass_varieties", vs)
    EAL.save_loaded_asset(gt, False)
    console("grass.FlushCache")
    # read back from the saved type, so a size range the engine dropped shows in the log
    back = [[round(x.get_editor_property("scale_x").get_editor_property(k), 3) for k in ("min", "max")]
            + [bool(x.get_editor_property("random_rotation"))]
            for x in EAL.load_asset(st["gt"]).get_editor_property("grass_varieties")]
    return (f"{len(vs)} varieties, cull {start_m} to {end_m} m, shadow {bool(shadow)}, jitter {jitter}, "
            f"scale and turn {back}")


def viewport_size():
    got = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_level_viewport_size()
    if isinstance(got, tuple):
        got = next((x for x in got if hasattr(x, "x")), None)
    return [got.x, got.y] if got is not None else None


GPU_TOOLSET = "PerfToolset.GpuProfilerToolset"


async def measure(pose, cvars, warmup, seconds, invalidate, profiles):
    """block 2 part c, the cost window: the level viewport realtime on the pose, the CSV profiler over
    seconds, then profiles GPU profiler captures. with invalidate the level viewport is invalidated on every
    slate tick, so every frame draws the scene: the engine's GPU profiler tool notes that an agent-driven
    editor otherwise draws slate-only frames even with realtime on (GpuProfilerToolset.cpp)."""
    import glob
    import time

    from toolset_registry import execute_tool

    world = _world()
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    for c in cvars:
        unreal.SystemLibrary.execute_console_command(world, c)
    lvl.editor_set_viewport_realtime(True)
    loc, rot = _loc_rot(pose)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(loc, rot)
    ticks = []

    def tick(dt):
        ticks.append(dt)
        if invalidate:
            lvl.editor_invalidate_viewports()

    handle = unreal.register_slate_post_tick_callback(tick)
    try:
        await asyncio.sleep(warmup)
        csv_dir = os.path.join(unreal.Paths.project_saved_dir(), "Profiling", "CSV")
        before = set(glob.glob(os.path.join(csv_dir, "*.csv")))
        n0 = len(ticks)
        unreal.SystemLibrary.execute_console_command(world, "csvprofile start")
        t0 = time.perf_counter()
        await asyncio.sleep(seconds / 2)
        p = await asyncio.create_subprocess_exec("nvidia-smi", "--query-gpu=memory.used",
                                                 "--format=csv,noheader,nounits",
                                                 stdout=asyncio.subprocess.PIPE)
        vram = int((await p.communicate())[0].decode().strip().splitlines()[0])
        await asyncio.sleep(seconds / 2)
        unreal.SystemLibrary.execute_console_command(world, "csvprofile stop")
        wall = time.perf_counter() - t0
        n1 = len(ticks)
        new = []
        for _ in range(40):  # the profiler writes its file a few frames after stop
            await asyncio.sleep(0.25)
            new = sorted(set(glob.glob(os.path.join(csv_dir, "*.csv"))) - before, key=os.path.getmtime)
            if new:
                await asyncio.sleep(1.0)
                break
        lines = open(new[-1], encoding="utf-8", errors="replace").read().splitlines() if new else []
        caps = []
        for _ in range(profiles):
            try:
                caps.append(await execute_tool(GPU_TOOLSET, "TriggerGPUProfile", {"MinInclusiveMs": 0.1}))
            except Exception as ex:  # noqa: BLE001 - the probe records what the engine said
                caps.append({"error": f"{type(ex).__name__}: {ex}"[:300]})
    finally:
        unreal.unregister_slate_post_tick_callback(handle)
    return {"csv": os.path.basename(new[-1]) if new else None, "csv_lines": lines, "vram_used_mb": vram,
            "ticks_in_window": n1 - n0, "wall_sec": round(wall, 2), "viewport": viewport_size(),
            "invalidate": bool(invalidate), "profiles": caps}


def cvar_int(name):
    return unreal.SystemLibrary.get_console_variable_int_value(name)


def place(mesh, x, y):
    """a plain static mesh actor on the ground, to tell a fault of the mesh from one of the grass system."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, 0.0), unreal.Rotator(0, 0, 0))
    a.static_mesh_component.set_static_mesh(EAL.load_asset(mesh))
    st.setdefault("placed", []).append(a.get_path_name())
    return {"actor": a.get_path_name(), "mesh": str(a.static_mesh_component.static_mesh.get_path_name())}


def unplace():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_path_name() in st.get("placed", []):
            a.destroy_actor()
    st["placed"] = []
    return "placed actors gone"
