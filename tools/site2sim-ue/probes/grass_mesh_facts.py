"""the lawn and rough grass scans' render setup, read only: nanite on or off, lod count, its material slots
and each material's blend mode and two-sidedness. runs as `uekit.py run` (commandlet), writes the sentinel."""

import json
import os

import unreal

SCANS = ("rbdoo", "rbEkI", "rbEla", "skFjJ", "rbtpO")
ROOT = "/Game/Fab/Megascans/Plants"


def mat_facts(m):
    base = m.get_base_material() if hasattr(m, "get_base_material") else m
    out = {"path": m.get_path_name(), "base": base.get_path_name() if base else None}
    for k in ("blend_mode", "two_sided", "shading_model"):
        try:
            out[k] = str(base.get_editor_property(k))
        except Exception as ex:  # noqa: BLE001 - record what the engine said
            out[k] = f"? {type(ex).__name__}"
    return out


def main():
    facts = {}
    for p in unreal.EditorAssetLibrary.list_assets(ROOT, True, False):
        if not any(s in p for s in SCANS) or "/Medium/" not in p:
            continue
        a = unreal.EditorAssetLibrary.find_asset_data(p)
        if str(a.asset_class_path.asset_name) != "StaticMesh":
            continue
        m = unreal.EditorAssetLibrary.load_asset(p)
        ns = m.get_editor_property("nanite_settings")
        slots = [x.get_editor_property("material_interface")
                 for x in m.get_editor_property("static_materials")]
        facts[p] = {"nanite": bool(ns.get_editor_property("enabled")), "lods": m.get_num_lods(),
                    "sections_per_lod": [m.get_num_sections(i) for i in range(m.get_num_lods())],
                    "slots": [mat_facts(x) for x in slots if x]}
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(facts)} meshes", "metrics": facts}, f, indent=1)


main()
