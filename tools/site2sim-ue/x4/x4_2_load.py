#!/usr/bin/env python3
"""x4 steps 1 and 2: what the engine supports, and the four oaks and their wind settings load.

python tools/site2sim-ue/x4/x4_2_load.py, with an editor the kit started (uekit.py editor).
writes .runs/x4/load.json and prints one PASS or FAIL line.
"""
import json
import re
import sys

import x4common as C

LOG_FACTS = (r"LogRHI: Using Default RHI: .*", r"LogRHI: Using Highest Feature Level of .*",
             r"Adapter has \d+MB of dedicated video memory.*", r"Found D3D12 adapter 0: [^(]*",
             r"Max supported Feature Level [^,]*, shader model [\d.]*")


def log_facts(text):
    out = []
    for pat in LOG_FACTS:
        m = re.search(pat, text)
        out.append(m.group(0).strip() if m else f"not found: {pat}")
    return out


def engine_load(folder, names, wind_name):
    import unreal

    pve = unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)
    sup = pve.get_export_support()
    smes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    read = unreal.SystemLibrary.get_console_variable_int_value
    out = {"export_support": {k: sup.get_editor_property(k) for k in
                              ("nanite_supported", "nanite_foliage_supported", "nanite_voxels_supported")},
           "cvars": {c: read(c) for c in ("r.Nanite.Foliage", "r.Nanite.AllowAssemblies", "r.Nanite",
                                          "DynamicWind.Mode")},
           "trees": []}
    for n in names:
        m = unreal.load_asset(f"{folder}/{n}")
        if m is None:
            out["trees"].append({"name": n, "loaded": False})
            continue
        sk = m.get_editor_property("skeleton")
        bones = unreal.AnimPoseExtensions.get_bone_names(sk.get_reference_pose()) if sk else []
        b = m.get_bounds()
        ns = m.get_editor_property("nanite_settings")
        try:
            parts = len(ns.get_editor_property("nanite_assembly_data").get_editor_property("parts"))
        except Exception as e:  # the assembly's fields may be hidden from python
            parts = f"unreadable: {e}"
        lods = smes.get_lod_count(m)
        out["trees"].append({
            "name": n, "loaded": True, "class": m.get_class().get_name(),
            "bones": len(bones), "skeleton": sk.get_name() if sk else None,
            "nanite": ns.get_editor_property("enabled"), "nanite_assembly_parts": parts,
            "lods": lods, "verts_lod0": smes.get_num_verts(m, 0),
            "sections_lod0": smes.get_num_sections(m, 0),
            "material_slots": [str(s.get_editor_property("material_slot_name")) for s in m.materials],
            "materials": [s.get_editor_property("material_interface").get_path_name()
                          if s.get_editor_property("material_interface") else None for s in m.materials],
            "height_cm": round(b.box_extent.z * 2, 1), "width_cm": round(b.box_extent.x * 2, 1),
            "bounds_origin_z_cm": round(b.origin.z, 1),
            "asset_user_data": [a.get_class().get_name()
                                for a in (m.get_editor_property("asset_user_data") or [])],
        })
    w = unreal.load_asset(f"{folder}/{wind_name}")
    out["wind_settings"] = {"loaded": w is not None, "class": w.get_class().get_name() if w else None}
    return out


def main():
    t = C.tuning()
    with C.session() as s:
        out = C.call_engine(s, "x4_2_load", "engine_load", t["oak_folder"], t["trees"], t["wind_settings"])
    log = (C.ROOT / "ue/Saved/Logs/Site2Sim.log").read_text(encoding="utf-8", errors="replace")
    out["log_facts"] = log_facts(log)
    used, total = C.gpu_memory_mb()
    out["gpu_memory_mb"] = {"used": used, "total": total}
    C.write_json("load.json", out)
    print(json.dumps(out, indent=2))
    bad = [tr["name"] for tr in out["trees"] if not tr["loaded"]]
    ok = not bad and out["wind_settings"]["loaded"]
    print(f"{'PASS' if ok else 'FAIL'} x4 load - {4 - len(bad)} of 4 trees, wind settings "
          f"{'loaded' if out['wind_settings']['loaded'] else 'missing'}, "
          f"nanite foliage supported {out['export_support']['nanite_foliage_supported']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
