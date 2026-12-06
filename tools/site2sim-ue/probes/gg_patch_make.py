"""lane gg block 1 step 2: a nanite copy of the picked patch scan. runs as `uekit.py run` (commandlet).
env GG_SOURCE is the scan mesh's path, GG_DEST the copy's path under /Game/Sites/_probe/gg_patch/. the fab
asset is only read: the copy is made, nanite is turned on for it, and only the copy is saved. the sentinel
holds the copy's triangle counts before and after."""

import json
import os

import unreal

EAL = unreal.EditorAssetLibrary


def main():
    src, dest = os.environ["GG_SOURCE"], os.environ["GG_DEST"]
    if not dest.startswith("/Game/Sites/_probe/gg_patch/"):
        raise RuntimeError(f"the copy must go under /Game/Sites/_probe/gg_patch/, not {dest}")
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
    # set_editor_property sends the post edit change, which rebuilds the mesh's render data with nanite
    m.set_editor_property("nanite_settings", ns)
    out.update(nanite_after=bool(m.get_editor_property("nanite_settings").get_editor_property("enabled")),
               valid_nanite=m.has_valid_nanite_data(), nanite_triangles=m.get_num_nanite_triangles(),
               nanite_vertices=m.get_num_nanite_vertices(), saved=EAL.save_asset(dest, False))
    ok = out["valid_nanite"] and out["nanite_triangles"] > 0 and out["saved"]
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": "nanite copy made" if ok else "nanite copy FAILED", "metrics": out}, f, indent=1)
    if not ok:
        raise RuntimeError(f"the nanite copy failed: {out}")


main()
