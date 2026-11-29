#!/usr/bin/env python3
"""v1 steps 5 and 6: a level to fly beside the pack oaks, and the count of distinct silhouettes.

python tools/site2sim-ue/v1/v1_level.py build|check|frames|silhouettes, with an editor the kit started.
- build: /Game/Sites/_grown/variety on a flat plane. a row of the grown oaks and a row of the pack oaks (A to
  D in turn), 15 m apart, under the project's light preset (step_light), and a camera S2S_View_Variety
  looking along both rows at eye height. trees stand at their real size. the level is saved and reloaded.
- check: load the saved level and count its trees per row and its camera.
- frames: one Lit frame of each row from one fixed pose, the other row hidden for it. PNGs to .runs/v1/frames.
- silhouettes: each tree alone in an empty unlit level, framed by its own bounds, one Unlit frame. the
  mask is every pixel brighter than the threshold. masks are scaled to one height and grouped: two are the
  same when they overlap by over 90%. prints the count for each row of 12.
writes .runs/v1/level_<verb>.json and prints one PASS or FAIL line.
"""
import json
import math
import sys
from pathlib import Path

import v1common as C
import v1rules as R

sys.path.insert(0, str(C.ROOT / "tools/ue-kit/VerifyKit/Content/Python/verify_kit"))
import pixels  # noqa: E402

TAG = "s2s.v1"
ROW_TAGS = {"grown": "s2s.v1.row.grown", "pack": "s2s.v1.row.pack"}
STAGE = "/Game/Sites/_grown/silhouette_stage"

# engine side, runs inside the editor


def _les():
    import unreal

    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def _open_fresh(level):
    """open level, made new when missing. our tagged actors from an earlier run are removed."""
    import unreal

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(level):
        # the level is rebuilt anyway, so unsaved changes (a frame step's hidden trees) are dropped, never
        # saved. discard skips the save and only loads from disk (LevelEditorSubsystem.cpp, LoadLevel)
        if not _les().load_level(level, unreal.LevelEditorUnsavedChangesPolicy.DISCARD):
            raise RuntimeError(f"could not load {level}")
        for a in eas.get_all_level_actors():
            tags = [str(t) for t in a.get_editor_property("tags")]
            if any(t.startswith("s2s.") for t in tags):
                eas.destroy_actor(a)
    elif not _les().new_level(level, False):
        raise RuntimeError(f"could not make {level}")
    return eas


def _tag(actor, *tags):
    import unreal

    old = [str(t) for t in actor.get_editor_property("tags")]
    actor.set_editor_property("tags", [unreal.Name(t) for t in [*old, *tags]])


def _provider(folder):
    import unreal

    path = f"{folder}/v1_tree_wind"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    a = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "v1_tree_wind", folder, unreal.DynamicWindData, unreal.DynamicWindDataFactory())
    if a is None:
        raise RuntimeError("could not make the DynamicWindData asset")
    unreal.EditorAssetLibrary.save_loaded_asset(a, False)
    return a


def _add_tree(actor, mesh, provider, x, y, z):
    """one skinned instance component with one tree, the route step_trees uses."""
    import unreal

    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    handle, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.InstancedSkinnedMeshComponent))
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = lib.get_object(lib.get_data(handle))
    if comp is None:
        raise RuntimeError(f"no component made: {fail}")
    comp.set_skinned_asset_and_update(mesh)
    comp.set_transform_provider(provider)
    tf = unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(0.0, 0.0, 0.0), unreal.Vector(1, 1, 1))
    comp.add_instances([tf], [0], False, True)
    return comp


def _row(eas, label, row_tag, meshes, y, lay, provider):
    import unreal

    actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, y, 0))
    actor.set_actor_label(label)
    _tag(actor, TAG, row_tag)
    out = []
    for i, path in enumerate(meshes):
        m = unreal.load_asset(path)
        if m is None:
            raise RuntimeError(f"missing {path}")
        # the mesh's own base stands on the ground: its lowest point at z 0, nothing scaled
        b = m.get_bounds()
        z = -(b.origin.z - b.box_extent.z)
        x = i * lay["spacing_cm"]
        _add_tree(actor, m, provider, x, y, z)
        out.append({"path": path, "x_cm": x, "y_cm": y, "height_cm": round(b.box_extent.z * 2, 1)})
    return out


def engine_build(level, grown, pack, lay, label, folder):
    import types

    import unreal
    from site2sim_build import step_light

    eas = _open_fresh(level)
    half = lay["ground_half_size_cm"]
    centre = unreal.Vector(half / 2, lay["row_gap_cm"] / 2, 0)
    ground = eas.spawn_actor_from_class(unreal.StaticMeshActor, centre)
    ground.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    ground.set_actor_scale3d(unreal.Vector(half * 2 / 100, half * 2 / 100, 1))
    ground.set_actor_label("s2s_v1_ground")
    _tag(ground, TAG)
    ctx = types.SimpleNamespace(build={}, out={})
    step_light.run(ctx)
    provider = _provider(folder)
    rows = {"grown": _row(eas, "s2s_v1_row_grown", ROW_TAGS["grown"], grown, 0.0, lay, provider),
            "pack": _row(eas, "s2s_v1_row_pack", ROW_TAGS["pack"], pack, lay["row_gap_cm"], lay, provider)}
    eye = unreal.Vector(-lay["camera_back_cm"], lay["row_gap_cm"] / 2, lay["eye_cm"])
    cam = eas.spawn_actor_from_class(unreal.CameraActor, eye)
    cam.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
    cam.set_actor_label(label)
    _tag(cam, TAG)
    if not _les().save_current_level():
        raise RuntimeError("could not save the level")
    return {"rows": rows, "light": ctx.out, **engine_check(level)}


def engine_check(level):
    """load the saved level from disk and count its trees per row and its cameras."""
    import unreal

    _les().load_level(level)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    back = {k: 0 for k in ROW_TAGS}
    for a in actors:
        tags = [str(t) for t in a.get_editor_property("tags")]
        for k, t in ROW_TAGS.items():
            if t in tags:
                back[k] += sum(c.get_instance_count() for c in a.get_components_by_class(
                    unreal.InstancedSkinnedMeshComponent))
    cams = [a.get_actor_label() for a in actors if isinstance(a, unreal.CameraActor)]
    lights = sorted(a.get_actor_label() for a in actors if a.get_actor_label().startswith("s2s_"))
    return {"read_back": back, "cameras": cams, "labels": lights}


def engine_row_visible(level, visible):
    """visible: {row: bool}. sets each row's components visible or not, in the open level."""
    import unreal

    if _les().get_current_level().get_outermost().get_name() != level:
        _les().load_level(level)
    out = {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        tags = [str(t) for t in a.get_editor_property("tags")]
        for k, t in ROW_TAGS.items():
            if t in tags:
                for c in a.get_components_by_class(unreal.InstancedSkinnedMeshComponent):
                    c.set_visibility(bool(visible[k]))
                out[k] = bool(visible[k])
    return out


def engine_stage(mesh_path, folder):
    """the silhouette stage: an empty level holding one tree, the given mesh. returns its bounds."""
    import unreal

    eas = _open_fresh(STAGE)
    m = unreal.load_asset(mesh_path)
    actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    _tag(actor, TAG)
    b = m.get_bounds()
    _add_tree(actor, m, _provider(folder), 0.0, 0.0, -(b.origin.z - b.box_extent.z))
    return {"height_cm": b.box_extent.z * 2, "width_x_cm": b.box_extent.x * 2,
            "width_y_cm": b.box_extent.y * 2, "centre_x_cm": b.origin.x, "centre_y_cm": b.origin.y}


# host side


def _tree_paths(t):
    grown = json.loads((C.out_dir() / "grow.json").read_text(encoding="utf-8"))
    g = [f"{t['set_folder']}/{tr['name']}" for tr in grown["trees"]]
    n = len(g)
    p = [f"{t['oak_folder']}/{t['pack_trees'][i % len(t['pack_trees'])]}" for i in range(n)]
    return g, p


def mask_of(png_path, threshold):
    w, h, ctype, rows = pixels.decode(Path(png_path).read_bytes())
    bpp = pixels.BYTES_PER_PIXEL[ctype]
    ch = pixels.COLOUR_CHANNELS[ctype]
    return [[1 if max(r[x * bpp:x * bpp + ch]) > threshold else 0 for x in range(w)] for r in rows]


def silhouettes(s, t):
    sil = t["silhouette"]
    cap = sil["capture"]
    folder = C.out_dir() / "silhouettes"
    g, p = _tree_paths(t)
    out = {}
    for row, paths in (("grown", g), ("pack", p)):
        masks, shots = [], []
        for i, path in enumerate(paths):
            b = C.call_engine(s, "v1_level", "engine_stage", path, t["grown_root"])
            # frame the tree's larger side with a margin, from the side along -x, at the bounds' middle
            size = max(b["height_cm"], b["width_y_cm"]) * sil["margin"]
            d = size / 2 / math.tan(math.radians(cap["fov"] / 2))
            at = {"x": b["centre_x_cm"] - d - b["width_x_cm"] / 2, "y": b["centre_y_cm"],
                  "z": b["height_cm"] / 2}
            pose = {"location": at, "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0}, "fov": cap["fov"],
                    "width": cap["width"], "height": cap["height"]}
            fr = C.capture(s, pose, folder, f"{row}_{i:02d}")
            png = json.loads(fr)["path"] if isinstance(fr, str) else fr["path"]
            m = mask_of(png, sil["sky_threshold"])
            masks.append(R.normalise(m, sil["norm_height_px"]))
            shots.append({"path": path, "png": png, "cells": sum(map(sum, m))})
        n, groups = R.distinct(masks, sil["same_overlap"])
        pair = [[round(R.overlap(a, b), 3) for b in masks] for a in masks]
        out[row] = {"distinct": n, "groups": groups, "overlap": pair, "shots": shots}
    return out


def frames(s, t):
    lay = t["level_layout"]
    fr_cfg = t["frames"]
    folder = C.out_dir() / "frames"
    n = len(_tree_paths(t)[0])
    mid = (n - 1) * lay["spacing_cm"] / 2
    out = {}
    for row, y, yaw in (("grown", 0.0, 90.0), ("pack", lay["row_gap_cm"], -90.0)):
        C.call_engine(s, "v1_level", "engine_row_visible", t["level"], {"grown": row == "grown",
                                                                         "pack": row == "pack"})
        back = fr_cfg["distance_cm"] * (-1 if yaw > 0 else 1)
        pose = {"location": {"x": mid, "y": y + back, "z": fr_cfg["z_cm"]},
                "rotation": {"pitch": 0.0, "yaw": yaw, "roll": 0.0}, "fov": fr_cfg["fov"],
                "width": fr_cfg["width"], "height": fr_cfg["height"]}
        r = C.capture(s, pose, folder, f"row_{row}")
        out[row] = {"pose": pose, "frame": json.loads(r) if isinstance(r, str) else r}
    C.call_engine(s, "v1_level", "engine_row_visible", t["level"], {"grown": True, "pack": True})
    return out


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else ""
    t = C.tuning()
    with C.session() as s:
        if verb == "build":
            g, p = _tree_paths(t)
            r = C.call_engine(s, "v1_level", "engine_build", t["level"], g, p, t["level_layout"],
                              t["camera_label"], t["grown_root"])
            ok = r["read_back"] == {"grown": len(g), "pack": len(p)} and t["camera_label"] in r["cameras"]
            note = f"read back {r['read_back']}, cameras {r['cameras']}, actors {r['labels']}"
        elif verb == "check":
            g, p = _tree_paths(t)
            r = C.call_engine(s, "v1_level", "engine_check", t["level"])
            ok = r["read_back"] == {"grown": len(g), "pack": len(p)} and t["camera_label"] in r["cameras"]
            note = f"read back {r['read_back']}, cameras {r['cameras']}, actors {r['labels']}"
        elif verb == "frames":
            r = frames(s, t)
            ok = all(v["frame"].get("path") for v in r.values())
            note = f"{[v['frame'].get('path') for v in r.values()]}"
        elif verb == "silhouettes":
            r = silhouettes(s, t)
            # put the variety level back as the open level
            C.call_engine(s, "v1_level", "engine_row_visible", t["level"], {"grown": True, "pack": True})
            ok = all(len(v["shots"]) == len(v["groups"]) and all(x["cells"] > 0 for x in v["shots"])
                     for v in r.values())
            note = (f"grown {r['grown']['distinct']} of {len(r['grown']['groups'])} distinct, "
                    f"pack {r['pack']['distinct']} of {len(r['pack']['groups'])} distinct "
                    f"(same above {t['silhouette']['same_overlap']} overlap)")
        else:
            print(__doc__)
            return 2
    C.write_json(f"level_{verb}.json", r)
    print(f"{'PASS' if ok else 'FAIL'} v1 level {verb} - {note}"[:2000])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
