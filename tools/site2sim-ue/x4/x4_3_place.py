#!/usr/bin/env python3
"""x4 step 3: place the oaks from trees.csv as skinned instances on a flat level, one level per count.

python tools/site2sim-ue/x4/x4_3_place.py [--counts 1000,10000,47870], with an editor the kit started.
route: one InstancedSkinnedMeshComponent per variant, its transform provider a DynamicWindData asset, filled
with AddInstances. a count takes the trees nearest the site centre, so every level holds the same core at
real density. the four variants go in turn by row, the yaw comes from a fixed seed and the scale is the row's
height over the variant's own bounds height. each level is saved, reloaded and its instances counted.
writes .runs/x4/place.json and poses.json, prints one PASS or FAIL line.
"""
import argparse
import csv
import json
import random
import sys

import x4common as C


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"id": int(r["id"]), "x": float(r["x_cm"]), "y": float(r["y_cm"]),
                 "h": float(r["height_cm"])} for r in csv.DictReader(f)]


def centre(rows):
    xs, ys = [r["x"] for r in rows], [r["y"] for r in rows]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def layout(rows, count, seed, variant_heights, ground_z):
    """per variant a list of [x, y, z, yaw, scale]. a tree keeps its yaw and variant at every count."""
    rows = sorted(rows, key=lambda r: r["id"])
    rng = random.Random(seed)
    yaw = {r["id"]: rng.uniform(0.0, 360.0) for r in rows}
    n = len(variant_heights)
    variant = {r["id"]: i % n for i, r in enumerate(rows)}
    cx, cy = centre(rows)
    near = sorted(rows, key=lambda r: ((r["x"] - cx) ** 2 + (r["y"] - cy) ** 2, r["id"]))[:count]
    out = [[] for _ in range(n)]
    for r in sorted(near, key=lambda r: r["id"]):
        v = variant[r["id"]]
        scale = round(r["h"] / variant_heights[v], 4)
        out[v].append([r["x"], r["y"], ground_z, round(yaw[r["id"]], 3), scale])
    return out


def poses(rows, p, ground_z):
    """three fixed poses: near one tree's crown, at eye height among trees, and high over the site."""
    cx, cy = centre(rows)
    t = min(rows, key=lambda r: ((r["x"] - cx) ** 2 + (r["y"] - cy) ** 2, r["id"]))
    base = {"fov": p["fov"], "width": p["width"], "height": p["height"]}
    # looking along +y, so a sway along x (wind from the west) moves across the picture
    return {"tree": t, "poses": [
        {**base, "name": "near", "location": {"x": t["x"], "y": t["y"] - p["near_distance_cm"],
                                               "z": ground_z + t["h"] * p["near_height_frac"]},
         "rotation": {"pitch": 0.0, "yaw": 90.0, "roll": 0.0}},
        {**base, "name": "ground", "location": {"x": cx, "y": cy, "z": ground_z + p["ground_eye_cm"]},
         "rotation": {"pitch": p["ground_pitch"], "yaw": p["ground_yaw"], "roll": 0.0}},
        {**base, "name": "high", "location": {"x": cx, "y": cy, "z": ground_z + p["high_z_cm"]},
         "rotation": {"pitch": -90.0, "yaw": 0.0, "roll": 0.0}},
    ]}


# engine side, runs inside the editor

def engine_new_level(level, half, ground_z, provider_path):
    import unreal

    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(level):
        # a rerun empties this experiment's own level rather than making it again
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world.get_path_name().split(".")[0] != level and not lvl.load_level(level):
            raise RuntimeError(f"load_level failed for {level}")
        actors.destroy_actors(actors.get_all_level_actors())
    elif not lvl.new_level(level, False):
        raise RuntimeError(f"new_level failed for {level}")
    plane = actors.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"),
                                           unreal.Vector(0, 0, ground_z))
    plane.set_actor_scale3d(unreal.Vector(half / 50.0, half / 50.0, 1.0))  # the plane is 100 cm wide
    plane.set_actor_label("x4_ground")
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000),
                                        unreal.Rotator(roll=0, pitch=-40, yaw=30))
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sky.light_component.set_editor_property("real_time_capture", False)
    sky.light_component.recapture_sky()
    return wind_provider(provider_path)


def wind_provider(path):
    import unreal

    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path).get_path_name()
    folder, name = path.rsplit("/", 1)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    a = tools.create_asset(name, folder, unreal.DynamicWindData, unreal.DynamicWindDataFactory())
    if a is None:
        raise RuntimeError("could not make the DynamicWindData asset")
    unreal.EditorAssetLibrary.save_loaded_asset(a, False)
    return a.get_path_name()


def engine_add_variant(label, mesh_path, provider_path, rows):
    import unreal

    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    actor.set_actor_label(label)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    handle, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.InstancedSkinnedMeshComponent))
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = lib.get_object(lib.get_data(handle))
    if comp is None:
        raise RuntimeError(f"no component made for {label}: {fail}")
    comp.set_skinned_asset_and_update(unreal.load_asset(mesh_path))
    comp.set_transform_provider(unreal.load_asset(provider_path))
    tfs = [unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw),
                            unreal.Vector(s, s, s)) for x, y, z, yaw, s in rows]
    comp.add_instances(tfs, [0] * len(tfs), False, True)
    return {"label": label, "component": comp.get_name(), "count_after_add": comp.get_instance_count()}


def engine_save_and_count(level):
    import unreal

    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    saved = lvl.save_current_level()
    # load another level first, so the count comes from disk and not from memory
    lvl.new_level("/Temp/x4_blank", False)
    if not lvl.load_level(level):
        raise RuntimeError(f"load_level failed for {level}")
    return {"saved": saved, **engine_count()}


def engine_count():
    import unreal

    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    per = {}
    for a in actors:
        for c in a.get_components_by_class(unreal.InstancedSkinnedMeshComponent):
            asset = c.get_editor_property("skinned_asset")
            tp = c.get_transform_provider()
            per[a.get_actor_label()] = {"instances": c.get_instance_count(),
                                        "mesh": asset.get_name() if asset else None,
                                        "provider": tp.get_class().get_name() if tp else None}
    return {"per_actor": per, "instances": sum(v["instances"] for v in per.values())}


def level_size_bytes(level):
    rel = level.removeprefix("/Game/")
    f = C.ROOT / "ue" / "Content" / f"{rel}.umap"
    return f.stat().st_size if f.is_file() else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--counts")
    args = ap.parse_args(argv)
    t = C.tuning()
    counts = [int(c) for c in args.counts.split(",")] if args.counts else t["counts"]
    load = json.loads((C.out_dir() / "load.json").read_text(encoding="utf-8"))
    heights = [tr["height_cm"] for tr in load["trees"]]
    rows = read_rows(C.ROOT / t["trees_csv"])
    C.write_json("poses.json", poses(rows, t["poses"], t["ground_z_cm"]))
    provider = f"{t['asset_folder']}/x4_wind_provider"
    results, fails = [], []
    with C.session() as s:
        for n in counts:
            level = f"{t['level']}_{n}"
            per_variant = layout(rows, n, t["seed"], heights, t["ground_z_cm"])
            prov = C.call_engine(s, "x4_3_place", "engine_new_level", level, t["ground_half_size_cm"],
                                 t["ground_z_cm"], provider)
            adds = []
            for v, vrows in enumerate(per_variant):
                mesh = f"{t['oak_folder']}/{t['trees'][v]}"
                adds.append(C.call_engine(s, "x4_3_place", "engine_add_variant", f"x4_oak_{'ABCD'[v]}",
                                          mesh, prov, vrows))
            back = C.call_engine(s, "x4_3_place", "engine_save_and_count", level)
            size = level_size_bytes(level)
            r = {"count": n, "level": level, "asked_per_variant": [len(v) for v in per_variant],
                 "adds": adds, "readback": back, "umap_bytes": size, "provider": prov}
            results.append(r)
            print(json.dumps(r))
            if back["instances"] != n:
                fails.append(f"{n}: read back {back['instances']}")
    C.write_json("place.json", {"results": results})
    ok = not fails
    note = ", ".join(f"{r['count']} read back {r['readback']['instances']} "
                     f"({(r['umap_bytes'] or 0) / 1e6:.1f} MB)" for r in results)
    print(f"{'PASS' if ok else 'FAIL'} x4 place - {note}{'; ' + '; '.join(fails) if fails else ''}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
