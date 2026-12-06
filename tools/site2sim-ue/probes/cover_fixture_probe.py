"""lane gp step 3 part 2, the fixture proof: does a cover map drive a grass pin and a PCG branch? runs inside
unreal as `uekit.py run --form editor` (grass and PCG need a ticking editor, not the commandlet).

env: S2S_FIXTURE (the folder cover_fixture_make.py wrote), S2S_LEVEL (a level under /Game/Sites/_probe/),
S2S_DUMP (the json file the instance places go to), S2S_STAY (set when run inside the kit's MCP editor, which
then stays open). the judge is cover_judge.py, outside the engine.
grass needs a camera, and the engine takes it from an editor viewport that draws (EditorEngine.cpp,
UpdateSingleViewportClient). `uekit.py run` starts the editor in agent mode, which renders off screen, so no
viewport ever reports a view and no grass grows there (the first run: 0 components in 240 s). run this
inside the kit's MCP editor instead, which has a window: cover_fixture_mcp.py.
one process, in order:
  1. a flat 64 x 64 vertex landscape, 1 m a quad, the map imported as a texture (no srgb, no mips, nearest,
     clamp), a landscape material whose grass output pin reads the map's red through LayerCoords at scale
     64 and a pan of 0.5/64, one grass type of 10 cm cubes at 400 per 100 m2
  2. the view over the fixture, wait for the grass to stop changing, dump it (grass_a)
  3. map_b reimported over the same texture, wait, dump (grass_a_stale), then grass.FlushCache, wait, dump
     (grass_b)
  4. a PCG graph: Get Texture Data on the green channel as the surface sampler's bounding shape, attribute
     noise adding -1 to 0 to the density, a density filter from 0.001, a spawner. run twice (pcg, pcg_again)
every python name tried is recorded in the sentinel, so a name that differs from the research note shows.
"""

import json
import os
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from site2sim_build import scatter_graph as G  # noqa: E402

MESH = "/Engine/BasicShapes/Cube.Cube"
# 15 cm cubes, a blob of about 5 pixels in a 2048 pixel straight-down frame of the 64 m fixture
CUBE_SCALE = 0.15
TAG = "s2s.scatter.probe_pcg"
# the sampler's points are this big (half size, cm). the default 50 cm makes its cells at least 1 m, which
# caps a sampler at 1 point per m2 (PCGSurfaceSampler.cpp, the cell size is at least twice the extents)
EXTENT_CM = 5.0
# a phase is done when the instance count has not changed for this many ticks and this many seconds
STABLE_TICKS, STABLE_SEC = 90, 6.0
# the first grass waits on the new material's shaders, minutes on a cold start
PHASE_TIMEOUT_SEC = 600.0
STALE_WAIT_SEC = 15.0
CVARS = ("grass.GrassMap.MaxComponentsRendering 16", "grass.MaxCreatePerFrame 64", "grass.Enable 1")
GROUND_GREY = 0.2

st = {"out": {"names": {}}, "dump": {}, "t0": time.perf_counter(), "done": False, "handle": None}


def note_name(name, ok, said=""):
    st["out"]["names"][name] = "ok" if ok else f"FAILED {said}"[:300]


def try_set(obj, prop, value):
    try:
        obj.set_editor_property(prop, value)
        note_name(f"{type(obj).__name__}.{prop}", True)
        return True
    except Exception as ex:  # noqa: BLE001 - the probe records what the engine said
        note_name(f"{type(obj).__name__}.{prop}", False, f"{type(ex).__name__}: {ex}")
        return False


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def console(cmd):
    unreal.SystemLibrary.execute_console_command(world(), cmd)


def import_map(fx, name, folder):
    task = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(fx["dir"], fx[name])), ("destination_path", folder),
                 ("destination_name", "T_cover"), ("automated", True), ("replace_existing", True),
                 ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    done = list(task.get_editor_property("imported_object_paths") or [])
    tex = unreal.EditorAssetLibrary.load_asset(done[0]) if done else None
    if tex is None:
        raise RuntimeError(f"could not import {fx[name]}")
    try_set(tex, "srgb", False)
    try_set(tex, "compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
    try_set(tex, "mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    try_set(tex, "filter", unreal.TextureFilter.TF_NEAREST)
    try_set(tex, "address_x", unreal.TextureAddress.TA_CLAMP)
    try_set(tex, "address_y", unreal.TextureAddress.TA_CLAMP)
    try_set(tex, "never_stream", True)
    try_set(tex, "virtual_texture_streaming", False)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    st["out"][f"texture_{name}"] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    return tex


def material(fx, folder, tex, gt):
    mel = unreal.MaterialEditingLibrary
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_cover", folder, unreal.Material,
                                                                  unreal.MaterialFactoryNew())
    n = fx["vertices"]
    coords = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeLayerCoords, -900, 0)
    try_set(coords, "mapping_type", unreal.TerrainCoordMappingType.TCMT_XY)
    try_set(coords, "custom_uv_type", unreal.LandscapeCustomizedCoordType.LCCT_NONE)
    try_set(coords, "mapping_scale", float(n))
    try_set(coords, "mapping_pan_u", 0.5 / n)
    try_set(coords, "mapping_pan_v", 0.5 / n)
    # the same read step_grass makes: a plain sample on the shared clamp sampler, so the ground material's
    # own sampler count does not grow, mip 0 so a texel stays a texel
    s = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 0)
    try_set(s, "texture", tex)
    try_set(s, "sampler_source", unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
    try_set(s, "sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    try_set(s, "mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL)
    try_set(s, "const_mip_value", 0)
    ok = mel.connect_material_expressions(coords, "", s, "UVs")
    note_name("connect coords -> UVs", ok, "connect returned false")
    out = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeGrassOutput, -300, 0)
    gi = unreal.GrassInput()
    gi.set_editor_property("name", "probe")
    gi.set_editor_property("grass_type", gt)
    out.set_editor_property("grass_types", [gi])
    ok = mel.connect_material_expressions(s, fx["grass_channel"].upper(), out, "probe")
    note_name("connect tex.R -> grass output probe", ok,
              f"pins {list(mel.get_material_expression_input_names(out))}")
    # unlit, so the main view (lit, the route the grass grows for) shows the same grey with no light placed
    try_set(mat, "shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    grey = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 200)
    grey.set_editor_property("constant", unreal.LinearColor(GROUND_GREY, GROUND_GREY, GROUND_GREY, 1.0))
    mel.connect_material_property(grey, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    errors = mel.recompile_material(mat)
    st["out"]["material_errors"] = [str(e) for e in errors]
    if errors:
        raise RuntimeError(f"the probe material does not compile: {st['out']['material_errors'][:3]}")
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    return mat


def white(folder):
    """an unlit white for the cubes, so they read as blobs on the grey in any view."""
    mel = unreal.MaterialEditingLibrary
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_white", folder, unreal.Material,
                                                                  unreal.MaterialFactoryNew())
    try_set(mat, "shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    return mat


def grass_type(fx, folder):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    gt = tools.create_asset("LGT_probe", folder, unreal.LandscapeGrassType,
                            unreal.LandscapeGrassTypeFactory())
    v = unreal.GrassVariety()
    v.set_editor_property("grass_mesh", unreal.EditorAssetLibrary.load_asset(MESH))
    v.set_editor_property("grass_density", unreal.PerPlatformFloat(fx["grass_density_per_100m2"]))
    v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(6000))
    try_set(v, "scale_x", unreal.FloatInterval(CUBE_SCALE, CUBE_SCALE))
    try_set(v, "use_grid", True)
    try_set(v, "random_rotation", False)
    try_set(v, "align_to_surface", False)
    try_set(v, "override_materials", [white(folder)])
    gt.set_editor_property("grass_varieties", [v])
    unreal.EditorAssetLibrary.save_loaded_asset(gt, False)
    return gt


def build(fx, level):
    folder = level.rsplit("/", 1)[0]
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        unreal.EditorAssetLibrary.delete_directory(folder)
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not lvl.new_level(level, True):
        raise RuntimeError(f"new_level failed for {level}")
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    ox, oy, oz = fx["origin_cm"]
    q = fx["quad_cm"]
    # create_landscape puts the landscape's middle on the location, not its first vertex (the fourth run's
    # frame showed the landscape a half landscape off), so the first vertex lands on the fixture's origin here
    half = (fx["vertices"] - 1) * q / 2
    ls = les.create_landscape(unreal.Vector(ox + half, oy + half, oz), unreal.Rotator(0, 0, 0),
                              unreal.Vector(q, q, 100), unreal.IntPoint(1, 1), 1, fx["vertices"] - 1, None, 2)
    st["landscape"] = ls
    lo, ext = ls.get_actor_bounds(False)
    st["out"]["landscape_bounds"] = [[round(lo.x - ext.x), round(lo.y - ext.y)], [round(lo.x + ext.x),
                                                                                    round(lo.y + ext.y)]]
    tex = import_map(fx, "map_a", folder)
    gt = grass_type(fx, folder)
    mat = material(fx, folder, tex, gt)
    ls.set_editor_property("landscape_material", mat)
    st["mat"] = mat
    st["tex_folder"] = folder
    st["out"]["save_current_level"] = lvl.save_current_level()
    return tex


def view(fx):
    n, q = fx["vertices"], fx["quad_cm"]
    mid = fx["origin_cm"][0] + (n - 1) * q / 2
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(mid, fx["origin_cm"][1] + (n - 1) * q / 2, fx["origin_cm"][2] + 3000),
        unreal.Rotator(roll=0, pitch=-89, yaw=0))


def grass_places():
    pts, comps = [], 0
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if not isinstance(a, unreal.LandscapeProxy):
            continue
        for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent):
            comps += 1
            for i in range(c.get_instance_count()):
                r = c.get_instance_transform(i, True)
                if isinstance(r, tuple):
                    r = next(x for x in r if isinstance(x, unreal.Transform))
                t = r.translation
                pts.append([round(t.x, 2), round(t.y, 2), round(t.z, 2)])
    return pts, comps


def readback(node, names):
    out = {}
    for n in names:
        try:
            out[n] = str(node.get_settings().get_editor_property(n))[:80]
        except Exception as ex:  # noqa: BLE001 - the probe records what the engine said
            out[n] = f"FAILED {type(ex).__name__}"
    return out


def pcg_graph(fx, tex):
    """two chains on one graph, each with a raw spawn of its sampler's points beside it:
    a  the texture data as the surface sampler's bounding shape (the research's chain)
    b  plain sampler points, then Sample Texture sets their density from the texture data
    both then add -1 to 0 of noise to the density and keep it from 0.001, so the kept share is the cover."""
    folder = st["tex_folder"] + "/pcg"
    pcg = G.tool("CreateGraph", "PCG_cover_probe", folder)
    if pcg is None:
        raise RuntimeError("could not create the probe graph")
    g = G.Graph(pcg)
    land = G.landscape(g)
    n, q = fx["vertices"], fx["quad_cm"]
    ox, oy, oz = fx["origin_cm"]
    # texture data spans -1 to 1, so the texel centres land on the vertices when it covers n quads centred on
    # the grid's middle
    xf = unreal.Transform(location=unreal.Vector(ox + (n - 1) * q / 2, oy + (n - 1) * q / 2, oz),
                          rotation=unreal.Rotator(0, 0, 0), scale=unreal.Vector(n * q / 2, n * q / 2, 1))
    channel = {"r": "RED", "g": "GREEN", "b": "BLUE", "a": "ALPHA"}[fx["pcg_channel"]]
    texnode = g.node(unreal.PCGTextureSamplerSettings)
    ts = texnode.get_settings()
    try_set(ts, "texture", tex)
    try_set(ts, "use_absolute_transform", True)
    try_set(ts, "transform", xf)
    try_set(ts, "color_channel", getattr(unreal.PCGTextureColorChannel, channel))
    try_set(ts, "filter", unreal.PCGTextureFilter.BILINEAR)
    tex_out = G.pin_labels(texnode.output_pins)[0]
    st["out"]["texture_node_pins"] = G.pin_labels(texnode.output_pins)
    mesh = [unreal.EditorAssetLibrary.load_asset(MESH)]
    ext = unreal.Vector(EXTENT_CM, EXTENT_CM, EXTENT_CM)

    def sampler(seed):
        rate = fx["pcg_rate_per_m2"]
        s = g.node(unreal.PCGSurfaceSamplerSettings, points_per_squared_meter=rate, seed=seed)
        try_set(s.get_settings(), "point_extents", ext)
        st["out"].setdefault("sampler_readback", []).append(readback(s, (
            "point_extents", "points_per_squared_meter", "looseness", "use_legacy_grid_creation_method",
            "apply_density_to_points")))
        g.wire(land, s, b_pin="Surface")
        return s

    def keep_by_density(pts, tag):
        noise = g.node(unreal.PCGAttributeNoiseSettings, noise_min=-1.0, noise_max=0.0,
                       input_source=G.selector(unreal.PCGAttributePropertyInputSelector, "$Density"),
                       output_target=G.selector(unreal.PCGAttributePropertyOutputSelector, "$Density"))
        try_set(noise.get_settings(), "mode", unreal.PCGAttributeNoiseMode.ADD)
        st["out"]["noise_readback"] = readback(noise, ("mode", "noise_min", "noise_max", "clamp_result"))
        g.wire(pts, noise)
        f = g.node(unreal.PCGDensityFilterSettings, lower_bound=0.001, upper_bound=1.0)
        g.wire(noise, f)
        G.spawn(g, f, mesh, (0, 0), False, tag)

    a = sampler(7)
    g.wire(texnode, a, a_pin=tex_out, b_pin="Bounding Shape")
    G.spawn(g, a, mesh, (0, 0), False, TAG + "_raw")
    keep_by_density(a, TAG)
    b = sampler(8)
    G.spawn(g, b, mesh, (0, 0), False, TAG + "_b_raw")
    st_node = g.node(unreal.PCGSampleTextureSettings)
    ins = G.pin_labels(st_node.input_pins)
    st["out"]["sample_texture_pins"] = {"in": ins, "out": G.pin_labels(st_node.output_pins)}
    try_set(st_node.get_settings(), "density_merge_function", unreal.PCGDensityMergeOperation.SET)
    g.wire(b, st_node, b_pin=ins[0])
    g.wire(texnode, st_node, a_pin=tex_out, b_pin=ins[1])
    keep_by_density(st_node, TAG + "_b")
    # which density the sample texture node gives the block's points: 0.502 if the map is read as stored,
    # 0.216 if something decodes it as srgb
    for lo, hi, tag in ((0.4, 1.0, "_b_hi"), (0.1, 0.35, "_b_lo")):
        f = g.node(unreal.PCGDensityFilterSettings, lower_bound=lo, upper_bound=hi)
        g.wire(st_node, f)
        G.spawn(g, f, mesh, (0, 0), False, TAG + tag)
    unreal.EditorAssetLibrary.save_loaded_asset(pcg, False)
    vol = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        unreal.PCGVolume, unreal.Vector(ox + (n - 1) * q / 2, oy + (n - 1) * q / 2, oz))
    vol.set_actor_scale3d(unreal.Vector((n - 1) * q / 200, (n - 1) * q / 200, 50))
    comp = vol.get_component_by_class(unreal.PCGComponent)
    comp.set_editor_property("generation_trigger", unreal.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
    comp.set_editor_property("is_component_partitioned", False)
    comp.set_graph(pcg)
    st["volume"] = vol
    return comp


def pcg_places():
    """{dump key: places} by the spawner's tag: s2s.scatter.probe_pcg_b_raw is pcg_b_raw."""
    out = {}
    for c in st["volume"].get_components_by_class(unreal.InstancedStaticMeshComponent):
        tags = [str(t) for t in c.get_editor_property("component_tags")]
        key = next((t.split("probe_", 1)[1] for t in tags if t.startswith(TAG)), "untagged")
        pts = out.setdefault(key, [])
        for i in range(c.get_instance_count()):
            r = c.get_instance_transform(i, True)
            if isinstance(r, tuple):
                r = next(x for x in r if isinstance(x, unreal.Transform))
            t = r.translation
            pts.append([round(t.x, 2), round(t.y, 2), round(t.z, 2)])
    return out


def finish(error):
    if st["done"]:
        return
    st["done"] = True
    if st["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
    out = st["out"]
    out["error"], out["total_sec"] = error, round(time.perf_counter() - st["t0"], 1)
    out["counts"] = {k: len(v) for k, v in st["dump"].items()}
    with open(os.environ["S2S_DUMP"], "w", encoding="utf-8") as f:
        json.dump(st["dump"], f)
    note = f"cover probe failed: {error}" if error else f"cover probe ran: {out['counts']}"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": out}, f, indent=2)
    if error:
        unreal.log_error(note)
    if os.environ.get("S2S_STAY"):
        # run inside an editor the kit opened over MCP: leave it open, the kit stops it
        return
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def settle(key, now):
    """True once the grass count has held still. records the count's path for the sentinel."""
    pts, comps = grass_places()
    ph = st["phase_state"]
    if len(pts) != ph.get("n"):
        ph.update(n=len(pts), since=now, ticks=0)
        st["out"].setdefault(f"trace_{key}", []).append([round(now - ph["start"], 1), len(pts), comps])
    ph["ticks"] += 1
    if ph["n"] and ph["ticks"] >= STABLE_TICKS and now - ph["since"] >= STABLE_SEC:
        st["dump"][key] = pts
        return True
    if now - ph["start"] > PHASE_TIMEOUT_SEC:
        st["dump"][key] = pts
        st["out"][f"timeout_{key}"] = True
        return True
    return False


def next_phase(name, now):
    st["phase"], st["phase_state"] = name, {"start": now}


def tick(_dt):
    if st["done"]:
        return
    now = time.perf_counter()
    try:
        fx = st["fx"]
        view(fx)
        p = st["phase"]
        if p == "grass_a" and settle("grass_a", now):
            import_map(fx, "map_b", st["tex_folder"])
            next_phase("stale", now)
        elif p == "stale" and now - st["phase_state"]["start"] > STALE_WAIT_SEC:
            st["dump"]["grass_a_stale"] = grass_places()[0]
            console("grass.FlushCache")
            next_phase("grass_b", now)
        elif p == "grass_b" and settle("grass_b", now):
            comp = pcg_graph(fx, st["tex"])
            st["pcg_comp"], st["pcg_runs"] = comp, 0
            st["pcg_result"] = G.tool("ExecuteGraphInstance", comp)
            next_phase("pcg", now)
        elif p == "pcg":
            r = st["pcg_result"]
            if r.get_editor_property("is_complete"):
                err = str(r.get_editor_property("error") or "")
                if err:
                    raise RuntimeError(f"the probe graph failed: {err}")
                places = pcg_places()
                if st["pcg_runs"] == 0:
                    st["dump"].update(places)
                else:
                    st["dump"]["pcg_again"] = places.get("pcg", [])
                st["pcg_runs"] += 1
                if st["pcg_runs"] < 2:
                    st["pcg_result"] = G.tool("ExecuteGraphInstance", st["pcg_comp"])
                else:
                    st["out"]["save_current_level"] = unreal.get_editor_subsystem(
                        unreal.LevelEditorSubsystem).save_current_level()
                    finish(None)
            elif now - st["phase_state"]["start"] > PHASE_TIMEOUT_SEC:
                finish("the probe graph did not finish")
    except Exception as ex:  # report what broke, then fail the run
        st["out"]["traceback"] = traceback.format_exc()[-2000:]
        finish(f"{type(ex).__name__}: {ex}")


def start():
    folder = os.environ["S2S_FIXTURE"]
    with open(os.path.join(folder, "fixture.json"), encoding="utf-8") as f:
        fx = json.load(f)
    fx["dir"] = folder
    st["fx"] = fx
    st["tex"] = build(fx, os.environ["S2S_LEVEL"])
    for c in CVARS:
        console(c)
    view(fx)
    console("grass.FlushCache")
    next_phase("grass_a", time.perf_counter())
    if not os.environ.get("S2S_STAY"):
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    st["handle"] = unreal.register_slate_post_tick_callback(tick)


def frames_setup():
    """frames mode: build the fixture level and start the grass, then return. the driver takes the frames
    and calls swap_map and flush over MCP (python cannot count grass: a grass component never fills its
    per-instance data, InstancedGrass.cpp AcceptPrebuiltTree hands the buffer straight to the renderer)."""
    folder = os.environ["S2S_FIXTURE"]
    with open(os.path.join(folder, "fixture.json"), encoding="utf-8") as f:
        fx = json.load(f)
    fx["dir"] = folder
    st["fx"] = fx
    st["tex"] = build(fx, os.environ["S2S_LEVEL"])
    for c in CVARS:
        console(c)
    view(fx)
    console("grass.FlushCache")
    return st["out"]


def hold_view(x, y, z):
    """the level viewport straight down over (x, y, z) cm, where the frames look from."""
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=-90, yaw=0))
    return "held"


def dump_grass():
    """runs grass.DumpGrassData -full, then returns the log's lines from it on."""
    log = os.path.join(unreal.Paths.project_log_dir(), "Site2Sim.log")
    start = os.path.getsize(log) if os.path.isfile(log) else 0
    console("grass.DumpGrassData -full")
    st["dump_log"], st["dump_from"] = log, start
    return f"dumped, log {log} from byte {start}"


def read_dump():
    with open(st["dump_log"], encoding="utf-8", errors="replace") as f:
        f.seek(st["dump_from"])
        return f.read()[:6000]


def swap_map():
    import_map(st["fx"], "map_b", st["tex_folder"])
    return "map_b in"


def flush():
    console("grass.FlushCache")
    return "flushed"


def recompile():
    """the material compiled again and saved, the next thing to try when a flush does not rebuild."""
    errors = unreal.MaterialEditingLibrary.recompile_material(st["mat"])
    unreal.EditorAssetLibrary.save_loaded_asset(st["mat"], False)
    console("grass.FlushCache")
    return f"recompiled, {len(errors or [])} errors"


def reload():
    """the level saved and loaded again, the last thing to try."""
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    lvl.save_current_level()
    ok = lvl.load_level(os.environ["S2S_LEVEL"])
    for c in CVARS:
        console(c)
    console("grass.FlushCache")
    return f"reloaded {ok}"


if os.environ.get("S2S_MODE") == "frames":
    pass
else:
    try:
        start()
    except Exception as ex:  # report what broke, then fail the run
        st["out"]["traceback"] = traceback.format_exc()[-2000:]
        finish(f"{type(ex).__name__}: {ex}")
