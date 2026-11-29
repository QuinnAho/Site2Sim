"""step: grass through the engine's landscape grass types, behind tuning.SCATTER_GRASS (off by default).

reads only build.json: the scatter classes on the grass branch name their layer, meshes, density, scale and
cull distance. one grass type per paint layer holds a variety per mesh, and the ground material gets a
grass output fed by that layer's weight. the engine draws the grass near the camera, so nothing is stored
in the level. a later PCG grass is its own step file and takes this one's place.
"""

import unreal

from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T

NAME = "step_grass"
# the grass types are made fresh each run, so their folder goes on a clear
CLEAR_FOLDER = True


def ground_material(ctx):
    path = f"{ctx.folder('step_ground_material')}/{T.GROUND_MATERIAL_NAME}"
    mat = unreal.EditorAssetLibrary.load_asset(path)
    if mat is None:
        raise RuntimeError(f"no ground material at {path}, run step_ground_material first")
    return mat


def grass_type(ctx, layer, classes, assets):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    gt = tools.create_asset(f"LGT_s2s_{layer}", ctx.folder(NAME), unreal.LandscapeGrassType,
                            unreal.LandscapeGrassTypeFactory())
    if gt is None:
        raise RuntimeError(f"could not create the grass type for {layer}")
    varieties, made, missing = [], [], []
    for c in classes:
        paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
        if not paths:
            missing.append(R.missing_message(c))
            continue
        plan = R.grass_varieties(c, len(paths), ctx.build["scatter"]["parameters"])
        for p in paths:
            v = unreal.GrassVariety()
            v.set_editor_property("grass_mesh", unreal.EditorAssetLibrary.load_asset(p))
            v.set_editor_property("grass_density", unreal.PerPlatformFloat(plan["density_per_100m2"]))
            v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(plan["cull_cm"][0]))
            v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(plan["cull_cm"][1]))
            v.set_editor_property("scale_x", unreal.FloatInterval(*plan["scale"]))
            varieties.append(v)
        made.append({"class": c["class"], "meshes": len(paths), **plan})
    if missing:
        raise RuntimeError("; ".join(missing))
    gt.set_editor_property("grass_varieties", varieties)
    unreal.EditorAssetLibrary.save_loaded_asset(gt, False)
    return gt, made


def run(ctx):
    scatter = ctx.build.get("scatter")
    if not T.SCATTER_GRASS or not scatter:
        ctx.out["grass"] = "off" if not T.SCATTER_GRASS else "skipped: build.json has no scatter block"
        return
    assets = [str(a) for root in T.FAB_MESH_ROOTS for a in unreal.EditorAssetLibrary.list_assets(root, True, False)]
    mat = ground_material(ctx)
    mel = unreal.MaterialEditingLibrary
    # a rerun of this step alone finds the grass output an earlier run added
    for e in mel.get_material_expressions(mat):
        if isinstance(e, unreal.MaterialExpressionLandscapeGrassOutput):
            mel.delete_material_expression(mat, e)
    out = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeGrassOutput, -400, -400)
    inputs, made = [], {}
    for layer, classes in R.grass_classes(scatter).items():
        gt, made[layer] = grass_type(ctx, layer, classes, assets)
        gi = unreal.GrassInput()
        gi.set_editor_property("name", layer)
        gi.set_editor_property("grass_type", gt)
        inputs.append(gi)
    out.set_editor_property("grass_types", inputs)
    for layer in made:
        s = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeLayerSample, -800, -400)
        s.set_editor_property("parameter_name", layer)
        if not mel.connect_material_expressions(s, "", out, layer):
            raise RuntimeError(f"could not feed the grass output's {layer} pin, it has "
                               f"{list(mel.get_material_expression_input_names(out))}")
    errors = mel.recompile_material(mat)
    if errors:
        raise RuntimeError(f"the ground material does not compile with grass: {[str(e) for e in errors][:3]}")
    ctx.out["save_material"] = unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    ctx.out["grass"] = made
