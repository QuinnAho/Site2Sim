"""pure rules for the ground material step: no unreal import, so the gate can test them outside the engine.

where an installed surface's textures are, how a surface tiles at its real size, and what the material
graph is made of per paint layer. the step only gathers the asset list, calls these and builds the nodes.
"""

import math

CM_PER_M = 100.0


def linear(hex_colour):
    """an srgb #rrggbb as the linear (r, g, b) a material constant wants."""
    def ch(i):
        c = int(hex_colour[1 + 2 * i:3 + 2 * i], 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (ch(0), ch(1), ch(2))


def uv_per_cm(scan_size_m):
    """world cm to texture uv, so one tile is the scanned square at its real size."""
    if not scan_size_m or scan_size_m <= 0:
        raise ValueError(f"a scan size must be over 0 m, got {scan_size_m}")
    return 1.0 / (scan_size_m * CM_PER_M)


def texture_paths(scan_id, asset_paths, root, tier, tier_dir, size, suffixes):
    """{key: object path} for one installed surface, found by its scan id, or None when any is missing.

    asset_paths are package paths as list_assets gives them (with or without the .object part). a
    surface folder ends in _<scan id>, and holds <tier>/<scan id>_<tier_dir>/Textures/T_<scan id>_<size>_<suffix>.
    """
    # unreal paths ignore case, and fab names some sizes 4k, others 4K
    have = {p.split(".")[0].lower(): p.split(".")[0] for p in asset_paths}
    folders = sorted({p[len(root) + 1:].split("/")[0] for p in have.values() if p.startswith(root + "/")})
    for folder in [f for f in folders if f.lower().endswith("_" + scan_id.lower())]:
        base = f"{root}/{folder}/{tier}/{scan_id}_{tier_dir}/Textures/T_{scan_id}_{size}_"
        found = {k: have.get((base + s).lower()) for k, s in suffixes.items()}
        if all(found.values()):
            return {k: f"{v}.{v.rsplit('/', 1)[1]}" for k, v in found.items()}
    return None


def missing_message(layer, surface, tier, size):
    # short, link first: the kit's one-line verdict cuts a long reason
    return f"{layer}: install {surface['listing']} ({surface['scan_id']}, {tier} {size})"


def plan_layers(paint_layers, find):
    """per paint layer, what the material does with it: ("surface", layer, surface, textures) or
    ("colour", layer, (r, g, b)). find(surface) gives the texture paths or None. raises with every
    missing surface's link."""
    plan, missing = [], []
    for p in paint_layers:
        s = p.get("surface")
        if not s:
            plan.append(("colour", p["name"], linear(p.get("colour", "#808080"))))
            continue
        tex = find(s)
        if tex is None:
            missing.append(p)
            continue
        plan.append(("surface", p["name"], s, tex))
    if missing:
        raise LookupError(missing)
    return plan


def lerp(a, b, t):
    return a + (b - a) * t


def saturate(x):
    return min(1.0, max(0.0, x))


def height_blend_alpha(w, h):
    """the engine's LB_HeightBlend per layer (MaterialExpressionLandscapeLayerBlend.cpp): a weight adjusted
    by the height, never above 1, never below 0.0001."""
    return min(1.0, max(0.0001, lerp(-1.0, 1.0, w) + h))


def blended(colours, weights, heights):
    """one channel of the engine's layer blend: each layer's share by height_blend_alpha, divided by the
    sum only when it is over 1 (a height of None is a weight blended layer, share w)."""
    alphas = [w if h is None else height_blend_alpha(w, h) for w, h in zip(weights, heights, strict=True)]
    total = sum(alphas)
    return sum(c * a for c, a in zip(colours, alphas, strict=True)) / max(total, 1.0), total


def renormalised_alpha(colours, weights, heights, floor):
    """the blend as the material renormalises it: the engine's blend divided by clamp(sum, floor, 1), so the
    shares always add to 1 and no pixel goes dark because every share is low at once."""
    out, total = blended(colours, weights, heights)
    return out / min(max(total, floor), 1.0)


def contrast(h, c):
    """CheapContrast on a height: lerp(-c, 1 + c, h), saturated, so it stays a height in 0..1."""
    return saturate(lerp(-c, 1.0 + c, h))


def biased(h, bias):
    """a layer's height lifted by its bias and kept a height: saturate(h + bias)."""
    return saturate(h + bias)


def band_height_offset(w, n, k):
    """what the noisy band adds to a layer's height input. the research's band moves the weight by
    (n - 0.5) * k * 4 * w * (1 - w), and the height blend reads 2 w - 1 + h, so on the height it is twice
    that. 0 at w = 0 and at w = 1, so a layer never gains ground it does not own."""
    return 2.0 * (n - 0.5) * k * 4.0 * w * (1.0 - w)


def range_factor(n, lo_hi):
    """a noise in 0..1 as a multiplier between lo and hi, the macro variation's colour and roughness."""
    return lerp(lo_hi[0], lo_hi[1], n)


def distance_fade(d_m, fade_m):
    """0 nearer than the fade's start, 1 past its end, a straight ramp between."""
    start, end = fade_m
    if end <= start:
        raise ValueError(f"a fade must end past its start, got {fade_m}")
    return saturate((d_m - start) / (end - start))


def anti_tile_offset(i):
    """the uv offset of noise step i, (sin 3i, sin 7i) as in Quilez's technique 3. one value per step, so
    a tile keeps its look inside a step and changes at the next."""
    return (math.sin(3.0 * i), math.sin(7.0 * i))


def vertex_uv(location_cm, scale_cm, size_px):
    """world cm to the uv of an image with one pixel per landscape vertex, row 0 north and column 0 west
    (engine x east, y south): uv = world * mul + add per axis, so vertex j sits on pixel j's centre.
    ((mul_x, add_x), (mul_y, add_y))."""
    out = []
    for loc, step, n in ((location_cm["x"], scale_cm["x"], size_px[0]), (location_cm["y"], scale_cm["y"], size_px[1])):
        if step <= 0 or n < 2:
            raise ValueError(f"a vertex image wants a step over 0 and 2 or more pixels, got {step} and {n}")
        mul = 1.0 / (step * n)
        out.append((mul, 0.5 / n - loc * mul))
    return tuple(out)


def wet_level(wet, dry_below, wet_level_max):
    """the wet level a score gives: 0 up to dry_below, then a straight ramp to wet_level_max at a score of 1.
    the score says how wet ground tends to be, so most ground stays dry and the wettest gets the most."""
    return saturate((wet - dry_below) / (1.0 - dry_below)) * wet_level_max


def wet_factors(wet, porosity, darkest, wet_level_max, dry_below=0.0):
    """(albedo, roughness) multipliers at a wet score, from Lagarde's porous wet surface (2013): factor =
    lerp(1, darkest, porosity), albedo times lerp(1, factor, wet level), and gloss toward 1 by
    lerp(1, factor, 0.5 * wet level), which on roughness is a multiply by the same. the score only says how
    wet the ground tends to be, so the wet level is the score times wet_level_max."""
    level = wet_level(wet, dry_below, wet_level_max)
    factor = lerp(1.0, darkest, porosity)
    return lerp(1.0, factor, level), lerp(1.0, factor, 0.5 * level)


def slope_mask(normal_z, start_deg, ramp_deg):
    """0 on ground flatter than start_deg, 1 from start_deg + ramp_deg up, from the up part of the normal."""
    slope = math.degrees(math.acos(max(-1.0, min(1.0, normal_z))))
    return saturate((slope - start_deg) / ramp_deg)


def slope_mask_terms(start_deg, ramp_deg):
    """the slope mask as saturate(normal_z * a + b), which a material builds without an acos. exact at the
    ramp's two ends, straight in cos between them."""
    c0, c1 = math.cos(math.radians(start_deg)), math.cos(math.radians(start_deg + ramp_deg))
    a = 1.0 / (c1 - c0)
    return a, -c0 * a


def channel_mask(ch):
    """a texture output pin name as the component mask's (r, g, b)."""
    if ch not in ("R", "G", "B"):
        raise ValueError(f"a noise channel is R, G or B, got {ch!r}")
    return tuple(ch == c for c in "RGB")


def sampler_kind(compression, srgb):
    """the sampler type a texture wants, from its compression and srgb settings, as the engine checks it
    (a wrong one fails the material compile). names are the unreal enums' python names."""
    c = compression.upper()
    if c in ("TC_GRAYSCALE", "TC_ALPHA", "TC_DISPLACEMENTMAP", "TC_DISTANCE_FIELD_FONT"):
        return "SAMPLERTYPE_GRAYSCALE" if srgb else "SAMPLERTYPE_LINEAR_GRAYSCALE"
    if c == "TC_MASKS":
        return "SAMPLERTYPE_MASKS"
    if c in ("TC_NORMALMAP",):
        return "SAMPLERTYPE_NORMAL"
    return "SAMPLERTYPE_COLOR" if srgb else "SAMPLERTYPE_LINEAR_COLOR"


def noise_terms(mean, spread, sigmas):
    """(mul, add) so that read * mul + add puts the mean at 0.5 and sigmas spreads either side at 0 and 1."""
    if spread <= 0 or sigmas <= 0:
        raise ValueError(f"a noise spread and its sigmas must be over 0, got {spread} and {sigmas}")
    mul = 1.0 / (2.0 * sigmas * spread)
    return mul, 0.5 - mean * mul


def parallax_ratio(relief_cm, scan_size_m):
    """BumpOffset's height ratio, the perceived height as a share of one tile: the scan's relief over its
    real size, so the depth it shows is the scan's own."""
    return relief_cm / (scan_size_m * CM_PER_M)


def albedo_gain(layer, scan_id, measured, targets):
    """target / measured for a layer's scan, or None when either is missing (the scan is then left as it
    is and the build records it)."""
    m, t = measured.get(scan_id), targets.get(layer)
    if m is None or t is None:
        return None
    if m <= 0 or not 0 < t < 1:
        raise ValueError(f"{layer}: albedo measured {m} and target {t} must be over 0, the target under 1")
    return t / m


def layer_calibration(layer, scan_id, table, measured, mean_rgb, albedo_calibrated):
    """the steps that bring one layer's colour to its measured reference, or None when it has no row.
    returns brightness (a gain, target / measured, None when the albedo switch already scales the layer
    to a published value or the row has no target), saturation (a scale, None at 1) and contrast
    ((mean rgb, scale), None at 1). a scale of 1 is no node in the material."""
    row = table.get(layer)
    if row is None:
        return None
    target = row.get("brightness_target")
    sat, con = row.get("saturation_scale", 1.0), row.get("contrast_scale", 1.0)
    if target is not None and not 0 < target < 1:
        raise ValueError(f"{layer}: a brightness target is a linear albedo over 0 and under 1, got {target}")
    if sat < 0 or con < 0:
        raise ValueError(f"{layer}: a saturation or contrast scale is 0 or more, got {sat} and {con}")
    gain = None
    if target is not None and not albedo_calibrated:
        gain = albedo_gain(layer, scan_id, measured, {layer: target})
    mean = mean_rgb.get(scan_id)
    return {"brightness": gain, "saturation": None if sat == 1.0 else sat,
            "contrast": None if con == 1.0 or mean is None else (tuple(mean), con)}


def calibrate_colour(rgb, steps):
    """what the material does to one linear colour under layer_calibration's steps, in the same order:
    saturation toward the Rec 709 luminance, contrast about the scan's mean, then the brightness gain."""
    r = tuple(rgb)
    if steps["saturation"] is not None:
        y = 0.2126729 * r[0] + 0.7151522 * r[1] + 0.0721750 * r[2]
        r = tuple(y + steps["saturation"] * (c - y) for c in r)
    if steps["contrast"] is not None:
        mean, k = steps["contrast"]
        r = tuple(m + k * (c - m) for c, m in zip(r, mean, strict=True))
    if steps["brightness"] is not None:
        r = tuple(c * steps["brightness"] for c in r)
    return tuple(max(c, 0.0) for c in r)


def porosity(layer, table, default):
    p = table.get(layer, default)
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"{layer}: a porosity is 0 to 1, got {p}")
    return p


def extra_textures(t):
    """the texture names the material must read beside the surfaces', from the tuning's switches: the
    noise when a part that wants it is on, the wet score when wet is on."""
    out = set()
    if t.GROUND_MACRO or t.GROUND_NOISY_BAND or t.GROUND_ANTI_TILE or t.GROUND_MOSS:
        out.add(t.NOISE_TEXTURE.rsplit("/", 1)[-1].split(".")[0])
    if t.GROUND_WET:
        out.add(t.WET_TEXTURE_NAME)
    return sorted(out)


def world_axes_planes():
    """the three projections of a world-axes layer, as (name, world position mask, normal mask) pairs.
    each plane samples along one world axis and is weighted by how much the ground faces that axis."""
    return (("top", (True, True, False), (False, False, True)),
            ("north", (True, False, True), (False, True, False)),
            ("east", (False, True, True), (True, False, False)))
