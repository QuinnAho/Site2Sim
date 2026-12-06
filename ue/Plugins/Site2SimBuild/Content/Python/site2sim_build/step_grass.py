"""step: grass through the engine's landscape grass types, behind tuning.SCATTER_GRASS (off by default).

reads only build.json's ground_cover block. one grass type per grass_type group holds a variety per mesh of
each enabled static class. the ground material gets one grass output whose pin per group reads that group's
cover map channel alone: the map already holds the paint bound (D-022), so no layer weight multiplies it.
the map is read through LandscapeCoords at the vertex count and a pan of half a texel, so texel i sits on
vertex i (proven on the fixture, tools/site2sim-ue/probes/cover_fixture_probe.py). the engine draws the
grass near a camera, so nothing is stored in the level.
"""

import unreal

from site2sim_build import cover_maps
from site2sim_build import cover_rules as C
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T

NAME = "step_grass"
# the grass types and the cover textures are made fresh each run, so their folder goes on a clear
CLEAR_FOLDER = True
# every node this step adds to the ground material says so, so a rerun of the step alone finds them
DESC = "s2s grass"


def ground_material(ctx):
    path = f"{ctx.folder('step_ground_material')}/{T.GROUND_MATERIAL_NAME}"
    mat = unreal.EditorAssetLibrary.load_asset(path)
    if mat is None:
        raise RuntimeError(f"no ground material at {path}, run step_ground_material first")
    return mat


def numbers():
    return {"wpo_disable_cm": T.GRASS_WPO_DISABLE_CM, "dynamic_shadow": T.GRASS_DYNAMIC_SHADOW}


def grass_type(ctx, group, classes, assets):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    gt = tools.create_asset(f"LGT_s2s_{group}", ctx.folder(NAME), unreal.LandscapeGrassType,
                            unreal.LandscapeGrassTypeFactory())
    if gt is None:
        raise RuntimeError(f"could not create the grass type for {group}")
    params = ctx.build["scatter"]["parameters"] if ctx.build.get("scatter") else {}
    varieties, made, missing = [], [], []
    for c in classes:
        paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
        if not paths:
            missing.append(R.missing_message(c))
            continue
        plan = C.variety(c, len(paths), params, numbers())
        sizes = []
        for p in paths:
            mesh = unreal.EditorAssetLibrary.load_asset(p)
            # the scan's real size, so its density can be held to its footprint (the owner's steer)
            b = mesh.get_bounding_box()
            sizes.append([round((b.max.x - b.min.x) / 100, 2), round((b.max.y - b.min.y) / 100, 2),
                          round((b.max.z - b.min.z) / 100, 2)])
            v = unreal.GrassVariety()
            v.set_editor_property("grass_mesh", mesh)
            v.set_editor_property("grass_density", unreal.PerPlatformFloat(plan["density_per_100m2"]))
            v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(plan["cull_cm"][0]))
            v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(plan["cull_cm"][1]))
            v.set_editor_property("scale_x", unreal.FloatInterval(*plan["scale"]))
            v.set_editor_property("instance_world_position_offset_disable_distance", plan["wpo_disable_cm"])
            v.set_editor_property("cast_dynamic_shadow", plan["dynamic_shadow"])
            # the wind moves the leaves, not the shadow: a still shadow is cached once
            v.set_editor_property("shadow_cache_invalidation_behavior",
                                  unreal.ShadowCacheInvalidationBehavior.RIGID)
            varieties.append(v)
        made.append({**plan, "meshes": len(paths), "size_m_xyz": sizes})
    if missing:
        raise RuntimeError("; ".join(missing))
    gt.set_editor_property("grass_varieties", varieties)
    unreal.EditorAssetLibrary.save_loaded_asset(gt, False)
    return gt, made


def node(mel, mat, cls, x, y, **props):
    e = mel.create_material_expression(mat, cls, x, y)
    e.set_editor_property("desc", DESC)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def run(ctx):
    gc = ctx.build.get("ground_cover")
    if not T.SCATTER_GRASS or not gc:
        ctx.out["grass"] = "off" if not T.SCATTER_GRASS else "skipped: build.json has no ground_cover block"
        return
    wanted = C.grass_groups_wanted(T.GRASS_GROUPS, T.GRASS_LEAF_LITTER, T.GRASS_LEAF_LITTER_GROUP)
    plan = [(g, rows) for g, rows in C.groups(gc, C.GRASS_ROUTE) if g["group"] in wanted]
    ctx.out["grass_groups"] = [g["group"] for g, _ in plan]
    if not plan:
        ctx.out["grass"] = "skipped: no grass_type group has an enabled static class"
        return
    assets = [str(a) for root in T.FAB_MESH_ROOTS for a in unreal.EditorAssetLibrary.list_assets(root, True, False)]
    mat = ground_material(ctx)
    mel = unreal.MaterialEditingLibrary
    # a rerun of this step alone finds what an earlier run added
    for e in mel.get_material_expressions(mat):
        if isinstance(e, unreal.MaterialExpressionLandscapeGrassOutput) or str(e.get_editor_property("desc")) == DESC:
            mel.delete_material_expression(mat, e)
    scale, pan = C.layer_coords(ctx.build["landscape"]["vertices"])
    coords = node(mel, mat, unreal.MaterialExpressionLandscapeLayerCoords, -1400, -400,
                  mapping_type=unreal.TerrainCoordMappingType.TCMT_XY, mapping_scale=scale,
                  mapping_pan_u=pan, mapping_pan_v=pan)
    samples, textures = {}, {}
    for i, f in enumerate(C.files_used(plan)):
        tex = ctx.timed(f"import_{C.texture_name(f)}", cover_maps.import_cover, ctx, f, ctx.folder(NAME))
        textures[f] = tex.get_path_name()
        s = node(mel, mat, unreal.MaterialExpressionTextureSample, -1100, -400 + 200 * i, texture=tex,
                 sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
                 sampler_source=unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS,
                 mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=0)
        if not mel.connect_material_expressions(coords, "", s, "UVs"):
            raise RuntimeError("could not feed the cover map's uvs")
        samples[f] = s
    out = node(mel, mat, unreal.MaterialExpressionLandscapeGrassOutput, -800, -400)
    inputs, made = [], {}
    for g, rows in plan:
        gt, made[g["group"]] = grass_type(ctx, g["group"], rows, assets)
        gi = unreal.GrassInput()
        gi.set_editor_property("name", g["group"])
        gi.set_editor_property("grass_type", gt)
        inputs.append(gi)
    out.set_editor_property("grass_types", inputs)
    for g, _ in plan:
        if not mel.connect_material_expressions(samples[g["file"]], C.CHANNELS[g["channel"]], out, g["group"]):
            raise RuntimeError(f"could not feed the grass output's {g['group']} pin, it has "
                               f"{list(mel.get_material_expression_input_names(out))}")
    errors = mel.recompile_material(mat)
    if errors:
        raise RuntimeError(f"the ground material does not compile with grass: {[str(e) for e in errors][:3]}")
    ctx.out["save_material"] = unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    ctx.out["grass"] = made
    ctx.out["grass_maps"] = textures
