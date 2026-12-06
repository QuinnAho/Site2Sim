"""lane gg: nanite copies of scan meshes. runs as `uekit.py run` (commandlet).
env GG_SOURCE is the scan mesh's path, GG_DEST the copy's path under a probe folder (FOLDERS). or env
GG_JOBS, a JSON list of {"source", "dest", "shape"} for many copies in one run, where shape (optional) is the
nanite shape preservation by its enum name: NONE, PRESERVE_AREA or VOXELIZE, "opaque" (optional, part e)
gives each slot an instance of its material forced opaque, and "params" (optional, part f) sets the scan's own
colour controls on that instance. the fab asset is only read: the
copy is made, nanite is turned on for it, and only the copy is saved. the sentinel holds each copy's triangle
counts before and after."""

import json
import os

import unreal

EAL = unreal.EditorAssetLibrary
FOLDERS = ("/Game/Sites/_probe/gg_patch/", "/Game/Sites/_probe/gg_tile/", "/Game/Sites/_probe/gg_lawn/")
MADE = {}  # the opaque instances made this run, by path


def instance(m, dest, make_opaque=False, params=None):
    """every slot of the copy wears a new instance of its own material, one per parent, saved beside the
    copy, so the tile keeps the masked tile's count of materials. the parent is only read. part e:
    make_opaque forces the blend opaque, so the mask's share of the cost can be read. part f: params sets the
    scan's own colour controls on the instance, {"switches": {name: bool}, "vectors": {name: [r, g, b, a]},
    "scalars": {name: v}} (a switch makes the instance its own shader permutation), with "suffix" naming the
    instance."""
    folder = dest.rsplit("/", 1)[0]
    params = params or {}
    suffix = "_".join(x for x in ("opaque" if make_opaque else "", params.get("suffix", "")) if x)
    mel = unreal.MaterialEditingLibrary
    said = []
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        parent = sm.get_editor_property("material_interface")
        name = f"MI_{parent.get_name()}_{suffix}"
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
                     "saved": EAL.save_asset(mi_path, False)})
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
                         and all(s["set"].values()) for s in out.get("instances", [])))
    return out


def main():
    jobs = json.loads(os.environ["GG_JOBS"]) if os.environ.get("GG_JOBS") else [
        {"source": os.environ["GG_SOURCE"], "dest": os.environ["GG_DEST"]}]
    outs = [copy(j["source"], j["dest"], j.get("shape"), j.get("opaque", False), j.get("params"))
            for j in jobs]
    ok = all(o["ok"] for o in outs)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(outs)} nanite copies made" if ok else "nanite copy FAILED",
                   "metrics": outs if len(outs) > 1 else outs[0]}, f, indent=1)
    if not ok:
        raise RuntimeError(f"a nanite copy failed: {[o for o in outs if not o['ok']]}")


main()
