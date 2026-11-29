"""the light fixture, run in the kit's editor through execute_python: a floor, a white wall, a red wall
facing it and a sun, nothing else. no sky light, so the white wall's face towards the red wall is reached
by bounce light only. sets the global _out for execute_python to return.

layout in cm, X east, Z up. the sun travels +X and down at 40 degrees. the white wall stands at x 0 and
its +X face is in its own shadow. the red wall stands at x 600, its -X face in full sun (the white wall's
shadow ends at x 477). saved as an ignored level under /Game/Sites so nothing is left dirty.
"""
import unreal

LEVEL = "/Game/Sites/fixture_light/fixture_light"
FOLDER = "/Game/Sites/fixture_light"
CUBE = "/Engine/BasicShapes/Cube.Cube"  # 100 cm, centred on its origin
SUN_LUX = 100_000.0
SUN_ROTATION = unreal.Rotator(roll=0.0, pitch=-40.0, yaw=0.0)
# linear base colours
COLOURS = {"grey": (0.5, 0.5, 0.5), "white": (0.8, 0.8, 0.8), "red": (0.8, 0.05, 0.05)}
# name, colour, centre cm, scale
BOXES = [("floor", "grey", (300, 0, -5), (20, 20, 0.1)),
         ("white_wall", "white", (0, 0, 200), (0.2, 10, 4)),
         ("red_wall", "red", (600, 0, 200), (0.2, 10, 4))]


def material(name, rgb):
    path = f"{FOLDER}/M_fixture_{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(f"M_fixture_{name}", FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(*rgb, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200)
    r.set_editor_property("r", 0.9)  # rough, so the walls bounce light diffusely
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    return mat


def build():
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        if not lvl.load_level(LEVEL):
            return "load_level failed"
        return "loaded"
    if not lvl.new_level(LEVEL, False):
        return "new_level failed"
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cube = unreal.load_asset(CUBE)
    mats = {k: material(k, v) for k, v in COLOURS.items()}
    for name, colour, at, scale in BOXES:
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*at))
        a.set_actor_label(name)
        a.set_actor_scale3d(unreal.Vector(*scale))
        comp = a.static_mesh_component
        comp.set_static_mesh(cube)
        comp.set_material(0, mats[colour])
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500), SUN_ROTATION)
    sun.set_actor_label("sun")
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_editor_property("intensity", SUN_LUX)
    lvl.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return "built"


_out = {"fixture": build(),
        "world": unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name(),
        "dirty_maps": [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]}
