"""lane 2d step 1, process one: the x3 fixture landscape, a small scatter graph built from the step's own
node chains, and a volume over it, saved. runs as the commandlet with -AllowCommandletRendering.

env: UEKIT_FIXTURE (folder from make_landscape_fixture.py), UEKIT_LEVEL, S2D_WEIGHT_LAYER (the layer the
weights proof samples, ProbeWest for the true PASS, ProbeEast for the true FAIL), S2D_MESH (any installed
mesh).
the graph has three proofs, each spawning into its own tag:
  weights    surface points kept where the layer's weight is 0.5 or more
  table      20 known points on a create points node, dropped onto the ground
  copy_all   a 3 point cluster copied onto the 20 points (60), copy_kept the same thinned by FixtureKeep
process two is the step's own generate run, process three scatter_fixture_dump.py.
"""

import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from landscape_common import Timer, load_fixture, write_sentinel  # noqa: E402
from scatter_fixture_build_table import CLUSTER, KEEP, TABLE, WEIGHT_RATE  # noqa: E402
from site2sim_build import common  # noqa: E402
from site2sim_build import scatter_graph as G  # noqa: E402
from site2sim_build import scatter_rules as R  # noqa: E402

EDIT_LAYER = "Layer"


def landscape(fx, level, t):
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not t("new_level", lvl.new_level, level, True):
        raise RuntimeError(f"new_level failed for {level}")
    pitch = fx["pitch_m"] * 100
    ls = t("create_landscape", les.create_landscape, unreal.Vector(0, 0, fx["z0_m"] * 100),
           unreal.Rotator(0, 0, 0),
           unreal.Vector(pitch, pitch, fx["scale_z"]), unreal.IntPoint(fx["components"], fx["components"]),
           fx["sections"], fx["quads_per_section"], None, 2)
    infos = {}
    for name in fx["layers"]:
        infos[name] = les.create_target_layer_info(name, level + "_layers")
        les.add_target_layer(ls, name, None)
        les.set_target_layer_info(ls, name, infos[name])
    les.import_heightmap_from_file(ls, EDIT_LAYER, os.path.join(fx["dir"], fx["height_png"]), False, False)
    for name, png in fx["layers"].items():
        les.import_weightmap_from_file(ls, EDIT_LAYER, name, os.path.join(fx["dir"], png), False, False)
    for info in infos.values():
        unreal.EditorAssetLibrary.save_loaded_asset(info, False)
    return ls


def graph(level, layer, mesh, out):
    folder = level.rsplit("/", 1)[0] + "/s2d_fixture_graph"
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        unreal.EditorAssetLibrary.delete_directory(folder)
    pcg = G.tool("CreateGraph", "PCG_s2d_fixture", folder)
    G.set_params(pcg, {"FixtureKeep": KEEP, "Seed": 1},
                 {"FixtureKeep": unreal.PCGMetadataTypes.DOUBLE, "Seed": unreal.PCGMetadataTypes.INTEGER32})
    g = G.Graph(pcg)
    land = G.landscape(g)
    nocull = (0, 0)
    # weights
    pts = G.surface_points(g, land, WEIGHT_RATE, 11)
    kept = G.weight_keep(g, pts, [layer], 0.5, 1.0)
    G.spawn(g, kept, [mesh], nocull, False, R.class_tag("weights"))
    # table
    table = G.table_points(g, TABLE)
    dropped = G.project(g, table, land)
    G.spawn(g, dropped, [mesh], nocull, False, R.class_tag("table"))
    # copy and thin
    cluster = G.table_points(g, CLUSTER)
    copied = G.project(g, G.copy_onto(g, cluster, table), land)
    G.spawn(g, copied, [mesh], nocull, False, R.class_tag("copy_all"))
    thinned = G.thin(g, copied, param="FixtureKeep", seed_param="Seed")
    G.spawn(g, thinned, [mesh], nocull, False, R.class_tag("copy_kept"))
    out["schema"] = str(G.tool("GetGraphSchema", pcg).graph_params_schema)[:1500]
    out["nodes"] = g.made
    out["graph_saved"] = unreal.EditorAssetLibrary.save_loaded_asset(pcg, False)
    out["graph"] = pcg.get_path_name()
    return pcg


def main():
    fx = load_fixture(os.environ["UEKIT_FIXTURE"])
    level = os.environ["UEKIT_LEVEL"]
    layer = os.environ.get("S2D_WEIGHT_LAYER", "ProbeWest")
    mesh = unreal.EditorAssetLibrary.load_asset(os.environ["S2D_MESH"])
    sec, out = {}, {"probe": "scatter_fixture_build", "level": level, "weight_layer": layer}
    t = Timer(sec)
    error = None
    try:
        if mesh is None:
            raise RuntimeError(f"no mesh at {os.environ['S2D_MESH']}")
        landscape(fx, level, t)
        pcg = t("graph", graph, level, layer, mesh, out)
        n = fx["vertices"]
        half = (n - 1) * fx["pitch_m"] * 50
        z = fx["z0_m"] * 100
        vol = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            unreal.PCGVolume, unreal.Vector(0, 0, z))
        vol.set_actor_scale3d(unreal.Vector(half / 100, half / 100, 5000 / 100))
        vol.set_actor_label("S2S_Scatter")
        common.mark(vol, "step_scatter")
        comp = vol.get_component_by_class(unreal.PCGComponent)
        comp.set_graph(pcg)
        on_demand = unreal.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND
        comp.set_editor_property("generation_trigger", on_demand)
        comp.set_editor_property("is_component_partitioned", False)
        lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        out["save_current_level"] = lvl.save_current_level()
        out["save_dirty_packages"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        note = f"fixture built: {out['nodes']} nodes, weights on {layer}"
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        note = f"fixture build failed: {error}"
        out["traceback"] = traceback.format_exc()[-1500:]
    out["seconds"], out["error"] = sec, error
    write_sentinel({"note": note, "metrics": out})
    if error:
        raise RuntimeError(note)


main()
