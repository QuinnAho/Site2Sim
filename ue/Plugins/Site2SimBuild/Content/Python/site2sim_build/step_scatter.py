"""step: the ground scatter. builds our own PCG graph from build.json's scatter block and puts one volume
over the patch, named S2S_Scatter in the outliner. the graph is run and saved by its own editor process
(site2sim_build_generate.py), because a PCG graph only runs while the editor ticks.

the step only wires. it reads the branch names from build.json and calls each branch's file
(scatter_branch_<name>.py) to add its nodes, with the inputs that branch names (scatter_input_*.py) and one
plan per class from scatter_rules. a branch named in build.json with no file fails the build with its name.
the eight parameters are graph parameters, set on the volume from build.json, and can be turned there by
hand. CullScale is the exception: the step bakes it into each class's cull distances.
"""

import importlib
import json

import unreal

from site2sim_build import common
from site2sim_build import scatter_graph as G
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T

NAME = "step_scatter"
# the graph is made fresh each run, but its folder goes in run(), after the runner saved the clear: deleting
# a folder collects garbage, which would drop the cleared volume's pending delete and leave its file on disk
CLEAR_FOLDER = False
# input name -> the file that makes it. a branch says which inputs it reads
INPUTS = {"ground": "scatter_input_paint_weights", "trees": "scatter_input_trees_table"}
TYPES = {"int": unreal.PCGMetadataTypes.INTEGER32, "double": unreal.PCGMetadataTypes.DOUBLE}


def branch_module(name):
    try:
        return importlib.import_module(f"site2sim_build.scatter_branch_{name}")
    except ModuleNotFoundError:
        return None


def plans(ctx, scatter):
    """one plan per stored class, by branch. a class whose meshes are not installed fails the build with
    every missing listing's link."""
    assets = [str(a) for root in T.FAB_MESH_ROOTS for a in unreal.EditorAssetLibrary.list_assets(root, True, False)]
    numbers = {"cluster_radius_m": T.SCATTER_CLUSTER_RADIUS_M,
               "cluster_seed": T.SCATTER_CLUSTER_SEED, "sampler_seed": T.SCATTER_SAMPLER_SEED,
               "collision_min_cm": T.SCATTER_COLLISION_MIN_CM}
    out, missing, index = {}, [], 0
    for branch, classes in R.by_branch(scatter).items():
        out[branch] = []
        for c in classes:
            paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
            if not paths:
                missing.append(R.missing_message(c))
                continue
            meshes = [unreal.EditorAssetLibrary.load_asset(p) for p in paths]
            box = meshes[0].get_bounding_box()
            height = box.max.z - box.min.z
            out[branch].append(R.class_plan(c, index, scatter["parameters"], meshes, height, numbers))
            index += 1
    if missing:
        ctx.out["missing_meshes"] = missing
        raise RuntimeError("; ".join(missing))
    return out


def build_graph(ctx, scatter, by_branch):
    folder = ctx.folder(NAME)
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        ctx.out["scatter_folder_deleted"] = unreal.EditorAssetLibrary.delete_directory(folder)
    pcg = G.tool("CreateGraph", T.SCATTER_GRAPH_NAME, folder)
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
                                               "cluster": len(p["cluster"]), "cull_cm": p["cull"],
                                               "collision": p["collision"]}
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
    ctx.timed("scatter_volume", place_volume, ctx, scatter, pcg)
