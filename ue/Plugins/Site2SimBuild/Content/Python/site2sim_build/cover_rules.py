"""pure rules for the cover maps' engine half (lane gp step 3 part 2): no unreal import, tested in the gate.

build.json's ground_cover block names one cover map channel per plant group and the class rows that grow in
it. the grass step and the plant branch only gather inputs, call these, and make nodes. a map holds the
paint bound already (D-022), so nothing here multiplies by a paint layer: the engine reads the channel alone.
"""

from site2sim_build import scatter_rules as R

GRASS_ROUTE = "grass_type"
PCG_ROUTE = "pcg"
STATIC = "static"
MEGAPLANT = "megaplant"
CHANNELS = {"r": "R", "g": "G", "b": "B", "a": "A"}
PCG_CHANNELS = {"r": "RED", "g": "GREEN", "b": "BLUE", "a": "ALPHA"}


def texture_name(file):
    """the cover image's texture asset name: unreal/cover_0.png is T_s2s_cover_0."""
    return "T_s2s_" + file.rsplit("/", 1)[-1].rsplit(".", 1)[0]


def enabled(gc, group, kind=STATIC):
    return [c for c in gc["classes"] if c["group"] == group and c["enabled"] and c["kind"] == kind]


def groups(gc, route, kind=STATIC):
    """[(group row, [enabled class rows of kind])] for a route, in build.json's order. a group with no
    enabled class of that kind is left out."""
    out = []
    for g in gc["groups"]:
        if g["route"] != route:
            continue
        rows = enabled(gc, g["group"], kind)
        if rows:
            out.append((g, rows))
    return out


def megaplants(gc):
    """the enabled skinned rows, whatever their group's route (the pack ships no static meshes)."""
    return [c for c in gc["classes"] if c["enabled"] and c["kind"] == MEGAPLANT]


def grass_groups_wanted(groups, leaf_litter_on, leaf_litter_group):
    """the grass_type groups a build draws: tuning's list, plus the leaf litter experiment when its switch is
    on."""
    return tuple(groups) + ((leaf_litter_group,) if leaf_litter_on else ())


def grass_plan(gc, wanted, optional=()):
    """([(group row, [enabled static class rows])], megaplants skipped) for the groups the grass step draws.
    a named group is drawn whatever its route in the package, and its static rows whatever their branch: the
    grass system takes static meshes only, so the enabled megaplant rows of a named group are skipped and
    counted. a name the package lacks raises with the known names, except those in optional (the defaults,
    which a package may lack and then draws nothing for). a group with no enabled static row is left out.
    the order is build.json's."""
    known = [g["group"] for g in gc["groups"]]
    bad = [n for n in wanted if n not in known and n not in optional]
    if bad:
        raise ValueError(f"no ground cover group {', '.join(bad)} in the package, known {', '.join(known)}")
    plan, skipped = [], 0
    for g in gc["groups"]:
        if g["group"] not in wanted:
            continue
        skipped += len(enabled(gc, g["group"], MEGAPLANT))
        rows = enabled(gc, g["group"])
        if rows:
            plan.append((g, rows))
    return plan, skipped


def plant_groups(gc, wanted, grass_on):
    """[(group row, rows)] the plant branch stores: the pcg groups, less any the grass step draws (when it is
    on and names them), so nothing is drawn twice."""
    drawn = set(wanted) if grass_on else set()
    return [(g, rows) for g, rows in groups(gc, PCG_ROUTE) if g["group"] not in drawn]


GRASS_SOURCES = ("scans", "leaf_tile")


def grass_source(group, leaf_litter_group, leaf_litter_source):
    """where a grass group's varieties come from (grass_source_<name>.py): the leaf litter group's is a
    tuning pick, every other group's is the scans. an unknown pick fails, so a typo never builds the scans."""
    if leaf_litter_source not in GRASS_SOURCES:
        raise ValueError(f"no grass source {leaf_litter_source!r}, have {GRASS_SOURCES}")
    return leaf_litter_source if group == leaf_litter_group else "scans"


def files_used(group_rows):
    """the cover images the groups read, each once, in order."""
    out = []
    for g, _ in group_rows:
        if g["file"] not in out:
            out.append(g["file"])
    return out


def layer_coords(vertices):
    """LayerCoords' mapping scale and pan that put texel i's centre on vertex i: u = (x + 0.5) / n."""
    return float(vertices), 0.5 / vertices


def variety(c, n_meshes, params, numbers):
    """one grass variety per mesh of a class: its density split over its meshes in the engine's unit (per
    10 x 10 m), scaled by its knob, the cull distances scaled by CullScale, and the engine-side numbers."""
    knob = params.get(c["density_param"], 1.0)
    return {"class": c["class"], "density_per_100m2": c["density_per_m2"] * 100.0 * knob / n_meshes,
            "cull_cm": R.cull_cm(c["cull_m"], params.get("CullScale", 1.0)), "scale": tuple(c["scale"]),
            "wpo_disable_cm": int(numbers["wpo_disable_cm"]), "dynamic_shadow": bool(numbers["dynamic_shadow"])}


def texture_transform(build, z_cm):
    """where PCG's texture data goes so texel i's centre sits on vertex i: Get Texture Data spans -1 to 1,
    so it is n quads wide, centred on the grid's middle. absolute, row 0 at the low y edge."""
    n = build["landscape"]["vertices"]
    sx, sy = build["scale_cm"]["x"], build["scale_cm"]["y"]
    loc = build["location_cm"]
    centre = (loc["x"] + (n - 1) * sx / 2.0, loc["y"] + (n - 1) * sy / 2.0, z_cm)
    return centre, (n * sx / 2.0, n * sy / 2.0, 1.0)


def plant_plan(c, group, params, meshes, mesh_height_cm, numbers):
    """everything a plant class's nodes need: the group's map and channel, the rate (the row's density at
    cover 1 times its knob, baked), its seed, size, sink, cull distances, collision and tag. the map already
    holds the paint bound, the slope and the light, so no weight or slope filter follows."""
    knob = params.get(c["density_param"], 1.0)
    return {"class": c["class"], "group": group["group"], "file": group["file"],
            "channel": PCG_CHANNELS[group["channel"]], "rate": c["density_per_m2"] * knob,
            "seed": R.class_seed(c["class"], numbers["sampler_seed"]), "scale": tuple(c["scale"]),
            "sink_cm": c["sink_cm"], "meshes": list(meshes),
            "cull": R.cull_cm(c["cull_m"], params.get("CullScale", 1.0)),
            "collision": R.wants_collision(mesh_height_cm, c["scale"][1], numbers["collision_min_cm"]),
            "tag": R.class_tag(c["class"])}


def stored_classes(gc):
    """the class rows the plant branch stores: enabled static rows of pcg groups."""
    return [c for _, rows in groups(gc, PCG_ROUTE) for c in rows]
