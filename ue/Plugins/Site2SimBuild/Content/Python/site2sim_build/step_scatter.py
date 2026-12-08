"""step: the ground scatter. builds our own PCG graph from build.json's scatter block and puts one volume
over the patch, named S2S_Scatter in the outliner. the graph is run and saved by its own editor process
(site2sim_build_generate.py), because a PCG graph only runs while the editor ticks.

the step only wires. it reads the branch names from build.json and calls each branch's file
(scatter_branch_<name>.py) to add its nodes, with the inputs that branch names (scatter_input_*.py) and one
plan per class from scatter_rules. a branch named in build.json with no file fails the build with its name.
the eight parameters are graph parameters, set on the volume from build.json, and can be turned there by
hand. CullScale is the exception: the step bakes it into each class's cull distances.
"""

import csv
import importlib
import json

import unreal

from site2sim_build import common
from site2sim_build import cover_rules as C
from site2sim_build import scatter_graph as G
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T

NAME = "step_scatter"
# the graph is made fresh each run, so its folder goes on a clear
CLEAR_FOLDER = True
# input name -> the file that makes it. a branch says which inputs it reads
INPUTS = {"ground": "scatter_input_paint_weights", "trees": "scatter_input_trees_table",
          "cover": "scatter_input_cover_maps"}
# the branch the cover groups grow in. its classes are build.json's ground_cover rows, not scatter rows
PLANTS = "ground_plants"
TYPES = {"int": unreal.PCGMetadataTypes.INTEGER32, "double": unreal.PCGMetadataTypes.DOUBLE}


def branch_module(name):
    try:
        return importlib.import_module(f"site2sim_build.scatter_branch_{name}")
    except ModuleNotFoundError:
        return None


def floor_inputs(ctx):
    """what the forest floor sizes itself from: the tree points the graph would see, the patch, and the paint
    masks' rows down to the patch's last row."""
    box = R.patch_box(ctx.build)
    loc, sc, n = ctx.build["location_cm"], ctx.build["scale_cm"]["x"], ctx.build["landscape"]["vertices"]
    last = R.patch_cells(box, (loc["x"], loc["y"]), sc, n)[0][1] + 1
    grids = {}
    for p in ctx.build["paint_layers"]:
        with open(ctx.file(p["file"]), "rb") as f:
            grids[p["name"]] = R.read_png_gray8(f.read(), last)[2]
    trees = importlib.import_module(f"site2sim_build.{INPUTS['trees']}").tree_points(ctx)
    return {"box": box, "origin": (loc["x"], loc["y"]), "scale": sc, "grids": grids, "trees": trees}


def plans(ctx, scatter):
    """one plan per stored class, by branch. a class whose meshes are not installed fails the build with
    every missing listing's link."""
    assets = [str(a) for root in T.FAB_MESH_ROOTS for a in unreal.EditorAssetLibrary.list_assets(root, True, False)]
    numbers = {"cluster_radius_m": T.SCATTER_CLUSTER_RADIUS_M,
               "cluster_seed": T.SCATTER_CLUSTER_SEED, "sampler_seed": T.SCATTER_SAMPLER_SEED,
               "collision_min_cm": T.SCATTER_COLLISION_MIN_CM}
    out, missing = {}, []
    skip = T.SCATTER_PLANTS_REPLACES if plants_on(ctx) else ()
    ctx.out["scatter_branches_replaced"] = list(skip)
    for branch, classes in R.by_branch(scatter).items():
        if branch in skip:
            continue
        out[branch] = []
        floor = getattr(branch_module(branch), "FLOOR", False) and floor_inputs(ctx)
        for c in classes:
            paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
            if not paths:
                missing.append(R.missing_message(c))
                continue
            meshes = [unreal.EditorAssetLibrary.load_asset(p) for p in paths]
            box = meshes[0].get_bounding_box()
            height = box.max.z - box.min.z
            plan = R.class_plan(c, scatter["parameters"], meshes, height, numbers)
            if floor:
                plan["cluster"], plan["trees"] = R.floor_plan(
                    R.class_budget(c, floor["grids"], floor["box"], floor["origin"], floor["scale"]),
                    floor["trees"], floor["box"], numbers["cluster_radius_m"] * R.CM_PER_M, R.class_seed(c["class"], numbers["cluster_seed"]),
                    T.SCATTER_FLOOR_RAW_PER_BUDGET)
            out[branch].append(plan)
    if plants_on(ctx):
        out[PLANTS] = plant_plans(ctx, scatter["parameters"], assets, numbers, missing)
    if missing:
        ctx.out["missing_meshes"] = missing
        raise RuntimeError("; ".join(missing))
    return out


def plants_on(ctx):
    return T.SCATTER_PLANTS and bool(ctx.build.get("ground_cover"))


def plant_plans(ctx, params, assets, numbers, missing):
    """one plan per stored cover class (enabled static rows of the pcg groups), with its group's map."""
    gc = ctx.build["ground_cover"]
    out = []
    wanted = C.grass_groups_wanted(T.GRASS_GROUPS, T.GRASS_LEAF_LITTER, T.GRASS_LEAF_LITTER_GROUP)
    # a group the grass step draws is not stored a second time
    for g, rows in C.plant_groups(gc, wanted, T.SCATTER_GRASS):
        for c in rows:
            paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
            if not paths:
                missing.append(R.missing_message(c))
                continue
            meshes = [unreal.EditorAssetLibrary.load_asset(p) for p in paths]
            box = meshes[0].get_bounding_box()
            plan = C.plant_plan(c, g, params, meshes, box.max.z - box.min.z, numbers)
            plan["extent_cm"] = T.PLANT_POINT_EXTENT_CM
            plan["mesh_height_cm"] = round(box.max.z - box.min.z, 1)
            out.append(plan)
    return out


def build_graph(ctx, scatter, by_branch):
    pcg = G.tool("CreateGraph", T.SCATTER_GRAPH_NAME, ctx.folder(NAME))
    if pcg is None:
        raise RuntimeError("could not create the scatter graph")
    params = scatter["parameters"]
    G.set_params(pcg, params, {k: TYPES[t] for k, t in R.param_types(params).items()})
    g = G.Graph(pcg)
    made, inputs = {}, {}
    for branch, ps in by_branch.items():
        mod = branch_module(branch)
        for name in mod.INPUTS:
            if name not in inputs:
                inputs[name] = importlib.import_module(f"site2sim_build.{INPUTS[name]}").make(g, ctx)
        before = g.made
        mod.add(g, inputs, ps)
        made[branch] = {"classes": [p["class"] for p in ps], "nodes": g.made - before}
    ctx.out["scatter_branches"] = made
    ctx.out["scatter_nodes"] = g.made
    ctx.out["scatter_classes"] = {p["class"]: {"meshes": len(p["meshes"]), "rate": p["rate"],
                                               "cluster": len(p.get("cluster", ())), "cull_cm": p["cull"],
                                               "collision": p["collision"],
                                               "mesh_height_cm": p.get("mesh_height_cm")}
                                  for ps in by_branch.values() for p in ps}
    ctx.out["save_graph"] = unreal.EditorAssetLibrary.save_loaded_asset(pcg, False)
    return pcg


def place_volume(ctx, scatter, pcg):
    centre, scale = R.volume(ctx.build, T.SCATTER_VOLUME_Z_MARGIN_CM, T.PCG_VOLUME_HALF_CM)
    vol = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        unreal.PCGVolume, unreal.Vector(*centre))
    if vol is None:
        raise RuntimeError("could not spawn the scatter volume")
    vol.set_actor_scale3d(unreal.Vector(*scale))
    vol.set_actor_label(T.SCATTER_ACTOR_LABEL)
    common.mark(vol, NAME)
    comp = vol.get_component_by_class(unreal.PCGComponent)
    comp.set_editor_property("generation_trigger", unreal.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
    comp.set_editor_property("is_component_partitioned", False)
    comp.set_graph(pcg)
    G.tool("SetGraphInstanceParams", vol, json.dumps(scatter["parameters"]))
    ctx.out["scatter_volume"] = {"label": T.SCATTER_ACTOR_LABEL, "centre_cm": list(centre), "scale": list(scale)}
    return centre, scale


def place_view(ctx, scatter, centre, scale):
    """the owner's way in. a location volume over the patch, so Load in its Details loads the ground and the
    plants there, and a camera at eye height among the trees, not spatially loaded, so it is always there
    to Pilot."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    area = eas.spawn_actor_from_class(unreal.LocationVolume, unreal.Vector(*centre))
    if area is None:
        raise RuntimeError("could not spawn the scatter area volume")
    area.set_actor_scale3d(unreal.Vector(*scale))
    area.set_actor_label(T.SCATTER_AREA_LABEL)
    common.mark(area, NAME)
    trees = ctx.build.get("trees")
    with open(ctx.file(trees["file"]), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    spot = R.view_spot(rows, R.patch_box(ctx.build), T.SCATTER_VIEW_INSET_CM, T.SCATTER_VIEW_NEAR_CM)
    if spot is None:
        raise RuntimeError("no tree inside the patch to put the view camera at")
    x, y, z, yaw = spot
    x, y = R.step_ahead(x, y, yaw, T.SCATTER_VIEW_TRUNK_CLEAR_CM)
    cam = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(x, y, z + T.SCATTER_VIEW_EYE_CM))
    if cam is None:
        raise RuntimeError("could not spawn the view camera")
    cam.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=T.SCATTER_VIEW_PITCH_DEG, yaw=yaw), False)
    cam.set_actor_label(T.SCATTER_VIEW_LABEL)
    cam.set_editor_property("is_spatially_loaded", False)
    cam.get_component_by_class(unreal.CameraComponent).set_editor_property("field_of_view", T.SCATTER_VIEW_FOV_DEG)
    common.mark(cam, NAME)
    ctx.out["scatter_view"] = {"area": T.SCATTER_AREA_LABEL, "camera": T.SCATTER_VIEW_LABEL,
                               "eye_cm": [x, y, z + T.SCATTER_VIEW_EYE_CM], "yaw_deg": round(yaw, 2)}


def run(ctx):
    scatter = ctx.build.get("scatter")
    if not scatter:
        ctx.out["scatter"] = "skipped: build.json has no scatter block"
        return
    missing = R.missing_branches(scatter["branches"], [b for b in scatter["branches"] if branch_module(b)])
    if missing:
        raise RuntimeError(f"build.json names scatter branches with no file: {missing}")
    by_branch = ctx.timed("scatter_plans", plans, ctx, scatter)
    pcg = ctx.timed("scatter_graph", build_graph, ctx, scatter, by_branch)
    centre, scale = ctx.timed("scatter_volume", place_volume, ctx, scatter, pcg)
    ctx.timed("scatter_view", place_view, ctx, scatter, centre, scale)
