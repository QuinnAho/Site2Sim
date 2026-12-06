"""the scatter graph's building blocks: a thin wrapper over a PCG graph, and the short node chains every
branch is made of. each chain takes plain numbers, so a branch file only works out which numbers.

nothing here reads build.json. every wire is checked against the node's own pin labels, so a renamed pin
fails the build with the labels it has.
"""

import json

import unreal


def tool(name, *args):
    """one of Epic's PCG toolset functions by its C++ name (python has no wrapper for them)."""
    return unreal.get_default_object(unreal.PCGToolset).call_method(name, args=args)


def selector(cls, text):
    """an attribute selector from its text, e.g. $Density or forest_floor. the helper library's setters
    hand back the base struct, so the derived one is filled from its own text form and read back."""
    s = cls()
    want = f"PCGBegin({text})PCGEnd"
    s.import_text(want)
    if s.export_text() != want:
        raise RuntimeError(f"a {cls.__name__} would not take {text!r}, it reads {s.export_text()}")
    return s


def pin_labels(pins):
    return [str(p.get_editor_property("properties").get_editor_property("label")) for p in pins]


class Graph:
    """a PCG graph and a count of the nodes made. python cannot reach a node's position, so the graph
    editor's auto arrange lays it out."""

    def __init__(self, graph):
        self.graph, self.made, self.params = graph, 0, {}

    def node(self, cls, **props):
        node, settings = self.graph.add_node_of_type(cls)
        if node is None:
            raise RuntimeError(f"could not add a {cls.__name__}")
        for k, v in props.items():
            settings.set_editor_property(k, v)
        self.made += 1
        return node

    def wire(self, a, b, a_pin="Out", b_pin="In"):
        outs, ins = pin_labels(a.output_pins), pin_labels(b.input_pins)
        if a_pin not in outs or b_pin not in ins:
            raise RuntimeError(f"no wire {a_pin} -> {b_pin}: {a.get_settings().get_class().get_name()} has "
                               f"{outs}, {b.get_settings().get_class().get_name()} has {ins}")
        self.graph.add_edge(a, a_pin, b, b_pin)

    def param(self, name):
        """one getter node per graph parameter, shared by every chain that reads it."""
        if name not in self.params:
            self.params[name] = self.node(unreal.PCGGenericUserParameterGetSettings, property_path=name)
        return self.params[name]


def set_params(graph, params, types):
    """the graph's parameters, with their defaults. types maps a name to a PCGMetadataTypes member."""
    defs = []
    for name, value in params.items():
        d = unreal.PCGParamDefinition()
        d.name = name
        d.type = types[name]
        d.description = f"site2sim scatter: {name}"
        d.default_value_json = json.dumps(value)
        defs.append(d)
    tool("SetGraphParams", graph, defs)


def landscape(g):
    """the landscape as data, with one weight attribute per paint layer, named after the layer."""
    return g.node(unreal.PCGGetLandscapeSettings)


def surface_points(g, land, rate, seed):
    """points over the landscape inside the volume, rate per m2."""
    s = g.node(unreal.PCGSurfaceSamplerSettings, points_per_squared_meter=rate, seed=seed)
    g.wire(land, s, b_pin="Surface")
    return s


def table_points(g, points):
    """points written straight onto a create points node, in world cm: (x, y, z, seed) each."""
    pts = []
    for x, y, z, seed in points:
        p = unreal.PCGPoint()
        p.transform = unreal.Transform(location=unreal.Vector(x, y, z))
        p.seed = int(seed)
        pts.append(p)
    return g.node(unreal.PCGCreatePointsSettings, points_to_create=pts,
                  coordinate_space=unreal.PCGCoordinateSpace.WORLD)


def copy_onto(g, cluster, targets):
    """the cluster copied onto every target point, keeping each target's seed in the copies."""
    c = g.node(unreal.PCGCopyPointsSettings)
    g.wire(cluster, c, b_pin="Source")
    g.wire(targets, c, b_pin="Target")
    return c


def project(g, pts, land):
    """drop points onto the landscape: its height, its slope and its paint weights."""
    params = unreal.PCGProjectionParams()
    params.set_editor_property("project_positions", True)
    params.set_editor_property("project_rotations", True)
    p = g.node(unreal.PCGProjectionSettings, projection_params=params)
    g.wire(pts, p)
    g.wire(land, p, b_pin="Projection Target")
    return p


def inside_volume(g, pts):
    c = g.node(unreal.PCGCullPointsOutsideActorBoundsSettings)
    g.wire(pts, c)
    return c


def weight_keep(g, pts, layers, lo, hi):
    """keep points where the highest weight of layers is in lo..hi. the weight goes in $Density first."""
    m = g.node(unreal.PCGMetadataMathsSettings, operation=unreal.PCGMetadataMathsOperation.MAX,
               input_source1=selector(unreal.PCGAttributePropertyInputSelector, layers[0]),
               input_source2=selector(unreal.PCGAttributePropertyInputSelector, layers[-1]),
               output_target=selector(unreal.PCGAttributePropertyOutputSelector, "$Density"))
    # a maths node runs only when every input pin has data, so the same points go in twice
    g.wire(pts, m, b_pin="InA")
    g.wire(pts, m, b_pin="InB")
    for extra in layers[1:-1]:
        m2 = g.node(unreal.PCGMetadataMathsSettings, operation=unreal.PCGMetadataMathsOperation.MAX,
                    input_source1=selector(unreal.PCGAttributePropertyInputSelector, "$Density"),
                    input_source2=selector(unreal.PCGAttributePropertyInputSelector, extra),
                    output_target=selector(unreal.PCGAttributePropertyOutputSelector, "$Density"))
        g.wire(m, m2, b_pin="InA")
        g.wire(m, m2, b_pin="InB")
        m = m2
    f = g.node(unreal.PCGDensityFilterSettings, lower_bound=lo, upper_bound=hi)
    g.wire(m, f)
    return f


def slope_keep(g, pts, floor):
    """keep points whose up axis faces the sky by at least floor (the cos of the steepest slope)."""
    n = g.node(unreal.PCGNormalToDensitySettings, normal=unreal.Vector(0, 0, 1), offset=0.0, strength=1.0)
    g.wire(pts, n)
    f = g.node(unreal.PCGDensityFilterSettings, lower_bound=floor, upper_bound=1.0)
    g.wire(n, f)
    return f


def thin(g, pts, param=None, keep=None, seed_param=None):
    """a random density in 0..1, then keep it under a graph parameter's value (or a fixed keep), so the
    parameter is the share kept. a point's density stops at 1, so a noise range past 1 keeps everything
    over it (measured on the patch, lane 2d)."""
    n = g.node(unreal.PCGAttributeNoiseSettings, noise_min=0.0, noise_max=1.0,
               input_source=selector(unreal.PCGAttributePropertyInputSelector, "$Density"),
               output_target=selector(unreal.PCGAttributePropertyOutputSelector, "$Density"))
    g.wire(pts, n)
    if seed_param:
        g.wire(g.param(seed_param), n, b_pin="Seed")
    f = g.node(unreal.PCGDensityFilterSettings, lower_bound=0.0, upper_bound=1.0 if keep is None else keep)
    g.wire(n, f)
    if param:
        g.wire(g.param(param), f, b_pin="UpperBound")
    return f


def place(g, pts, scale, sink_cm, seed_param=None):
    """upright with a random turn, a random size in the class's range, sunk by sink_cm."""
    t = g.node(unreal.PCGTransformPointsSettings,
               rotation_min=unreal.Rotator(0, 0, 0), rotation_max=unreal.Rotator(roll=0, pitch=0, yaw=360),
               absolute_rotation=True, scale_min=unreal.Vector(scale[0], scale[0], scale[0]),
               scale_max=unreal.Vector(scale[1], scale[1], scale[1]), uniform_scale=True,
               offset_min=unreal.Vector(0, 0, -sink_cm), offset_max=unreal.Vector(0, 0, -sink_cm),
               absolute_offset=True)
    g.wire(pts, t)
    if seed_param:
        g.wire(g.param(seed_param), t, b_pin="Seed")
    return t


def spawn(g, pts, meshes, cull, collision, tag):
    """a static mesh spawner picking evenly among meshes, each entry with the class's cull distances,
    collision and tag."""
    entries = []
    for m in meshes:
        d = unreal.PCGSoftISMComponentDescriptor()
        d.set_editor_property("static_mesh", m)
        d.set_editor_property("instance_start_cull_distance", cull[0])
        d.set_editor_property("instance_end_cull_distance", cull[1])
        d.set_editor_property("component_tags", [unreal.Name(tag)])
        if not collision:
            bi = d.get_editor_property("body_instance")
            bi.set_editor_property("collision_enabled", unreal.CollisionEnabled.NO_COLLISION)
            bi.set_editor_property("collision_profile_name", "NoCollision")
            d.set_editor_property("body_instance", bi)
        e = unreal.PCGMeshSelectorWeightedEntry()
        e.set_editor_property("descriptor", d)
        e.set_editor_property("weight", 1)
        entries.append(e)
    s = g.node(unreal.PCGStaticMeshSpawnerSettings)
    sel = s.get_settings().get_editor_property("mesh_selector_parameters")
    sel.set_editor_property("mesh_entries", entries)
    g.wire(pts, s)
    return s


def finish_class(g, pts, p):
    """the end every class shares: its paint weights, its slope, its knob, its place and its meshes."""
    kept = slope_keep(g, weight_keep(g, pts, p["layers"], *p["weight"]), p["slope_floor"])
    placed = place(g, thin(g, kept, param=p["param"], seed_param="Seed"), p["scale"],
                   p["sink_cm"], seed_param="Seed")
    return spawn(g, placed, p["meshes"], p["cull"], p["collision"], p["tag"])


def surface_class(g, land, p):
    """a class with its own surface sampler over the patch."""
    return finish_class(g, surface_points(g, land, p["rate"], p["seed"]), p)


def texture_data(g, texture, channel, centre, size):
    """a Get Texture Data node reading one channel of a cover map, placed absolutely so texel i's centre is
    on vertex i (centre and size from cover_rules.texture_transform), read bilinearly."""
    n = g.node(unreal.PCGTextureSamplerSettings)
    s = n.get_settings()
    s.set_editor_property("texture", texture)
    s.set_editor_property("use_absolute_transform", True)
    s.set_editor_property("transform", unreal.Transform(location=unreal.Vector(*centre),
                                                        rotation=unreal.Rotator(0, 0, 0),
                                                        scale=unreal.Vector(*size)))
    s.set_editor_property("color_channel", getattr(unreal.PCGTextureColorChannel, channel))
    s.set_editor_property("filter", unreal.PCGTextureFilter.BILINEAR)
    return n


def cover_points(g, land, texture, rate, seed, extent_cm):
    """points over the landscape at rate per m2 where the cover map is over 0, each point's density its
    cover. the map is the sampler's bounding shape. the points are small, so a rate over 1 per m2 holds."""
    s = g.node(unreal.PCGSurfaceSamplerSettings, points_per_squared_meter=rate, seed=seed,
               point_extents=unreal.Vector(extent_cm, extent_cm, extent_cm))
    g.wire(land, s, b_pin="Surface")
    g.wire(texture, s, a_pin=pin_labels(texture.output_pins)[0], b_pin="Bounding Shape")
    return s


def keep_by_cover(g, pts):
    """keep each point with a chance equal to its density: -1 to 0 of noise added, kept from 0.001."""
    n = g.node(unreal.PCGAttributeNoiseSettings, mode=unreal.PCGAttributeNoiseMode.ADD, noise_min=-1.0,
               noise_max=0.0, input_source=selector(unreal.PCGAttributePropertyInputSelector, "$Density"),
               output_target=selector(unreal.PCGAttributePropertyOutputSelector, "$Density"))
    g.wire(pts, n)
    g.wire(g.param("Seed"), n, b_pin="Seed")
    f = g.node(unreal.PCGDensityFilterSettings, lower_bound=0.001, upper_bound=1.0)
    g.wire(n, f)
    return f
