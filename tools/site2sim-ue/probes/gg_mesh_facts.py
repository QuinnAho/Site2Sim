"""lane gg block 1 step 1: facts of every installed leaf, litter, twig, stone and grass scan the rule file
names. read only, runs as `uekit.py run` (commandlet). env GG_SCANS is a comma list of scan ids, the kit sets
UEKIT_SENTINEL. per mesh: triangles on lod 0, nanite triangles, bounds in cm, the z extent (the height of
relief), each material's blend mode, nanite on or off. nothing is saved."""

import json
import os

import unreal

ROOT = "/Game/Fab/Megascans"


def blend(m):
    base = m.get_base_material() if hasattr(m, "get_base_material") else m
    try:
        return str(base.get_editor_property("blend_mode")).split(".")[-1].replace(">", "").strip()
    except Exception as ex:  # noqa: BLE001 - record what the engine said
        return f"? {type(ex).__name__}"


def main():
    scans = [s for s in os.environ["GG_SCANS"].split(",") if s]
    facts = {}
    for p in unreal.EditorAssetLibrary.list_assets(ROOT, True, False):
        sid = next((s for s in scans if f"_{s}/" in p or f"/{s}_" in p), None)
        if sid is None:
            continue
        a = unreal.EditorAssetLibrary.find_asset_data(p)
        if str(a.asset_class_path.asset_name) != "StaticMesh":
            continue
        m = unreal.EditorAssetLibrary.load_asset(p)
        box = m.get_bounding_box()
        size = [round(hi - lo, 2) for hi, lo in ((box.max.x, box.min.x), (box.max.y, box.min.y),
                                                 (box.max.z, box.min.z))]
        slots = [x.get_editor_property("material_interface")
                 for x in m.get_editor_property("static_materials")]
        facts[p.split(".")[0]] = {
            "scan": sid, "triangles_lod0": m.get_num_triangles(0), "lods": m.get_num_lods(),
            "nanite": bool(m.get_editor_property("nanite_settings").get_editor_property("enabled")),
            "nanite_triangles": m.get_num_nanite_triangles(), "size_cm": size,
            "z_min_cm": round(box.min.z, 2), "blend": sorted({blend(x) for x in slots if x})}
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(facts)} meshes", "metrics": facts}, f, indent=1)


main()
