"""pure rules for the ground material step: no unreal import, so the gate can test them outside the engine.

where an installed surface's textures are, how a surface tiles at its real size, and what the material
graph is made of per paint layer. the step only gathers the asset list, calls these and builds the nodes.
"""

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
    have = {p.split(".")[0] for p in asset_paths}
    folders = sorted({p[len(root) + 1:].split("/")[0] for p in have if p.startswith(root + "/")})
    for folder in [f for f in folders if f.endswith("_" + scan_id)]:
        base = f"{root}/{folder}/{tier}/{scan_id}_{tier_dir}/Textures/T_{scan_id}_{size}_"
        found = {k: base + s for k, s in suffixes.items()}
        if all(v in have for v in found.values()):
            return {k: f"{v}.{v.rsplit('/', 1)[1]}" for k, v in found.items()}
    return None


def missing_message(layer, surface, tier, size):
    return (f"paint layer {layer} wants surface {surface['scan_id']} ({surface['title']}) at {tier} {size}, "
            f"which is not installed. install it from {surface['listing']}")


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


def world_axes_planes():
    """the three projections of a world-axes layer, as (name, world position mask, normal mask) pairs.
    each plane samples along one world axis and is weighted by how much the ground faces that axis."""
    return (("top", (True, True, False), (False, False, True)),
            ("north", (True, False, True), (False, True, False)),
            ("east", (False, True, True), (True, False, False)))
