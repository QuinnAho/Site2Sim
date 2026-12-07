"""a grass group's varieties from the fab scans its class rows name (the grass step's first source, lane gp).

one variety per mesh of each class, found by the class's scan id under tuning.FAB_MESH_ROOTS, planned by
cover_rules.variety. plan() is pure and tested, varieties() is the unreal glue.
"""

from site2sim_build import cover_rules as C
from site2sim_build import scatter_rules as R


def plan(classes, paths_by_class, params, numbers):
    """[(class row, variety plan, mesh paths)] for each class with meshes, in order, and the missing
    messages of those without. the plan is cover_rules.variety's, one per class, split over its meshes."""
    out, missing = [], []
    for c in classes:
        paths = paths_by_class.get(c["class"], [])
        if not paths:
            missing.append(R.missing_message(c))
            continue
        out.append((c, C.variety(c, len(paths), params, numbers), paths))
    return out, missing


def varieties(ctx, group, classes, assets, numbers):
    """(grass varieties, what was made, missing messages) for a group, from its classes' scans."""
    import unreal

    from site2sim_build import tuning as T

    params = ctx.build["scatter"]["parameters"] if ctx.build.get("scatter") else {}
    found = {c["class"]: R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS) for c in classes}
    planned, missing = plan(classes, found, params, numbers)
    vs, made = [], []
    for _, p, paths in planned:
        sizes = []
        for path in paths:
            mesh = unreal.EditorAssetLibrary.load_asset(path)
            # the scan's real size, so its density can be held to its footprint (the owner's steer)
            b = mesh.get_bounding_box()
            sizes.append([round((b.max.x - b.min.x) / 100, 2), round((b.max.y - b.min.y) / 100, 2),
                          round((b.max.z - b.min.z) / 100, 2)])
            v = unreal.GrassVariety()
            v.set_editor_property("grass_mesh", mesh)
            v.set_editor_property("grass_density", unreal.PerPlatformFloat(p["density_per_100m2"]))
            v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(p["cull_cm"][0]))
            v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(p["cull_cm"][1]))
            v.set_editor_property("scale_x", unreal.FloatInterval(*p["scale"]))
            v.set_editor_property("instance_world_position_offset_disable_distance", p["wpo_disable_cm"])
            v.set_editor_property("cast_dynamic_shadow", p["dynamic_shadow"])
            # the wind moves the leaves, not the shadow: a still shadow is cached once
            v.set_editor_property("shadow_cache_invalidation_behavior",
                                  unreal.ShadowCacheInvalidationBehavior.RIGID)
            vs.append(v)
        made.append({**p, "meshes": len(paths), "size_m_xyz": sizes})
    return vs, made, missing
