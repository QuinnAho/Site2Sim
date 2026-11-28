"""step: the ground material. each paint layer shows its installed surface at its real size, blended by
the paint weights, with height blending where layers meet (route A).

reads only build.json: each paint layer's surface names a scan id, a scan size and a projection. the
surface is found among the installed fab assets by that id, and a missing one fails the build with its
listing's link. a layer with no surface keeps its build.json colour. the maps only set where a layer is,
through the paint weights, and are never drawn on the ground.

route C, behind tuning.GROUND_DISPLACEMENT (off): the same height maps as nanite displacement on a nanite
landscape, centred on the measured surface. the save builds the nanite mesh.
"""

import unreal

from site2sim_build import ground_rules as R
from site2sim_build import tuning as T

NAME = "step_ground_material"
# the material is made fresh each run, so its folder goes on a clear
CLEAR_FOLDER = True
# the material outputs blended per layer, in the order the blend nodes are made
CHANNELS = ("base_colour", "normal", "roughness", "ao")
PROPERTY = {"base_colour": "MP_BASE_COLOR", "normal": "MP_NORMAL", "roughness": "MP_ROUGHNESS",
            "ao": "MP_AMBIENT_OCCLUSION", "displacement": "MP_DISPLACEMENT"}
SAMPLER = {"base_colour": "SAMPLERTYPE_COLOR", "normal": "SAMPLERTYPE_NORMAL", "orm": "SAMPLERTYPE_MASKS",
           "height": "SAMPLERTYPE_ALPHA"}


class Graph:
    """a thin wrapper over the material editing library that fails loudly on a connection that does not take."""

    def __init__(self, mat):
        self.mat, self.mel, self.y, self.made = mat, unreal.MaterialEditingLibrary, 0, 0

    def node(self, cls, x=-1600, **props):
        self.y += 40
        self.made += 1
        e = self.mel.create_material_expression(self.mat, cls, x, self.y)
        if e is None:
            raise RuntimeError(f"could not create a {cls.__name__}")
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def wire(self, src, out, dst, pin):
        if not self.mel.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"could not connect {src.get_class().get_name()}.{out or 'out'} to "
                               f"{dst.get_class().get_name()}.{pin or 'in'}, its inputs are "
                               f"{list(self.mel.get_material_expression_input_names(dst))}")

    def mask(self, src, out, rgb):
        m = self.node(unreal.MaterialExpressionComponentMask, r=rgb[0], g=rgb[1], b=rgb[2], a=False)
        self.wire(src, out, m, "")
        return m

    def mul(self, a, a_out, b=None, b_out="", const_b=None):
        m = self.node(unreal.MaterialExpressionMultiply)
        self.wire(a, a_out, m, "A")
        if b is None:
            m.set_editor_property("const_b", const_b)
        else:
            self.wire(b, b_out, m, "B")
        return m

    def add(self, a, b):
        m = self.node(unreal.MaterialExpressionAdd)
        self.wire(a, "", m, "A")
        self.wire(b, "", m, "B")
        return m

    def sample(self, path, kind, uv):
        tex = unreal.EditorAssetLibrary.load_asset(path)
        if tex is None:
            raise RuntimeError(f"could not load {path}")
        s = self.node(unreal.MaterialExpressionTextureSample, texture=tex,
                      sampler_type=getattr(unreal.MaterialSamplerType, SAMPLER[kind]),
                      sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        self.wire(uv, "", s, "UVs")
        return s


def top_layer(g, wp, surface, tex):
    """one projection straight down, tiled at the scan's real size. (node, output) per channel."""
    uv = g.mul(g.mask(wp, "", (True, True, False)), "", const_b=R.uv_per_cm(surface["scan_size_m"]))
    s = {k: g.sample(tex[k], k, uv) for k in ("base_colour", "normal", "orm", "height")}
    return {"base_colour": (s["base_colour"], "RGB"), "normal": (s["normal"], "RGB"),
            "roughness": (s["orm"], "G"), "ao": (s["orm"], "R"), "height": (s["height"], "R"),
            "displacement": (s["height"], "R")}


def world_axes_layer(g, wp, surface, tex):
    """three projections along the world axes, weighted by the ground's normal, so a wall does not
    stretch. the normal map is the top projection's, faded to flat as the ground turns to a wall."""
    k = R.uv_per_cm(surface["scan_size_m"])
    n = g.node(unreal.MaterialExpressionVertexNormalWS)
    ab = g.node(unreal.MaterialExpressionAbs)
    g.wire(n, "", ab, "")
    pw = g.node(unreal.MaterialExpressionPower, const_exponent=T.WORLD_AXES_SHARPNESS)
    g.wire(ab, "", pw, "Base")
    total = g.node(unreal.MaterialExpressionDotProduct)
    one = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(1, 1, 1, 1))
    g.wire(pw, "", total, "A")
    g.wire(one, "", total, "B")
    w = g.node(unreal.MaterialExpressionDivide)
    g.wire(pw, "", w, "A")
    g.wire(total, "", w, "B")
    sums = {}
    for _name, pos_mask, n_mask in R.world_axes_planes():
        uv = g.mul(g.mask(wp, "", pos_mask), "", const_b=k)
        wi = g.mask(w, "", n_mask)
        for key, out in (("base_colour", "RGB"), ("orm", "RGB"), ("height", "R")):
            part = g.mul(g.sample(tex[key], key, uv), out, wi, "")
            sums[key] = part if key not in sums else g.add(sums[key], part)
        if n_mask == (False, False, True):
            w_top = wi
            n_top = g.sample(tex["normal"], "normal", uv)
    flat = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 1, 1))
    nrm = g.node(unreal.MaterialExpressionLinearInterpolate)
    g.wire(flat, "", nrm, "A")
    g.wire(n_top, "RGB", nrm, "B")
    g.wire(w_top, "", nrm, "Alpha")
    return {"base_colour": (sums["base_colour"], ""), "normal": (nrm, ""),
            "roughness": (g.mask(sums["orm"], "", (False, True, False)), ""),
            "ao": (g.mask(sums["orm"], "", (True, False, False)), ""), "height": (sums["height"], ""),
            "displacement": (sums["height"], "")}


def colour_layer(g, rgb):
    c = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*rgb, 1.0))
    flat = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 1, 1))
    rough = g.node(unreal.MaterialExpressionConstant, r=T.NO_SURFACE_ROUGHNESS)
    ao = g.node(unreal.MaterialExpressionConstant, r=1.0)
    # a layer with no height map sits on the measured surface: the centre of the displacement
    still = g.node(unreal.MaterialExpressionConstant, r=T.DISPLACEMENT_CENTER)
    return {"base_colour": (c, ""), "normal": (flat, ""), "roughness": (rough, ""), "ao": (ao, ""),
            "displacement": (still, "")}


def installed_finder():
    assets = [str(a) for a in unreal.EditorAssetLibrary.list_assets(T.FAB_SURFACES_ROOT, True, False)]

    def find(surface):
        return R.texture_paths(surface["scan_id"], assets, T.FAB_SURFACES_ROOT, T.SURFACE_TIER,
                               T.SURFACE_TIER_DIR, T.SURFACE_TEXTURE_SIZE, T.SURFACE_TEXTURES)
    return find, len(assets)


def run(ctx):
    layers = ctx.build.get("paint_layers", [])
    if not layers or not any("surface" in p for p in layers):
        raise RuntimeError("build.json gives no surface per paint layer, process the package again (schema 0.4.0)")
    find, n_assets = installed_finder()
    ctx.out["fab_assets_seen"] = n_assets
    try:
        plan = R.plan_layers(layers, find)
    except LookupError as e:
        lines = [R.missing_message(p["name"], p["surface"], T.SURFACE_TIER, T.SURFACE_TEXTURE_SIZE)
                 for p in e.args[0]]
        ctx.out["missing_surfaces"] = lines
        raise RuntimeError("; ".join(lines)) from None
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    found = les.get_landscapes()
    if not found:
        raise RuntimeError("no landscape in the level, run step_terrain first")
    mel = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = ctx.timed("create_material", tools.create_asset, T.GROUND_MATERIAL_NAME, ctx.folder(NAME),
                    unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("could not create the ground material")
    g = Graph(mat)
    wp = g.node(unreal.MaterialExpressionWorldPosition)
    # route C adds the blended height maps as nanite displacement, centred on the measured surface
    channels = CHANNELS + (("displacement",) if T.GROUND_DISPLACEMENT else ())
    blends = {c: g.node(unreal.MaterialExpressionLandscapeLayerBlend, x=-400) for c in channels}
    height_blend = T.GROUND_HEIGHT_BLEND
    made, inputs = [], {c: [] for c in channels}
    for step in plan:
        kind, name = step[0], step[1]
        if kind == "surface":
            surface, tex = step[2], step[3]
            build = world_axes_layer if surface["projection"] == "world_axes" else top_layer
            outs = build(g, wp, surface, tex)
            made.append({"layer": name, "scan_id": surface["scan_id"], "projection": surface["projection"],
                         "size_m": surface["scan_size_m"], "textures": sorted(tex.values())})
        else:
            outs = colour_layer(g, step[2])
            made.append({"layer": name, "colour": [round(v, 4) for v in step[2]]})
        ht = height_blend and "height" in outs
        for c in channels:
            li = unreal.LayerBlendInput()
            li.set_editor_property("layer_name", name)
            li.set_editor_property("blend_type", unreal.LandscapeLayerBlendType.LB_HEIGHT_BLEND if ht
                                   else unreal.LandscapeLayerBlendType.LB_WEIGHT_BLEND)
            inputs[c].append((li, outs[c], outs.get("height") if ht else None))
    for c in channels:
        blends[c].set_editor_property("layers", [li for li, _, _ in inputs[c]])
    ctx.out["blend_pins"] = [str(n) for n in mel.get_material_expression_input_names(blends["base_colour"])]
    for c in channels:
        for li, (src, out), h in inputs[c]:
            name = str(li.get_editor_property("layer_name"))
            g.wire(src, out, blends[c], f"Layer {name}")
            if h is not None:
                g.wire(h[0], h[1], blends[c], f"Height {name}")
        if not mel.connect_material_property(blends[c], "", getattr(unreal.MaterialProperty, PROPERTY[c])):
            raise RuntimeError(f"could not connect the {c} blend to {PROPERTY[c]}")
    ctx.out["ground_nodes"] = g.made
    if T.GROUND_DISPLACEMENT:
        mat.set_editor_property("enable_tessellation", True)
        # displacement runs in the landscape's local space, so the actor's z scale multiplies it (lane 2b
        # measured about 1 m of relief from a magnitude of 4). divide it out to keep the scan's centimetres
        magnitude = T.DISPLACEMENT_MAGNITUDE_CM / ctx.build["scale_cm"]["z"]
        mat.set_editor_property("displacement_scaling", unreal.DisplacementScaling(
            magnitude=magnitude, center=T.DISPLACEMENT_CENTER))
        ctx.out["displacement_magnitude_local"] = magnitude
    errors = ctx.timed("recompile_material", mel.recompile_material, mat)
    ctx.out["material_errors"] = [str(e) for e in errors]
    if errors:
        raise RuntimeError(f"the ground material does not compile: {ctx.out['material_errors'][:3]}")
    # no statistics here: outside a landscape every layer compiles to nothing (no weightmap), so the
    # counts that mean something are the landscape's own per-component instances, read back by the check
    ctx.out["save_material"] = unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    for ls in found:
        ctx.timed("set_landscape_material", ls.set_editor_property, "landscape_material", mat)
        # the save builds the nanite mesh. off again when the switch is off, so the switch restores the old level
        ctx.timed("set_enable_nanite", ls.set_editor_property, "enable_nanite", T.GROUND_DISPLACEMENT)
    ctx.out["displacement"] = T.GROUND_DISPLACEMENT
    ctx.out["ground_material"] = mat.get_path_name()
    ctx.out["ground_layers"] = made
