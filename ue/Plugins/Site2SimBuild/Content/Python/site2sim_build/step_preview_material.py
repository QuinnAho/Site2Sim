"""step: a plain preview material that shows each paint layer in its build.json colour, for frames only.

one landscape layer blend node, one weight-blended flat colour per layer, into base colour. not a
ground material: no textures, no normals.
"""

import unreal

from site2sim_build import tuning as T

NAME = "step_preview_material"
# the material is made fresh each run, so its folder goes on a clear
CLEAR_FOLDER = True


def linear(hex_colour):
    """an srgb #rrggbb as the linear rgb a material constant wants."""
    def ch(i):
        c = int(hex_colour[1 + 2 * i:3 + 2 * i], 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.Vector(ch(0), ch(1), ch(2))


def run(ctx):
    layers = ctx.build.get("paint_layers", [])
    if not layers or any("colour" not in p for p in layers):
        ctx.out["preview_material"] = "skipped: build.json gives no colour per paint layer"
        return
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    found = les.get_landscapes()
    if not found:
        raise RuntimeError("no landscape in the level, run step_terrain first")
    mel = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = ctx.timed("create_material", tools.create_asset, T.PREVIEW_MATERIAL_NAME, ctx.folder(NAME),
                    unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("could not create the preview material")
    blend = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeLayerBlend, -400, 0)
    inputs = []
    for p in layers:
        li = unreal.LayerBlendInput()
        li.set_editor_property("layer_name", p["name"])
        li.set_editor_property("blend_type", unreal.LandscapeLayerBlendType.LB_WEIGHT_BLEND)
        li.set_editor_property("const_layer_input", linear(p["colour"]))
        inputs.append(li)
    blend.set_editor_property("layers", inputs)
    if not mel.connect_material_property(blend, "", unreal.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError("could not connect the layer blend to base colour")
    errors = ctx.timed("recompile_material", mel.recompile_material, mat)
    ctx.out["material_errors"] = [str(e) for e in errors]
    if errors:
        raise RuntimeError(f"the preview material does not compile: {ctx.out['material_errors'][:3]}")
    ctx.out["save_material"] = unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    for ls in found:
        ctx.timed("set_landscape_material", ls.set_editor_property, "landscape_material", mat)
    ctx.out["preview_material"] = mat.get_path_name()
    ctx.out["preview_layers"] = [str(i.get_editor_property("layer_name")) for i in blend.get_editor_property("layers")]
