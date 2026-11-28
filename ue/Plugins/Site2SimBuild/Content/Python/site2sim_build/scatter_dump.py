"""reads what the scatter graph made off a level: each tagged instance component's class, meshes and places.

used by the generate run (counts) and by the check's read-back (the judge's dump). judges nothing.
"""

import unreal

from site2sim_build import common
from site2sim_build import scatter_rules as R

STEP = "step_scatter"


def volumes():
    """the scatter volumes the step made, found by its tag."""
    return [a for a in common.tagged(STEP) if isinstance(a, unreal.PCGVolume)]


def transform_of(comp, i):
    r = comp.get_instance_transform(i, True)
    # a bool return with an out value comes back as a tuple
    if isinstance(r, tuple):
        r = next(x for x in r if isinstance(x, unreal.Transform))
    return r


def components(actor):
    """[(tags, places, facts)] for every instance component on actor."""
    out = []
    for c in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
        tags = [str(t) for t in c.get_editor_property("component_tags")]
        places = []
        for i in range(c.get_instance_count()):
            t = transform_of(c, i).translation
            places.append((t.x, t.y, t.z))
        mesh = c.get_editor_property("static_mesh")
        facts = {"class": R.class_of(tags), "mesh": mesh.get_path_name() if mesh else None,
                 "instances": len(places), "collision": str(c.get_collision_enabled()),
                 "cull_cm": [c.get_editor_property("instance_start_cull_distance"),
                             c.get_editor_property("instance_end_cull_distance")]}
        out.append((tags, places, facts))
    return out


def read(actors):
    """the dump rows and one facts row per component, over every scatter volume."""
    comps = [c for a in actors for c in components(a)]
    return R.dump_rows([(t, p) for t, p, _ in comps]), [f for _, _, f in comps]
