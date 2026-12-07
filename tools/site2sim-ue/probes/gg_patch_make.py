"""lane gg: nanite copies of scan meshes. runs as `uekit.py run` (commandlet).
env GG_SOURCE is the scan mesh's path, GG_DEST the copy's path under a probe folder (FOLDERS). or env
GG_JOBS, a JSON list of {"source", "dest", "shape"} for many copies in one run, where shape (optional) is the
nanite shape preservation by its enum name: NONE, PRESERVE_AREA or VOXELIZE, "opaque" (optional, part e)
gives each slot an instance of its material forced opaque, and "params" (optional, part f) sets the scan's own
colour controls on that instance. the fab asset is only read: the
copy is made, nanite is turned on for it, and only the copy is saved. the sentinel holds each copy's triangle
counts before and after.
block 3 prep: env GG_ROOT names the folder under /Game/Sites/ the copies may go in (default the probe
folder), and env GG_LEAF_COPIES=1 takes the jobs from the leaf tile recipe for env GG_VARIANT (else its
default): the variant's leaf parts and its sticks, written under GG_ROOT, read from the probe folder
(leaf_tile.copy_jobs)."""

import json
import os
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ue" / "Plugins" / "Site2SimBuild" / "Content"
                       / "Python"))
from site2sim_build import leaf_tile as L  # noqa: E402

EAL = unreal.EditorAssetLibrary
ROOT = L.check_root(os.environ.get("GG_ROOT") or L.PROBE_ROOT)
FOLDERS = tuple(f"{ROOT}/{s}/" for s in ("gg_patch", "gg_tile", "gg_lawn"))
MADE = {}  # the opaque instances made this run, by path


def multiply(mel, m, node, pin, rgb):
    """part g: one multiply by rgb on the base colour."""
    k = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -200)
    k.set_editor_property("constant", unreal.LinearColor(*rgb, 1.0))
    x = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, -200)
    return x, [(node, pin, x, "A"), (k, "", x, "B")]


def hue_pull(mel, m, node, pin, p):
    """part h: lerp(base, Y * unit, k) * gain with Y = dot(base, luma_w), gg_colour.pull in the shader. k,
    unit and gain are parameters (names in p["params"]) whose defaults are p's values, so the leaf instances
    can step k live. the masks keep everything rgb whatever the reroute carries."""
    E = unreal

    def node_at(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    names = p["params"]
    base = node_at(E.MaterialExpressionComponentMask, -900, -300, r=True, g=True, b=True, a=False)
    w = node_at(E.MaterialExpressionConstant3Vector, -900, -450, constant=E.LinearColor(*p["luma_w"], 1.0))
    unit = node_at(E.MaterialExpressionVectorParameter, -900, -150, parameter_name=names["unit"],
                   default_value=E.LinearColor(*p["unit"], 1.0))
    k = node_at(E.MaterialExpressionScalarParameter, -600, -100, parameter_name=names["k"],
                default_value=float(p["k"]))
    gain = node_at(E.MaterialExpressionScalarParameter, -300, -100, parameter_name=names["gain"],
                   default_value=float(p["gain"]))
    y = node_at(E.MaterialExpressionDotProduct, -700, -400)
    grey = node_at(E.MaterialExpressionMultiply, -550, -300)
    mix = node_at(E.MaterialExpressionLinearInterpolate, -400, -250)
    out = node_at(E.MaterialExpressionMultiply, -150, -200)
    wires = [(node, pin, base, ""), (base, "", y, "A"), (w, "", y, "B"), (y, "", grey, "A"),
             (unit, "RGB", grey, "B"), (base, "", mix, "A"), (grey, "", mix, "B"), (mix, "", out, "A"),
             (gain, "", out, "B")]
    d = p.get("by_distance")
    if not d:
        return out, wires + [(k, "", mix, "Alpha")]
    # part h2: k * saturate((depth - near) / (far - near)), gg_colour.distance_k in the shader. near and far
    # are parameters in cm, so the leaf instances can move them live
    depth = node_at(E.MaterialExpressionPixelDepth, -1100, 50)
    near = node_at(E.MaterialExpressionScalarParameter, -1100, 150, parameter_name=names["near"],
                   default_value=float(d["near_m"]) * 100.0)
    far = node_at(E.MaterialExpressionScalarParameter, -1100, 250, parameter_name=names["far"],
                  default_value=float(d["far_m"]) * 100.0)
    over = node_at(E.MaterialExpressionSubtract, -950, 100)
    span = node_at(E.MaterialExpressionSubtract, -950, 200)
    share = node_at(E.MaterialExpressionDivide, -800, 150)
    sat = node_at(E.MaterialExpressionSaturate, -700, 150)
    kd = node_at(E.MaterialExpressionMultiply, -550, 50)
    return out, wires + [(depth, "", over, "A"), (near, "", over, "B"), (far, "", span, "A"),
                         (near, "", span, "B"), (over, "", share, "A"), (span, "", share, "B"),
                         (share, "", sat, ""), (sat, "", kd, "A"), (k, "", kd, "B"), (kd, "", mix, "Alpha")]


def tinted_parent(t, folder):
    """part g: a copy of the parent material t["from"] at t["copy"] with one multiply by t["rgb"] on its base
    colour. part h: with t["pull"] the hue pull instead (hue_pull). the parent is only read, the copy is made
    once a run."""
    dest = t["copy"]
    if not dest.startswith(FOLDERS):
        raise RuntimeError(f"the parent copy must go under {FOLDERS}, not {dest}")
    if dest not in MADE:
        if EAL.does_asset_exist(dest):
            EAL.delete_asset(dest)
        m = EAL.duplicate_asset(t["from"], dest)
        if m is None:
            raise RuntimeError(f"could not copy {t['from']}")
        mel, P = unreal.MaterialEditingLibrary, unreal.MaterialProperty.MP_BASE_COLOR
        node = mel.get_material_property_input_node(m, P)
        if node is None:
            raise RuntimeError(f"{t['from']} has nothing on its base colour")
        pin = mel.get_material_property_input_node_output_name(m, P)
        kind = "pull" if t.get("pull") else "multiply"
        last, wires = hue_pull(mel, m, node, pin, t["pull"]) if t.get("pull") else multiply(
            mel, m, node, pin, t["rgb"])
        wired = all(mel.connect_material_expressions(*w) for w in wires) and mel.connect_material_property(
            last, "", P)
        mel.recompile_material(m)
        MADE[dest] = (m, {"base_colour_from": f"{node.get_name()}.{pin}", "kind": kind, "wired": bool(wired),
                          "saved": EAL.save_asset(dest, False)})
    m, said = MADE[dest]
    if not (said["wired"] and said["saved"]):
        raise RuntimeError(f"the tinted parent failed: {said}")
    return m, said


def retarget(parent, t, folder):
    """part g: a fab instance of t["from"] copied beside the tile and set on the tinted copy, its own values
    kept, so the slot wears the tint. any other parent is left as it is."""
    up = parent.get_editor_property("parent") if isinstance(parent, unreal.MaterialInstance) else None
    if up is None or up.get_path_name().split(".")[0] != t["from"]:
        return parent, None
    copy, said = tinted_parent(t, folder)
    path = f"{folder}/{parent.get_name()}_{t.get('instance_suffix', 'gtint')}"
    if path not in MADE:
        if EAL.does_asset_exist(path):
            EAL.delete_asset(path)
        mi = EAL.duplicate_asset(parent.get_path_name(), path)
        unreal.MaterialEditingLibrary.set_material_instance_parent(mi, copy)
        MADE[path] = (mi, EAL.save_asset(path, False))
    mi, saved = MADE[path]
    return mi, {**said, "instance": path, "on_copy": mi.get_editor_property("parent") == copy, "saved": saved}


def instance(m, dest, make_opaque=False, params=None):
    """every slot of the copy wears a new instance of its own material, one per parent, saved beside the
    copy, so the tile keeps the masked tile's count of materials. the parent is only read. part e:
    make_opaque forces the blend opaque, so the mask's share of the cost can be read. part f: params sets the
    scan's own colour controls on the instance, {"switches": {name: bool}, "vectors": {name: [r, g, b, a]},
    "scalars": {name: v}} (a switch makes the instance its own shader permutation), with "suffix" naming the
    instance. part g: params "tint_parent" {"from", "copy", "rgb"} puts the slots whose fab instance sits on
    "from" onto a copy of it with a multiply on the base colour (retarget)."""
    folder = dest.rsplit("/", 1)[0]
    params = params or {}
    suffix = "_".join(x for x in ("opaque" if make_opaque else "", params.get("suffix", "")) if x)
    mel = unreal.MaterialEditingLibrary
    said = []
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        parent = sm.get_editor_property("material_interface")
        name = f"MI_{parent.get_name()}_{suffix}"
        tint = None
        tp = params.get("tint_parent")
        # part h2: "also" lists more parents ({"from", "copy"}) that take the same tint, the far billboard's
        for t in [tp] + [{**tp, **a} for a in tp.get("also", [])] if tp else []:
            parent, tint = retarget(parent, t, folder)
            if tint:
                break
        mi_path = f"{folder}/{name}"
        if mi_path not in MADE:
            if EAL.does_asset_exist(mi_path):
                EAL.delete_asset(mi_path)
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mi, parent)
            if make_opaque:
                o = mi.get_editor_property("base_property_overrides")
                o.set_editor_property("override_blend_mode", True)
                o.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
                mi.set_editor_property("base_property_overrides", o)
            for k, v in params.get("switches", {}).items():
                mel.set_material_instance_static_switch_parameter_value(mi, k, bool(v))
            for k, v in params.get("vectors", {}).items():
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
            for k, v in params.get("scalars", {}).items():
                mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
            mel.update_material_instance(mi)
            # read back, so a name the parent does not have shows as a fail
            got = {k: mel.get_material_instance_static_switch_parameter_value(mi, k) == bool(v)
                   for k, v in params.get("switches", {}).items()}
            for k, v in params.get("vectors", {}).items():
                c = mel.get_material_instance_vector_parameter_value(mi, k)
                got[k] = all(abs(a - b) < 1e-4 for a, b in zip((c.r, c.g, c.b, c.a), v, strict=True))
            for k, v in params.get("scalars", {}).items():
                got[k] = abs(mel.get_material_instance_scalar_parameter_value(mi, k) - float(v)) < 1e-4
            MADE[mi_path] = (mi, got)
        mi, got = MADE[mi_path]
        m.set_material(i, mi)
        said.append({"slot": i, "parent": parent.get_path_name() if parent else None,
                     "parent_blend": str(parent.get_blend_mode()) if parent else None,
                     "instance": mi.get_path_name(), "blend": str(mi.get_blend_mode()), "set": got,
                     "tint": tint, "saved": EAL.save_asset(mi_path, False)})
    return said


def copy(src, dest, shape=None, make_opaque=False, params=None):
    if not dest.startswith(FOLDERS):
        raise RuntimeError(f"the copy must go under {FOLDERS}, not {dest}")
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    m = EAL.duplicate_asset(src, dest)
    if m is None:
        raise RuntimeError(f"could not copy {src}")
    out = {"source": src, "copy": dest, "nanite_before": bool(
        m.get_editor_property("nanite_settings").get_editor_property("enabled")),
        "triangles_lod0": m.get_num_triangles(0)}
    if make_opaque or params:
        out["instances"] = instance(m, dest, make_opaque, params)
    ns = m.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    if shape:
        ns.set_editor_property("shape_preservation", getattr(unreal.NaniteShapePreservation, shape))
    # set_editor_property sends the post edit change, which rebuilds the mesh's render data with nanite
    m.set_editor_property("nanite_settings", ns)
    ns = m.get_editor_property("nanite_settings")
    out.update(nanite_after=bool(ns.get_editor_property("enabled")),
               shape=str(ns.get_editor_property("shape_preservation")),
               valid_nanite=m.has_valid_nanite_data(), nanite_triangles=m.get_num_nanite_triangles(),
               nanite_vertices=m.get_num_nanite_vertices(), saved=EAL.save_asset(dest, False))
    out["ok"] = bool(out["valid_nanite"] and out["nanite_triangles"] > 0 and out["saved"]
                     and all(s["saved"] and (not make_opaque or "OPAQUE" in s["blend"])
                         and all(s["set"].values())
                         and (s["tint"] is None or (s["tint"]["on_copy"] and s["tint"]["saved"]))
                         for s in out.get("instances", [])))
    return out


def main():
    if os.environ.get("GG_LEAF_COPIES"):
        jobs = L.copy_jobs(L.raw(), os.environ.get("GG_VARIANT") or None, ROOT)
    elif os.environ.get("GG_JOBS"):
        jobs = json.loads(os.environ["GG_JOBS"])
    else:
        jobs = [{"source": os.environ["GG_SOURCE"], "dest": os.environ["GG_DEST"]}]
    outs = [copy(j["source"], j["dest"], j.get("shape"), j.get("opaque", False), j.get("params"))
            for j in jobs]
    ok = all(o["ok"] for o in outs)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(outs)} nanite copies made" if ok else "nanite copy FAILED",
                   "metrics": outs if len(outs) > 1 else outs[0]}, f, indent=1)
    if not ok:
        raise RuntimeError(f"a nanite copy failed: {[o for o in outs if not o['ok']]}")


main()
