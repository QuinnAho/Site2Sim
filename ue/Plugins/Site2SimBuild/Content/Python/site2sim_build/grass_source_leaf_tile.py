"""a grass group's varieties from the leaf tile (lane gg block 3, D-072): the picked variant's tiles and the
sticks as their own varieties, as the fixture placed them (block 2 part h second run).

every number is the recipe's (gg_tile.json, through leaf_tile.py) unless a tuning name overrides it. the tile
is made once by the probes' makers under tuning.LEAF_TILE_ROOT, a folder no level's build clears. the group's
class rows are not read: the tile is the group's mesh, the cover map still says where it grows.
plan() is pure and tested. varieties() is the unreal glue, written and not run yet.
"""

from site2sim_build import leaf_tile as L
from site2sim_build.asset_reuse import load_or_create


def knobs(T):
    """the build's tuning names this source reads, by role."""
    return {"variant": T.LEAF_TILE_VARIANT, "root": T.LEAF_TILE_ROOT,
            "tile_density_scale": T.LEAF_TILE_DENSITY_SCALE, "tile_end_cull_scale": T.LEAF_TILE_END_CULL_SCALE,
            "sticks_scale": tuple(T.LEAF_STICKS_SCALE), "sticks_density_scale": T.LEAF_STICKS_DENSITY_SCALE,
            "pull_near_m": T.LEAF_PULL_NEAR_M, "pull_far_m": T.LEAF_PULL_FAR_M, "pull_share": T.LEAF_PULL_SHARE}


def plan(recipe, k):
    """everything the glue needs: the variant, its tile rows and stick rows, the shadow, the pull overrides
    ({} is the recipe's own) and the make commands for a message."""
    r = L.pick_variant(recipe, k["variant"] or None)
    root = L.check_root(k["root"])
    return {"variant": r["variant"], "root": root,
            "tiles": L.tile_rows(r, root, k["tile_density_scale"], k["tile_end_cull_scale"]),
            "sticks": L.stick_rows(recipe["sticks"], L.stick_key(recipe, r["variant"]), root,
                                   k["sticks_density_scale"], k["sticks_scale"]),
            "shadow": bool(r["placement"]["dynamic_shadow"]),
            "pull": L.pull_overrides(recipe, r, k["pull_near_m"], k["pull_far_m"], k["pull_share"]),
            "make": L.make_commands(r["variant"], root)}


def missing_message(p, missing):
    return (f"the leaf tile {p['variant']} is not made under {p['root']}, missing {missing[:3]}. "
            f"make it from the repo root, one at a time: {' then '.join(p['make'])}")


def _pulled(ctx, mesh, values, folder):
    """per level copies of the tile's slots with the pull's parameters set, as the variety's override
    materials. a slot without them is left on the mesh's own (None). the shared tile is never changed."""
    import unreal

    mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    out = []
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        mat = sm.get_editor_property("material_interface")
        have = {str(n) for n in mel.get_scalar_parameter_names(mat)} if mat else set()
        if not set(values) <= have:
            out.append(None)
            continue
        name = f"MI_{mesh.get_name()}_{i}_pull"
        mi = load_or_create(eal, tools, name, folder, unreal.MaterialInstanceConstant,
                            unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)
        for n, v in values.items():
            if not mel.set_material_instance_scalar_parameter_value(mi, n, float(v)):
                raise RuntimeError(f"could not set {n} on {name}")
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        out.append(mi)
    if not any(out):
        raise RuntimeError(f"{mesh.get_name()} has no slot with the pull's parameters {sorted(values)}")
    return out


def varieties(ctx, group, classes, assets, numbers):
    """(grass varieties, what was made, []) for the group from the leaf tile. fails with the make commands
    when the tile or a stick is not under the root."""
    import unreal

    from site2sim_build import tuning as T

    eal = unreal.EditorAssetLibrary
    p = plan(L.raw(), knobs(T))
    rows = p["tiles"] + p["sticks"]
    missing = [m for m in dict.fromkeys(r["mesh"] for r in rows) if not eal.does_asset_exist(m)]
    if missing:
        raise RuntimeError(missing_message(p, missing))
    overrides = {}
    vs = []
    for row in rows:
        mesh = eal.load_asset(row["mesh"])
        v = unreal.GrassVariety()
        v.set_editor_property("grass_mesh", mesh)
        v.set_editor_property("grass_density", unreal.PerPlatformFloat(row["density_per_100m2"]))
        v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(0))
        v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(int(row["end_cull_m"] * 100)))
        v.set_editor_property("cast_dynamic_shadow", p["shadow"])
        if "scale" in row:
            # the sticks: the grass system's own size range (uniform) and turn, as gg_probe.varieties sets them
            fi = unreal.FloatInterval()
            fi.set_editor_property("min", row["scale"][0])
            fi.set_editor_property("max", row["scale"][1])
            v.set_editor_property("scaling", unreal.GrassScaling.UNIFORM)
            v.set_editor_property("scale_x", fi)
            v.set_editor_property("random_rotation", row["random_turn"])
        elif p["pull"]:
            if row["mesh"] not in overrides:
                overrides[row["mesh"]] = _pulled(ctx, mesh, p["pull"], ctx.folder("step_grass"))
            v.set_editor_property("override_materials", overrides[row["mesh"]])
        vs.append(v)
    made = {k: p[k] for k in ("variant", "root", "tiles", "sticks", "shadow", "pull")}
    return vs, [made], []
