"""step: the trees. every row of the package's tree table inside build.json's trees.bounds stands on the
landscape at its place, base height, yaw and scale, as the package says. a tree the cliff rule moved stands at
its trunk and leans toward its crown top, by tree_rules.place_of. the step works nothing else out.

reads only build.json's trees block and its trees.csv. it does nothing without a trees block with assets (a
0.5.0 package). each variant's bounds height in the engine is checked against build.json first. trees go into
square tile actors (tuning.TREE_TILE_M), spatially loaded, one skinned instance component per variant per
tile, all on one DynamicWindData transform provider in the step's folder. each component carries the tag
s2s.trees.<variant> and each instance its row id in custom data, which the check reads.
the placement route is x4's (tools/site2sim-ue/x4/x4_3_place.py). a new route is a new step file.
"""

import csv

import unreal

from site2sim_build import common
from site2sim_build import tree_rules as R
from site2sim_build import tuning as T

NAME = "step_trees"
# the wind provider is made fresh each run, so its folder goes on a clear
CLEAR_FOLDER = True


def measured_bounds_m(want):
    """variant -> the loaded asset's bounds height in metres, or None when it is not installed."""
    out = {}
    for v, a in want.items():
        asset = unreal.EditorAssetLibrary.load_asset(a["path"]) if unreal.EditorAssetLibrary.does_asset_exist(
            a["path"]) else None
        out[v] = None if asset is None else asset.get_bounds().box_extent.z * 2 / R.CM_PER_M
    return out


def wind_provider(ctx):
    folder = ctx.folder(NAME)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    a = tools.create_asset(T.TREE_WIND_PROVIDER_NAME, folder, unreal.DynamicWindData,
                           unreal.DynamicWindDataFactory())
    if a is None:
        raise RuntimeError("could not make the DynamicWindData asset")
    unreal.EditorAssetLibrary.save_loaded_asset(a, False)
    return a


def add_component(actor, mesh, provider, variant, trees):
    """one skinned instance component on actor holding trees, in world space, each with its row id."""
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    handle, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.InstancedSkinnedMeshComponent))
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = lib.get_object(lib.get_data(handle))
    if comp is None:
        raise RuntimeError(f"no component made for {actor.get_actor_label()} {variant}: {fail}")
    comp.set_skinned_asset_and_update(mesh)
    comp.set_transform_provider(provider)
    if not T.TREE_COLLISION:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    comp.set_editor_property("component_tags", [unreal.Name(R.VARIANT_TAG + variant)])
    comp.set_num_custom_data_floats(T.TREE_ID_SLOT + 1)
    tfs = [unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw),
                            unreal.Vector(s, s, s)) for _, x, y, z, pitch, yaw, roll, s in trees]
    comp.add_instances(tfs, [0] * len(tfs), False, True)
    if comp.get_instance_count() != len(trees):
        raise RuntimeError(f"{variant}: {comp.get_instance_count()} instances after adding {len(trees)}")
    # the commandlet hands out no valid instance ids (set_custom_data_value finds none, measured on the
    # fixture), so the ids go straight into the custom data array, in the order the instances were added
    data = [0.0] * (len(trees) * (T.TREE_ID_SLOT + 1))
    for i, t in enumerate(trees):
        data[i * (T.TREE_ID_SLOT + 1) + T.TREE_ID_SLOT] = float(t[0])
    comp.set_editor_property("instance_custom_data", data)
    return comp.get_instance_count()


def place(ctx, trees, want, provider):
    with open(ctx.file(trees["file"]), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    loc = ctx.build["location_cm"]
    origin, tile_cm = (loc["x"], loc["y"]), T.TREE_TILE_M * R.CM_PER_M
    groups = R.tiles(rows, trees.get("bounds"), origin, tile_cm, want)
    meshes = {v: unreal.EditorAssetLibrary.load_asset(a["path"]) for v, a in want.items()}
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors, placed = {}, {}
    for (tile, v), ts in groups.items():
        actor = actors.get(tile)
        if actor is None:
            cx, cy = R.tile_centre(tile, origin, tile_cm)
            actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(cx, cy, min(t[3] for t in ts)))
            if actor is None:
                raise RuntimeError(f"could not spawn the tree tile {tile}")
            actor.set_actor_label(R.tile_label(T.TREE_ACTOR_PREFIX, tile))
            actor.set_folder_path(T.TREE_OUTLINER_FOLDER)
            common.mark(actor, NAME)
            actors[tile] = actor
        placed[v] = placed.get(v, 0) + add_component(actor, meshes[v], provider, v, ts)
    ctx.out["trees_rows"] = len(rows)
    ctx.out["trees_tiles"] = len(actors)
    ctx.out["trees_components"] = len(groups)
    ctx.out["trees_placed"] = dict(sorted(placed.items()))
    want_counts = R.counts(groups)
    if placed != want_counts:
        raise RuntimeError(f"placed {placed}, the table has {want_counts} inside the bounds")


def run(ctx):
    trees = ctx.build.get("trees")
    if not trees or not trees.get("assets"):
        ctx.out["trees"] = "skipped: build.json has no trees block with assets"
        return
    want = R.variants(trees)
    got = ctx.timed("trees_bounds", measured_bounds_m, want)
    ctx.out["trees_bounds_m"] = {v: None if h is None else round(h, 3) for v, h in got.items()}
    problems = R.bounds_problems(want, got, T.TREE_BOUNDS_TOL)
    if problems:
        raise RuntimeError("; ".join(problems))
    provider = ctx.timed("trees_wind_provider", wind_provider, ctx)
    ctx.timed("trees_place", place, ctx, trees, want, provider)
