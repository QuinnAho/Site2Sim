"""lane gg: nanite copies of scan meshes. runs as `uekit.py run` (commandlet).
env GG_SOURCE is the scan mesh's path, GG_DEST the copy's path under a probe folder (FOLDERS). or env
GG_JOBS, a JSON list of {"source", "dest", "shape"} for many copies in one run, where shape (optional) is the
nanite shape preservation by its enum name: NONE, PRESERVE_AREA or VOXELIZE. the fab asset is only read: the
copy is made, nanite is turned on for it, and only the copy is saved. the sentinel holds each copy's triangle
counts before and after."""

import json
import os

import unreal

EAL = unreal.EditorAssetLibrary
FOLDERS = ("/Game/Sites/_probe/gg_patch/", "/Game/Sites/_probe/gg_tile/", "/Game/Sites/_probe/gg_lawn/")


def copy(src, dest, shape=None):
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
    out["ok"] = bool(out["valid_nanite"] and out["nanite_triangles"] > 0 and out["saved"])
    return out


def main():
    jobs = json.loads(os.environ["GG_JOBS"]) if os.environ.get("GG_JOBS") else [
        {"source": os.environ["GG_SOURCE"], "dest": os.environ["GG_DEST"]}]
    outs = [copy(j["source"], j["dest"], j.get("shape")) for j in jobs]
    ok = all(o["ok"] for o in outs)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(outs)} nanite copies made" if ok else "nanite copy FAILED",
                   "metrics": outs if len(outs) > 1 else outs[0]}, f, indent=1)
    if not ok:
        raise RuntimeError(f"a nanite copy failed: {[o for o in outs if not o['ok']]}")


main()
