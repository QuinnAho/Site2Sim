"""step: the ground material. each paint layer shows its installed surface at its real size, blended by
the paint weights, with height blending where layers meet (route A).

reads only build.json: each paint layer's surface names a scan id, a scan size and a projection. the
surface is found among the installed fab assets by that id, and a missing one fails the build with its
listing's link. a layer with no surface keeps its build.json colour. the maps only set where a layer is,
through the paint weights, and are never drawn on the ground.

route C, behind tuning.GROUND_DISPLACEMENT (off): the same height maps as nanite displacement on a nanite
landscape, centred on the measured surface. the save builds the nanite mesh.
"""

import os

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
# lane gp step 2's parts, recorded per build so a frame set says which were on
SWITCHES = ("GROUND_MACRO", "GROUND_DISTANCE_BLEND", "GROUND_HEIGHT_CONTRAST", "GROUND_NOISY_BAND",
            "GROUND_ANTI_TILE", "GROUND_PARALLAX", "GROUND_RENORMALISE", "GROUND_WET", "GROUND_MOSS",
            "GROUND_ALBEDO_CALIBRATE", "GROUND_LAYER_CALIBRATE")


def load(path):
    # the editor asset library keeps to the project's own content, the engine's noise needs the plain loader
    tex = unreal.EditorAssetLibrary.load_asset(path) if path.startswith("/Game/") else unreal.load_asset(path)
    if tex is None:
        raise RuntimeError(f"could not load {path}")
    return tex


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

    def sample(self, path, kind, uv, derivatives=None, sampler=None):
        """a texture read on the shared wrap sampler. derivatives (ddx, ddy) set the mip from another uv,
        so an offset uv does not seam. sampler names the type when kind is not a surface texture."""
        tex = load(path)
        s = self.node(unreal.MaterialExpressionTextureSample, texture=tex,
                      sampler_type=getattr(unreal.MaterialSamplerType, sampler or SAMPLER[kind]),
                      sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if derivatives is not None:
            s.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_DERIVATIVE)
        self.wire(uv, "", s, "UVs")
        if derivatives is not None:
            self.wire(derivatives[0], "", s, "DDX(UVs)")
            self.wire(derivatives[1], "", s, "DDY(UVs)")
        return s

    def op(self, cls, a, a_out="", b=None, b_out="", **props):
        """a two-input node, B either wired or left to its constant in props."""
        m = self.node(cls, **props)
        self.wire(a, a_out, m, "A")
        if b is not None:
            self.wire(b, b_out, m, "B")
        return m

    def one(self, cls, src, out="", pin="", **props):
        """a one-input node such as saturate, frac or floor."""
        m = self.node(cls, **props)
        self.wire(src, out, m, pin)
        return m

    def lerp(self, a, a_out, b, b_out, alpha, alpha_out=""):
        m = self.node(unreal.MaterialExpressionLinearInterpolate)
        self.wire(a, a_out, m, "A")
        self.wire(b, b_out, m, "B")
        self.wire(alpha, alpha_out, m, "Alpha")
        return m

    def range(self, alpha, alpha_out, lo_hi):
        """lerp(lo, hi, alpha) with constant ends, ground_rules.range_factor."""
        m = self.node(unreal.MaterialExpressionLinearInterpolate, const_a=lo_hi[0], const_b=lo_hi[1])
        self.wire(alpha, alpha_out, m, "Alpha")
        return m


def sampler_for(tex):
    c = tex.get_editor_property("compression_settings")
    return R.sampler_kind(getattr(c, "name", str(c)), bool(tex.get_editor_property("srgb")))


class Noise:
    """the engine's tiling noise, read once per tile size, uv and mip on the shared sampler, at a fixed
    mip so it is smooth, and stretched to about 0..1 by its measured mean and spread at that mip
    (ground_rules.noise_terms). the texture is a stain pattern, so a high mip is what makes it a noise."""

    def __init__(self, g, wp):
        self.g, self.wp, self.made, self.kind = g, wp, {}, None
        self.samples = 0

    def at(self, tile_m, channel, mip, uv=None):
        """the noise tiled every tile_m metres of ground, or every tile_m tiles of a given uv. (node, "")."""
        if self.kind is None:
            self.kind = sampler_for(load(T.NOISE_TEXTURE))
        key = (tile_m, None if uv is None else uv.get_name(), mip, channel)
        if key not in self.made:
            g = self.g
            if uv is None:
                uv = g.mul(g.mask(self.wp, "", (True, True, False)), "", const_b=R.uv_per_cm(tile_m))
            else:
                uv = g.mul(uv, "", const_b=1.0 / tile_m)
            s = g.sample(T.NOISE_TEXTURE, None, uv, sampler=self.kind)
            s.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL)
            s.set_editor_property("const_mip_value", mip)
            mul, add = R.noise_terms(*T.NOISE_STATS[mip], T.NOISE_SPREAD_SIGMA)
            n = g.op(unreal.MaterialExpressionAdd, g.mul(s, channel, const_b=mul), const_b=add)
            self.made[key] = g.one(unreal.MaterialExpressionSaturate, n)
            self.samples += 1
        return self.made[key], ""


def parallax(g, uv, tex, surface, derivatives=None):
    """the uv moved toward the camera by the scan's own height (the engine's BumpOffset), so the litter
    and the stones show depth at a slant. the ratio is the scan's relief over its size
    (ground_rules.parallax_ratio). a shading trick only: no vertex and no collision moves."""
    h = g.sample(tex["height"], "height", uv, derivatives)
    b = g.node(unreal.MaterialExpressionBumpOffset, height_ratio=R.parallax_ratio(
        T.PARALLAX_RELIEF_CM, surface["scan_size_m"]), reference_plane=T.PARALLAX_REFERENCE)
    g.wire(uv, "", b, "Coordinate")
    g.wire(h, "R", b, "Height")
    return b


def anti_tiled(g, uv, tex, noise, surface, bump):
    """two reads of each texture at offsets that change by a noise index, blended across each step
    (ground_rules.anti_tile_offset). the mip comes from the plain uv's derivatives. with bump, each copy
    gets its own parallax from its own height. (node, output) per key."""
    n, ch = noise.at(T.ANTI_TILE_NOISE_TILES, T.ANTI_TILE_CHANNEL, T.ANTI_TILE_MIP, uv)
    k = g.mul(n, ch, const_b=T.ANTI_TILE_STEPS)
    i = g.one(unreal.MaterialExpressionFloor, k)
    f = g.one(unreal.MaterialExpressionFrac, k)
    b = g.node(unreal.MaterialExpressionSmoothStep, const_min=T.ANTI_TILE_BLEND[0], const_max=T.ANTI_TILE_BLEND[1])
    g.wire(f, "", b, "Value")
    d = (g.one(unreal.MaterialExpressionDDX, uv), g.one(unreal.MaterialExpressionDDY, uv))
    # (sin 3i, sin 7i): a sine node reads sin(2 pi x / period), so a period of 2 pi gives sin(x)
    seven_three = g.node(unreal.MaterialExpressionConstant2Vector, r=3.0, g=7.0)
    uvs = []
    for step in (i, g.op(unreal.MaterialExpressionAdd, i, const_b=1.0)):
        ii = g.op(unreal.MaterialExpressionAppendVector, step, "", step, "")
        off = g.one(unreal.MaterialExpressionSine, g.op(unreal.MaterialExpressionMultiply, ii, "", seven_three, ""),
                    period=2.0 * 3.141592653589793)
        moved = g.op(unreal.MaterialExpressionAdd, uv, "", off, "")
        uvs.append(parallax(g, moved, tex, surface, d) if bump else moved)
    outs = {}
    for key, pin in (("base_colour", "RGB"), ("normal", "RGB"), ("orm", "RGB"), ("height", "R")):
        a, c = (g.sample(tex[key], key, u, d) for u in uvs)
        outs[key] = g.lerp(a, pin, c, pin, b)
    return outs


def top_layer(g, wp, surface, tex, noise=None, fade=None, bump=False):
    """one projection straight down, tiled at the scan's real size. with noise, the repeat is hidden by
    anti_tiled. with fade, the base colour mixes in its own texture DISTANCE_TILE_SCALE times larger far
    from the camera. with bump, parallax from the scan's height. (node, output) per channel."""
    uv = g.mul(g.mask(wp, "", (True, True, False)), "", const_b=R.uv_per_cm(surface["scan_size_m"]))
    if noise is not None:
        s = anti_tiled(g, uv, tex, noise, surface, bump)
        outs = {"base_colour": (s["base_colour"], ""), "normal": (s["normal"], ""),
                "roughness": (g.mask(s["orm"], "", (False, True, False)), ""),
                "ao": (g.mask(s["orm"], "", (True, False, False)), ""), "height": (s["height"], ""),
                "displacement": (s["height"], "")}
    else:
        near = parallax(g, uv, tex, surface) if bump else uv
        s = {k: g.sample(tex[k], k, near) for k in ("base_colour", "normal", "orm", "height")}
        outs = {"base_colour": (s["base_colour"], "RGB"), "normal": (s["normal"], "RGB"),
                "roughness": (s["orm"], "G"), "ao": (s["orm"], "R"), "height": (s["height"], "R"),
                "displacement": (s["height"], "R")}
    if fade is not None:
        far = g.sample(tex["base_colour"], "base_colour", g.mul(uv, "", const_b=1.0 / T.DISTANCE_TILE_SCALE))
        near = outs["base_colour"]
        mix = g.mul(fade, "", const_b=T.DISTANCE_MIX)
        outs["base_colour"] = (g.lerp(near[0], near[1], far, "RGB", mix), "")
    return outs


def camera_fade(g, wp):
    """0 near the camera, 1 past the fade, ground_rules.distance_fade."""
    cam = g.node(unreal.MaterialExpressionCameraPositionWS)
    d = g.op(unreal.MaterialExpressionDistance, wp, "", cam, "")
    start, end = (m * R.CM_PER_M for m in T.DISTANCE_FADE_M)
    ramp = g.mul(g.op(unreal.MaterialExpressionSubtract, d, const_b=start), "", const_b=1.0 / (end - start))
    return g.one(unreal.MaterialExpressionSaturate, ramp)


def layer_weight(g, name, cache):
    if name not in cache:
        cache[name] = g.node(unreal.MaterialExpressionLandscapeLayerSample, parameter_name=name, preview_weight=0.0)
    return cache[name]


def blend_alpha(g, w, h):
    """a layer's share as the layer blend works it out: saturate(2 w - 1 + h) for a height blended layer,
    w for a weight blended one (ground_rules.height_blend_alpha, without the 0.0001 floor)."""
    if h is None:
        return w
    a = g.op(unreal.MaterialExpressionAdd, g.op(unreal.MaterialExpressionSubtract, g.mul(w, "", const_b=2.0),
                                                 const_b=1.0), "", h[0], h[1])
    return g.one(unreal.MaterialExpressionSaturate, a)


def renormalised(g, out, alphas):
    """the blend divided by the shares' sum where that sum is under 1. the engine divides by max(sum, 1)
    only, so where every layer's adjusted share is low at once (both heights low in a contrasty band) the
    ground went black (Epic's black spots). dividing again by clamp(sum, floor, 1) makes it blend / sum
    everywhere (ground_rules.renormalised_alpha). it rescales the mix, never a weight's place."""
    total = alphas[0]
    for a in alphas[1:]:
        total = g.op(unreal.MaterialExpressionAdd, total, "", a, "")
    clamp = g.node(unreal.MaterialExpressionClamp, min_default=T.RENORMALISE_FLOOR, max_default=1.0)
    g.wire(total, "", clamp, "")
    return g.op(unreal.MaterialExpressionDivide, out[0], out[1], clamp, "")


def shaped_height(g, name, height, noise, weights):
    """the height a layer blends by: CheapContrast, then the noisy band shaped by w (1 - w), which adds
    nothing where the layer's weight is 0 or 1 (ground_rules.contrast and band_height_offset)."""
    h = height
    if T.GROUND_HEIGHT_CONTRAST:
        c = g.node(unreal.MaterialExpressionLinearInterpolate, const_a=-T.HEIGHT_CONTRAST,
                   const_b=1.0 + T.HEIGHT_CONTRAST)
        g.wire(h[0], h[1], c, "Alpha")
        h = (g.one(unreal.MaterialExpressionSaturate, c), "")
    bias = T.HEIGHT_BIAS.get(name, 0.0)
    if bias:
        # a hard surface sits over the litter round it: saturate(h + bias) is still a height in 0..1, so a
        # layer at weight 0 still gets no ground (ground_rules.biased)
        h = (g.one(unreal.MaterialExpressionSaturate, g.op(unreal.MaterialExpressionAdd, h[0], h[1],
                                                             const_b=bias)), "")
    if T.GROUND_NOISY_BAND:
        w = layer_weight(g, name, weights)
        ww = g.op(unreal.MaterialExpressionMultiply, w, "", g.one(unreal.MaterialExpressionOneMinus, w), "")
        n, ch = noise.at(T.BAND_TILE_M, T.BAND_CHANNEL, T.BAND_MIP)
        centred = g.op(unreal.MaterialExpressionSubtract, n, ch, const_b=0.5)
        band = g.mul(g.op(unreal.MaterialExpressionMultiply, centred, "", ww, ""), "", const_b=8.0 * T.BAND_K)
        h = (g.op(unreal.MaterialExpressionAdd, h[0], h[1], band, ""), "")
    return h


def macro_variation(g, noise, colour, rough):
    """base colour and roughness times lerp(lo, hi, n), n the mean of two noise tiles. values only, after
    the layer blend, so no weight moves."""
    tiles = zip(T.MACRO_TILES_M, T.MACRO_CHANNELS, T.MACRO_MIPS, strict=True)
    reads = [noise.at(m, ch, mip) for m, ch, mip in tiles]
    n = reads[0][0]
    for r in reads[1:]:
        n = g.op(unreal.MaterialExpressionAdd, n, "", r[0], r[1])
    n = g.mul(n, "", const_b=1.0 / len(reads))
    fc, fr = g.range(n, "", T.MACRO_COLOUR_RANGE), g.range(n, "", T.MACRO_ROUGHNESS_RANGE)
    colour = (g.op(unreal.MaterialExpressionMultiply, colour[0], colour[1], fc, ""), "")
    rough = (g.op(unreal.MaterialExpressionMultiply, rough[0], rough[1], fr, ""), "")
    # hue: a third noise moves the colour between two tints, drier and warmer one way, cooler the other
    h, hc = noise.at(T.MACRO_HUE_TILE_M, T.MACRO_HUE_CHANNEL, T.MACRO_HUE_MIP)
    warm, cool = (g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*t, 1.0))
                  for t in T.MACRO_HUE_TINTS)
    tint = g.lerp(warm, "", cool, "", h, hc)
    colour = (g.op(unreal.MaterialExpressionMultiply, colour[0], colour[1], tint, ""), "")
    return colour, rough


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


def tinted(g, colour, rgb):
    """a layer's base colour times a constant linear colour."""
    c = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*rgb, 1.0))
    return (g.op(unreal.MaterialExpressionMultiply, colour[0], colour[1], c, ""), "")


def calibrated(g, colour, steps):
    """the layer's colour through layer_calibration's steps, the same order as ground_rules.calibrate_colour."""
    if steps["saturation"] is not None:
        d = g.node(unreal.MaterialExpressionDesaturation,
                   luminance_factors=unreal.LinearColor(0.2126729, 0.7151522, 0.0721750, 0.0))
        g.wire(colour[0], colour[1], d, "")
        g.wire(g.node(unreal.MaterialExpressionConstant, r=1.0 - steps["saturation"]), "", d, "Fraction")
        colour = (d, "")
    if steps["contrast"] is not None:
        mean, k = steps["contrast"]
        pivot = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*mean, 1.0))
        colour = (g.lerp(pivot, "", colour[0], colour[1], g.node(unreal.MaterialExpressionConstant, r=k)), "")
    if steps["brightness"] is not None:
        colour = tinted(g, colour, (steps["brightness"],) * 3)
    return colour


def mossy(g, colour, noise):
    """the moss tint on one layer, where the ground is steeper than MOSS_SLOPE_DEG's start, in noise
    patches: lerp(colour, colour * tint, slope mask * patch * cover). the slope from the vertex normal's
    up part (ground_rules.slope_mask_terms)."""
    a, b = R.slope_mask_terms(*T.MOSS_SLOPE_DEG)
    nz = g.mask(g.node(unreal.MaterialExpressionVertexNormalWS), "", (False, False, True))
    slope = g.one(unreal.MaterialExpressionSaturate,
                  g.op(unreal.MaterialExpressionAdd, g.mul(nz, "", const_b=a), const_b=b))
    patch, ch = noise.at(T.MOSS_TILE_M, T.MOSS_CHANNEL, T.MOSS_MIP)
    amount = g.mul(g.op(unreal.MaterialExpressionMultiply, slope, "", patch, ch), "", const_b=T.MOSS_COVER)
    green = tinted(g, colour, T.MOSS_TINT)
    return (g.lerp(colour[0], colour[1], green[0], green[1], amount), "")


def import_wet(ctx):
    """build.json's wet score as a linear grey texture beside the material. a package without one fails."""
    wet = ctx.build.get("wet")
    if not wet:
        raise RuntimeError("build.json names no wet texture, process the package again (schema 0.8.0)")
    path = ctx.file(wet["file"])
    if not os.path.isfile(path):
        raise RuntimeError(f"the package has no {wet['file']}, process it again")
    task = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", ctx.folder(NAME)),
                 ("destination_name", T.WET_TEXTURE_NAME), ("automated", True), ("replace_existing", True),
                 ("save", False)):
        task.set_editor_property(k, v)
    ctx.timed("import_wet", unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks, [task])
    done = list(task.get_editor_property("imported_object_paths") or [])
    tex = unreal.EditorAssetLibrary.load_asset(done[0]) if done else None
    if tex is None:
        raise RuntimeError(f"could not import {wet['file']}")
    # a score, not a colour: linear, one channel, no virtual texture so the shared sampler reads it
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    tex.set_editor_property("virtual_texture_streaming", False)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    size = (tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
    if list(size) != [wet["width"], wet["height"]]:
        raise RuntimeError(f"the wet texture came in at {size}, build.json says {wet['width']} x {wet['height']}")
    ctx.out["wet_texture"] = {"path": tex.get_path_name(), "size": list(size)}
    return tex


def wet_values(g, ctx, wp, tex, porosity, colour, rough):
    """Lagarde's wet surface on the blended colour and roughness (ground_rules.wet_factors), the score
    read at each vertex's own pixel (ground_rules.vertex_uv)."""
    (mx, ax), (my, ay) = R.vertex_uv(ctx.build["location_cm"], ctx.build["scale_cm"],
                                     (ctx.build["wet"]["width"], ctx.build["wet"]["height"]))
    mul = g.node(unreal.MaterialExpressionConstant2Vector, r=mx, g=my)
    add = g.node(unreal.MaterialExpressionConstant2Vector, r=ax, g=ay)
    uv = g.op(unreal.MaterialExpressionAdd,
              g.op(unreal.MaterialExpressionMultiply, g.mask(wp, "", (True, True, False)), "", mul, ""), "", add, "")
    s = g.sample(tex.get_path_name(), None, uv, sampler=sampler_for(tex))
    # ground_rules.wet_level: saturate((wet - dry) / (1 - dry)) * max
    ramp = g.op(unreal.MaterialExpressionSubtract, s, "R", const_b=T.WET_DRY_BELOW)
    ramp = g.one(unreal.MaterialExpressionSaturate, g.mul(ramp, "", const_b=1.0 / (1.0 - T.WET_DRY_BELOW)))
    level = g.mul(ramp, "", const_b=T.WET_LEVEL_MAX)
    factor = g.node(unreal.MaterialExpressionLinearInterpolate, const_a=1.0, const_b=T.WET_DARKEST)
    g.wire(porosity, "", factor, "Alpha")
    albedo = g.node(unreal.MaterialExpressionLinearInterpolate, const_a=1.0)
    g.wire(factor, "", albedo, "B")
    g.wire(level, "", albedo, "Alpha")
    smooth = g.node(unreal.MaterialExpressionLinearInterpolate, const_a=1.0)
    g.wire(factor, "", smooth, "B")
    g.wire(g.mul(level, "", const_b=0.5), "", smooth, "Alpha")
    colour = (g.op(unreal.MaterialExpressionMultiply, colour[0], colour[1], albedo, ""), "")
    rough = (g.op(unreal.MaterialExpressionMultiply, rough[0], rough[1], smooth, ""), "")
    return colour, rough


def porosity_blend(g, names):
    """each layer's porosity as a constant, weight blended like the layers themselves."""
    b = g.node(unreal.MaterialExpressionLandscapeLayerBlend, x=-400)
    layers = []
    for name in names:
        li = unreal.LayerBlendInput()
        li.set_editor_property("layer_name", name)
        li.set_editor_property("blend_type", unreal.LandscapeLayerBlendType.LB_WEIGHT_BLEND)
        layers.append(li)
    b.set_editor_property("layers", layers)
    for name in names:
        c = g.node(unreal.MaterialExpressionConstant,
                   r=R.porosity(name, T.WET_POROSITY, T.WET_POROSITY_DEFAULT))
        g.wire(c, "", b, f"Layer {name}")
    return b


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
    wet_tex = import_wet(ctx) if T.GROUND_WET else None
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
    noise = Noise(g, wp)
    debug = list(T.GROUND_DEBUG_WEIGHTS)
    if len(debug) > 3 or any(d not in [s[1] for s in plan] for d in debug):
        raise RuntimeError(f"GROUND_DEBUG_WEIGHTS names up to three paint layers, got {debug}")
    ctx.out["debug_weights"] = debug
    fade = camera_fade(g, wp) if T.GROUND_DISTANCE_BLEND and not debug else None
    made, inputs = [], {c: [] for c in channels}
    weights, alphas, gains, calib = {}, [], {}, {}
    for step in plan:
        kind, name = step[0], step[1]
        if kind == "surface":
            surface, tex = step[2], step[3]
            if surface["projection"] == "world_axes":
                outs = world_axes_layer(g, wp, surface, tex)
            else:
                anti = T.GROUND_ANTI_TILE and name in T.ANTI_TILE_LAYERS
                bump = T.GROUND_PARALLAX and name in T.PARALLAX_LAYERS
                outs = top_layer(g, wp, surface, tex, noise if anti else None, fade, bump)
            made.append({"layer": name, "scan_id": surface["scan_id"], "projection": surface["projection"],
                         "size_m": surface["scan_size_m"], "textures": sorted(tex.values())})
        else:
            outs = colour_layer(g, step[2])
            made.append({"layer": name, "colour": [round(v, 4) for v in step[2]]})
        if debug:
            rgb = [1.0 if debug.index(name) == i else 0.0 for i in range(3)] if name in debug else [0.0] * 3
            outs["base_colour"] = (g.node(unreal.MaterialExpressionConstant3Vector,
                                          constant=unreal.LinearColor(*rgb, 1.0)), "")
            outs["roughness"] = (g.node(unreal.MaterialExpressionConstant, r=1.0), "")
        else:
            gain = (R.albedo_gain(name, step[2]["scan_id"], T.SCAN_ALBEDO_MEASURED, T.LAYER_ALBEDO_TARGET)
                    if T.GROUND_ALBEDO_CALIBRATE and kind == "surface" else None)
            if gain is not None:
                outs["base_colour"] = tinted(g, outs["base_colour"], (gain, gain, gain))
            gains[name] = None if gain is None else round(gain, 3)
            steps = (R.layer_calibration(name, step[2]["scan_id"], T.LAYER_CALIBRATION, T.SCAN_ALBEDO_MEASURED,
                                         T.SCAN_MEAN_RGB, T.GROUND_ALBEDO_CALIBRATE)
                     if T.GROUND_LAYER_CALIBRATE and kind == "surface" else None)
            if steps is not None:
                outs["base_colour"] = calibrated(g, outs["base_colour"], steps)
                calib[name] = {k: v for k, v in steps.items() if v is not None}
            if name in T.SURFACE_TINT:
                outs["base_colour"] = tinted(g, outs["base_colour"], T.SURFACE_TINT[name])
        if T.GROUND_MOSS and name == T.MOSS_LAYER and not debug:
            outs["base_colour"] = mossy(g, outs["base_colour"], noise)
        ht = height_blend and "height" in outs
        if ht:
            outs["height"] = shaped_height(g, name, outs["height"], noise, weights)
        if T.GROUND_RENORMALISE:
            alphas.append(blend_alpha(g, layer_weight(g, name, weights), outs["height"] if ht else None))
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
    # values after the blend: they change what a pixel looks like, never which layer it is
    final = {c: (blends[c], "") for c in channels}
    if T.GROUND_RENORMALISE:
        final = {c: (renormalised(g, final[c], alphas), "") for c in channels}
    if debug:
        # flat colours, unlit, as emissive scaled past the exposure: no sun, sky, bounce or tone curve
        # bleeding one colour channel into another (a lit try showed pure green as 169, 255, 108)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        glow = g.mul(final["base_colour"][0], final["base_colour"][1], const_b=T.DEBUG_EMISSIVE)
        if not mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            raise RuntimeError("could not connect the debug emissive")
    elif T.GROUND_MACRO:
        final["base_colour"], final["roughness"] = macro_variation(g, noise, final["base_colour"],
                                                                   final["roughness"])
    if fade is not None:
        # far off, a normal map's mips average its bumps flat and the scan reads shinier than it is, so the
        # roughness goes toward DISTANCE_ROUGHNESS past the fade (a stand-in for the lost bumps)
        r = final["roughness"]
        far = g.mul(fade, "", const_b=T.DISTANCE_ROUGHNESS_MIX)
        final["roughness"] = (g.lerp(r[0], r[1], g.node(unreal.MaterialExpressionConstant,
                                                         r=T.DISTANCE_ROUGHNESS), "", far), "")
    if wet_tex is not None and not debug:
        final["base_colour"], final["roughness"] = wet_values(
            g, ctx, wp, wet_tex, porosity_blend(g, [s[1] for s in plan]), final["base_colour"],
            final["roughness"])
    for c in channels:
        src, out = final[c]
        if not mel.connect_material_property(src, out, getattr(unreal.MaterialProperty, PROPERTY[c])):
            raise RuntimeError(f"could not connect the {c} output to {PROPERTY[c]}")
    ctx.out["ground_nodes"] = g.made
    ctx.out["noise_samples"] = noise.samples
    ctx.out["albedo_gains"] = gains
    ctx.out["layer_calibration"] = calib
    ctx.out["switches"] = {s: getattr(T, s) for s in SWITCHES}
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
