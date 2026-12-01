"""reads what the tree step placed off a loaded level: each tagged component's variant and every instance's
row id, place, yaw, rotation, scale and the ground traced under it. writes trees_judge.py's dump. judges
nothing.
"""

import unreal

from site2sim_build import common
from site2sim_build import tree_rules as R
from site2sim_build import tuning as T

STEP = "step_trees"


def world_transforms(comp):
    """every instance's transform in level space, in instance order. read off the instance data property,
    because a level loaded in the commandlet gives no valid instance ids, so get_instance_transform returns
    None there (measured on the fixture)."""
    to_world = comp.get_world_transform()
    out = []
    for d in comp.get_editor_property("instance_data"):
        t = d.get_editor_property("transform")
        p, q, s = t.translation, t.rotation, t.scale3d
        local = unreal.Transform(unreal.Vector(p.x, p.y, p.z), unreal.Quat(q.x, q.y, q.z, q.w).rotator(),
                                 unreal.Vector(s.x, s.y, s.z))
        out.append(unreal.MathLibrary.compose_transforms(local, to_world))
    return out


def ground(world, x, y, top, bottom):
    """the z a straight-down trace hits at x, y and the actor it hits, or (None, None)."""
    hit = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(x, y, top), unreal.Vector(x, y, bottom), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True, [], unreal.DrawDebugTrace.NONE, True)
    p = hit.to_tuple() if hit is not None else None
    if not p or not p[0]:
        return None, None
    return p[5].z, (p[9].get_class().get_name() if p[9] else None)


def read(top, bottom):
    """the dump and one facts row per component, over every actor the tree step tagged."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    instances, facts, hit_by = [], [], {}
    for actor in common.tagged(STEP):
        for c in actor.get_components_by_class(unreal.InstancedSkinnedMeshComponent):
            v = R.variant_of([str(t) for t in c.get_editor_property("component_tags")])
            data = list(c.get_editor_property("instance_custom_data"))
            k = c.get_editor_property("num_custom_data_floats")
            tfs = world_transforms(c)
            n = len(tfs)
            for i, t in enumerate(tfs):
                loc, q = t.translation, t.rotation
                gz, what = ground(world, loc.x, loc.y, top, bottom)
                hit_by[what] = hit_by.get(what, 0) + 1
                instances.append(R.dump_row(data[i * k + T.TREE_ID_SLOT], v, loc.x, loc.y, loc.z,
                                            q.rotator().yaw, t.scale3d.x, gz, (q.x, q.y, q.z, q.w)))
            asset = c.get_editor_property("skinned_asset")
            tp = c.get_transform_provider()
            facts.append({"actor": actor.get_actor_label(), "variant": v, "instances": n,
                          "mesh": asset.get_path_name() if asset else None,
                          "provider": tp.get_class().get_name() if tp else None,
                          "collision": str(c.get_collision_enabled()), "custom_floats": k,
                          "spatially_loaded": actor.get_editor_property("is_spatially_loaded")})
    return instances, facts, hit_by


def bounds_m(variants):
    """variant -> the bounds height of its loaded asset in metres, as the engine reads it."""
    out = {}
    for v, path in variants.items():
        a = unreal.EditorAssetLibrary.load_asset(path)
        out[v] = None if a is None else round(a.get_bounds().box_extent.z * 2 / R.CM_PER_M, 4)
    return out
