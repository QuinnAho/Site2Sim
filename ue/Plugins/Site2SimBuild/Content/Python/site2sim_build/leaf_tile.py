"""the leaf tile's recipe (gg_tile.json beside this file) read for the makers and the build. pure, no unreal.

one home (block 3 prep): the probes' makers and the grass step's leaf tile source both read the recipe through
these functions, so no recipe number is copied anywhere. the recipe's asset paths are written under the probe
root. the makers write under a root they are given and the build reads from its own, both through rebase().
"""

import json
from pathlib import Path

RECIPE = Path(__file__).with_name("gg_tile.json")
PROBE_ROOT = "/Game/Sites/_probe"
SITES = "/Game/Sites/"
# the makers' scripts, from the repo root, for the message of a build that finds no tile
PATCH_MAKER = "tools/site2sim-ue/probes/gg_patch_make.py"
TILE_MAKER = "tools/site2sim-ue/probes/gg_tile_make.py"


def raw(path=RECIPE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pick_variant(r, variant=None):
    """part f: a recipe may hold "variants" (named sets of keys over the base) and "default_variant". the
    named one, or the default, is laid over the base. a recipe without variants is returned as is."""
    vs = r.get("variants")
    if not vs:
        return dict(r)
    name = variant or r.get("default_variant")
    if name not in vs:
        raise ValueError(f"no variant {name!r}, have {sorted(vs)}")
    out = {k: v for k, v in r.items() if k not in ("variants", "default_variant")}
    out.update(vs[name])
    out["variant"] = name
    return out


def check_root(root):
    """a root is one folder right under /Game/Sites/, so it never sits inside a level's folder that a build
    clears. returned without a trailing slash."""
    root = root.rstrip("/")
    name = root[len(SITES):] if root.startswith(SITES) else ""
    if not name or "/" in name:
        raise ValueError(f"a leaf tile root must be one folder under {SITES}, got {root!r}")
    return root


def rebase(path, root):
    """a recipe path under the probe root, moved under root. a path outside it (a fab asset) is kept."""
    root = check_root(root)
    return root + path[len(PROBE_ROOT):] if path.startswith(PROBE_ROOT + "/") else path


def tile_rows(r, root, density_scale=1.0, end_cull_scale=1.0):
    """the tile's grass varieties, one per placement.varieties row [seed, density per 100 m2, end cull m]:
    {mesh, density_per_100m2, end_cull_m}. a seed with a baked twig is swapped for the first seed without one,
    so the only sticks are the stick varieties' (as the fixture's routes did). the scales are a build's
    overrides, 1 is the recipe's own."""
    baked = set(r.get("twig_seeds", []))
    plain = [s for s in r["seeds"] if s not in baked]
    if not plain:
        raise ValueError(f"every seed of {r.get('variant')} has a baked twig, none is left for the leaves")
    if density_scale < 0 or end_cull_scale <= 0:
        raise ValueError(f"density scale must be 0 or more and end cull scale over 0, got {density_scale}, "
                         f"{end_cull_scale}")
    folder = rebase(r["folder"], root)
    return [{"mesh": f"{folder}/{r['name']}_s{plain[0] if s in baked else s}",
             "density_per_100m2": float(d) * density_scale, "end_cull_m": float(e) * end_cull_scale}
            for s, d, e in r["placement"]["varieties"]]


def stick_key(recipe, variant):
    """the variant whose stick density a variant takes: its own, or the one its sticks_like names."""
    return recipe.get("variants", {}).get(variant, {}).get("sticks_like", variant)


def stick_rows(sticks, key, root, density_scale=1.0, scale=()):
    """the sticks as their own grass varieties, one per stick mesh: {mesh, density_per_100m2, end_cull_m,
    scale, random_turn}. the key's density is split evenly over the meshes. scale () is the recipe's own size
    range, two numbers override it. density_scale 1 is the recipe's own density."""
    d = sticks["density_per_100m2"].get(key)
    if d is None:
        raise ValueError(f"no stick density for {key!r}, have {sorted(sticks['density_per_100m2'])}")
    lo, hi = scale if scale else sticks["scale"]
    if not 0 < lo <= hi:
        raise ValueError(f"stick scale must be 0 < lo <= hi, got {[lo, hi]}")
    if density_scale < 0:
        raise ValueError(f"stick density scale must be 0 or more, got {density_scale}")
    meshes = sticks["meshes"]
    if not meshes:
        raise ValueError("the sticks name no mesh")
    return [{"mesh": rebase(m, root), "density_per_100m2": float(d) * density_scale / len(meshes),
             "end_cull_m": float(sticks["end_cull_m"]), "scale": (float(lo), float(hi)),
             "random_turn": bool(sticks["random_turn"])} for m in meshes]


def ending(recipe, mesh):
    """the copies row a mesh's name ends with, as (ending, how), longest first. None when none fits."""
    ends = recipe["copies"]["endings"]
    for e in sorted(ends, key=len, reverse=True):
        if mesh.endswith(e):
            return e, ends[e]
    return None


def pulled_by_distance(recipe, r):
    """True when every leaf part of the variant is a copy pulled by distance."""
    return all((ending(recipe, m) or (None, {}))[1].get("pull") == "by_distance" for m in r["part_meshes"])


def pull_overrides(recipe, r, near_m=-1.0, far_m=-1.0, share=-1.0):
    """{material parameter: value} for the pull values a build overrides. a value under 0 is the recipe's own
    (pull.by_distance) and is left out, so no override is no material change. near and far go to the
    material in cm. refused on a variant that is not pulled by distance, or when near is not under far."""
    asked = {"near": near_m, "far": far_m, "k": share}
    if all(v < 0 for v in asked.values()):
        return {}
    if not pulled_by_distance(recipe, r):
        raise ValueError(f"variant {r.get('variant')} is not pulled by distance, so it has no pull to set")
    pull, d = recipe["pull"], recipe["pull"]["by_distance"]
    near = near_m if near_m >= 0 else d["near_m"]
    far = far_m if far_m >= 0 else d["far_m"]
    if not near < far:
        raise ValueError(f"the pull's near ({near} m) must be under its far ({far} m)")
    names, scale = pull["params"], {"near": 100.0, "far": 100.0, "k": 1.0}
    return {names[k]: float(v) * scale[k] for k, v in asked.items() if v >= 0}


def copy_jobs(recipe, variant, root):
    """the patch maker's jobs for a variant's leaf parts and its sticks, written under root: {source, dest,
    shape, opaque, params}. the source is the copy's probe path without its ending (only read). the pulled
    copies' job is the one block2h2's make_jobs.py wrote, from the pull block."""
    r = pick_variant(recipe, variant)
    c = recipe["copies"]
    jobs = []
    for m in list(r["part_meshes"]) + list(recipe["sticks"]["meshes"]):
        found = ending(recipe, m)
        if found is None:
            raise ValueError(f"{m} ends with none of {sorted(c['endings'])}, so its copy has no job")
        e, how = found
        job = {"source": m[:-len(e)], "dest": rebase(m, root), "shape": how.get("shape"),
               "opaque": bool(how.get("opaque"))}
        if how.get("pull"):
            p, d = recipe["pull"], recipe["pull"][how["pull"]]
            pull = {**{k: p[k] for k in ("luma_w", "unit", "gain", "params")}, "k": d["k"], how["pull"]: d}
            job["params"] = {"suffix": how["suffix"], "tint_parent": {
                "from": c["foliage_parent"], "copy": rebase(c["foliage_copy"], root),
                "instance_suffix": how["suffix"], "pull": pull,
                "also": [{"from": d["billboard_parent"], "copy": rebase(c["billboard_copy"], root)}]}}
        jobs.append(job)
    return jobs


def make_commands(variant, root):
    """the two maker runs that put a variant's tile and sticks under root, from the repo root."""
    v = f" --env GG_VARIANT={variant}"
    return [f"python tools/ue-kit/uekit.py run {PATCH_MAKER} --ue-arg -AllowCommandletRendering --env GG_LEAF_COPIES=1{v}"
            f" --env GG_ROOT={root}",
            f"python tools/ue-kit/uekit.py run {TILE_MAKER} --ue-arg -EnablePlugins=NaniteAssemblyEditorUtils{v}"
            f" --env GG_ROOT={root}"]
