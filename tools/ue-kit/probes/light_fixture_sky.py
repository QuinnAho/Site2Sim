"""the sky fixture, run in the kit's editor through execute_python: a grey floor, a sun, a sky atmosphere,
a real-time sky light and one raised panel whose shadow on the floor is open shade, lit by the sky. sets
the global _out for execute_python to return.

layout in cm, X east, Z up. the sun travels +X and down at 35 degrees, as the light preset's does. the
panel is 3 m square, 6 m up at x -300, so its shadow falls on the floor around x 557, 3 m square, and
most of the sky is still seen from there. an unbound volume turns the tone curve off, so the frame's
codes stay linear in the scene's light and a shade over sun ratio can be read off them. saved as an
ignored level under /Game/Sites so nothing is left dirty.
"""
import unreal

LEVEL = "/Game/Sites/fixture_sky/fixture_sky"
FOLDER = "/Game/Sites/fixture_sky"
CUBE = "/Engine/BasicShapes/Cube.Cube"  # 100 cm, centred on its origin
SUN_LUX = 110_000.0  # the clear_day preset's sun
SUN_DISC_DEG = 0.53
SUN_ROTATION = unreal.Rotator(roll=0.0, pitch=-35.0, yaw=0.0)
SKY_INTENSITY = 1.0
GREY = (0.5, 0.5, 0.5)  # linear base colour
# name, centre cm, scale
BOXES = [("floor", (557, 0, -5), (30, 30, 0.1)),
         ("panel", (-300, 0, 600), (3, 3, 0.1))]


def material():
    path = f"{FOLDER}/M_fixture_sky_grey"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset("M_fixture_sky_grey", FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(*GREY, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200)
    r.set_editor_property("r", 0.9)  # rough, so the floor is close to a diffuse reflector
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
    cube, mat = unreal.load_asset(CUBE), material()
    for name, at, scale in BOXES:
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*at))
        a.set_actor_label(name)
        a.set_actor_scale3d(unreal.Vector(*scale))
        a.static_mesh_component.set_static_mesh(cube)
        a.static_mesh_component.set_material(0, mat)
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), SUN_ROTATION)
    sun.set_actor_label("sun")
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc = sun.light_component
    sc.set_editor_property("intensity", SUN_LUX)
    sc.set_editor_property("light_source_angle", SUN_DISC_DEG)
    sc.set_editor_property("atmosphere_sun_light", True)
    sc.set_editor_property("atmosphere_sun_light_index", 0)
    atmosphere = actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    atmosphere.set_actor_label("sky atmosphere")
    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1000))
    sky.set_actor_label("sky light")
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc = sky.get_editor_property("light_component")
    lc.set_editor_property("intensity", SKY_INTENSITY)
    lc.set_editor_property("real_time_capture", True)
    vol = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    vol.set_actor_label("linear tone")
    vol.set_editor_property("unbound", True)
    s = vol.get_editor_property("settings")
    for k, v in {"tone_curve_amount": 0.0, "bloom_intensity": 0.0, "vignette_intensity": 0.0,
                 "local_exposure_highlight_contrast_scale": 1.0,
                 "local_exposure_shadow_contrast_scale": 1.0}.items():
        s.set_editor_property(f"override_{k}", True)
        s.set_editor_property(k, v)
    vol.set_editor_property("settings", s)
    lvl.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return "built"


_out = {"fixture": build(),
        "world": unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name(),
        "dirty_maps": [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]}
