"""lane gg part f: the colour controls of the part meshes' materials, read only. runs as `uekit.py run`
(commandlet). env GG_MESHES is a JSON list of mesh paths. the sentinel lists, per slot material, its parent
chain and its scalar and vector parameters with their values, so a tint can be picked from the scans' own
settings. nothing is saved."""

import json
import os

import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def chain(m):
    out = []
    while m is not None:
        out.append(m.get_path_name())
        m = m.get_editor_property("parent") if isinstance(m, unreal.MaterialInstance) else None
    return out


def params(mi):
    sc = {str(n): round(MEL.get_material_instance_scalar_parameter_value(mi, n), 4)
          for n in MEL.get_scalar_parameter_names(mi)}
    vc = {}
    for n in MEL.get_vector_parameter_names(mi):
        c = MEL.get_material_instance_vector_parameter_value(mi, n)
        vc[str(n)] = [round(c.r, 4), round(c.g, 4), round(c.b, 4), round(c.a, 4)]
    sw = {str(n): bool(MEL.get_material_instance_static_switch_parameter_value(mi, n))
          for n in MEL.get_static_switch_parameter_names(mi)}
    return {"scalars": sc, "vectors": vc, "switches": sw}


def main():
    seen, out = set(), []
    for path in json.loads(os.environ["GG_MESHES"]):
        m = EAL.load_asset(path)
        for sm in m.get_editor_property("static_materials"):
            mi = sm.get_editor_property("material_interface")
            if mi is None or mi.get_path_name() in seen:
                continue
            seen.add(mi.get_path_name())
            row = {"mesh": path, "slot": str(sm.get_editor_property("material_slot_name")),
                   "chain": chain(mi), "blend": str(mi.get_blend_mode())}
            if isinstance(mi, unreal.MaterialInstance):
                row.update(params(mi))
            out.append(row)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"{len(out)} materials read", "metrics": out}, f, indent=1)


main()
