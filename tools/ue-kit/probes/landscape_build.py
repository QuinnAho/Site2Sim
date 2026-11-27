"""x3 build probe, runs inside unreal: new world partition level, landscape from the fixture, save, read back.

env: UEKIT_FIXTURE (folder from make_landscape_fixture.py), UEKIT_LEVEL (e.g. /Game/Sites/_probe/x3_cmd).
the sentinel gets the python names found, the stored-height error under both row orders and seconds per call.
"""

import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landscape_common import (  # noqa: E402
    Timer,
    best_order,
    height_errors_cm,
    load_fixture,
    weight_error,
    write_sentinel,
)

EDIT_LAYER = "Layer"  # the one edit layer CreateLandscape makes


def subsystem_names():
    base = set(dir(unreal.EditorSubsystem))
    return sorted(n for n in dir(unreal.LandscapeEditorSubsystem) if n not in base and not n.startswith("_"))


def add_sun(rot):
    """one movable directional light, so a Lit frame shows the ground without a lighting build."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 0),
                                        unreal.Rotator(roll=rot["roll"], pitch=rot["pitch"], yaw=rot["yaw"]))
    if sun is None:
        raise RuntimeError("could not spawn the sun")
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return sun.get_name()


def build(fx, level, sec, out):
    t = Timer(sec)
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    out["subsystem_found"] = les is not None
    if les is None:
        raise RuntimeError("LandscapeEditorSubsystem has no instance in this process")
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not t("new_level", lvl.new_level, level, True):
        raise RuntimeError(f"new_level failed for {level}")
    pitch_cm = fx["pitch_m"] * 100
    landscape = t("create_landscape", les.create_landscape,
                  unreal.Vector(0, 0, fx["z0_m"] * 100), unreal.Rotator(0, 0, 0),
                  unreal.Vector(pitch_cm, pitch_cm, fx["scale_z"]),
                  unreal.IntPoint(fx["components"], fx["components"]), fx["sections"],
                  fx["quads_per_section"], None, 2)
    if landscape is None:
        raise RuntimeError("create_landscape returned None")
    res = les.get_landscape_resolution(landscape)
    out["resolution"] = [res.x, res.y]
    out["edit_layers"] = [str(x) for x in les.get_edit_layer_names(landscape)]
    folder = level + "_layers"
    infos = {}
    for name in fx["layers"]:
        infos[name] = t(f"create_target_layer_info:{name}", les.create_target_layer_info, name, folder)
        t(f"add_target_layer:{name}", les.add_target_layer, landscape, name, None)
        t(f"set_target_layer_info:{name}", les.set_target_layer_info, landscape, name, infos[name])
    out["target_layers"] = [str(x) for x in les.get_target_layer_names(landscape)]
    t("import_heightmap_from_file", les.import_heightmap_from_file, landscape, EDIT_LAYER,
      os.path.join(fx["dir"], fx["height_png"]), False, False)
    for name, png in fx["layers"].items():
        t(f"import_weightmap_from_file:{name}", les.import_weightmap_from_file, landscape, EDIT_LAYER, name,
          os.path.join(fx["dir"], png), False, False)
    if fx.get("sun"):
        out["sun"] = add_sun(fx["sun"])
    out["save_current_level"] = t("save_current_level", lvl.save_current_level)
    for name, info in infos.items():
        out[f"save_layer_info:{name}"] = t(f"save_layer_info:{name}",
                                           unreal.EditorAssetLibrary.save_loaded_asset, info, False)
    # world partition actors live in their own packages, so sweep anything still dirty
    save_dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages
    out["save_dirty_packages"] = t("save_dirty_packages", save_dirty, True, True)
    heights = t("get_heightmap_data:stored", les.get_heightmap_data, landscape, EDIT_LAYER)
    errs = height_errors_cm(list(heights), fx)
    out["stored_err_cm"] = errs
    out["stored_order"] = best_order(errs, fx)
    for name in fx["layers"]:
        w = t(f"get_weightmap_data:{name}", les.get_weightmap_data, landscape, EDIT_LAYER, name)
        out[f"mask_err:{name}"] = weight_error(list(w), fx, name)


def main():
    fx = load_fixture(os.environ["UEKIT_FIXTURE"])
    level = os.environ["UEKIT_LEVEL"]
    sec, out = {}, {"probe": "landscape_build", "level": level}
    try:
        out["python_names"] = subsystem_names()
        build(fx, level, sec, out)
        note = f"built {level}, stored heights {out['stored_order'] or 'MISMATCH'}"
        error = None
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        note = f"build failed: {error}"
        out["traceback"] = traceback.format_exc()[-1500:]
    out["seconds"] = sec
    out["error"] = error
    write_sentinel({"note": note, "metrics": out})
    if error:
        raise RuntimeError(note)


main()
