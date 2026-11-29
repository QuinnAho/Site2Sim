"""lane 2d step 6 probe, runs inside unreal: can a script make a landscape grass type and the material's
grass output that feeds it? makes both in a scratch folder, reports what each call said, saves nothing.

env: S2D_MESH (an installed grass mesh). the sentinel records every step's outcome, and the run fails when
either part cannot be made.
"""
import json
import os
import traceback

import unreal


def step(out, name, fn):
    try:
        out[name] = repr(fn())[:300]
        return True
    except Exception as ex:  # noqa: BLE001 - the probe records what the engine said
        out[name] = f"FAILED {type(ex).__name__}: {ex}"[:400]
        return False


def main():
    out = {}
    folder = "/Game/Sites/_probe/s2d_grass"
    mesh = unreal.EditorAssetLibrary.load_asset(os.environ["S2D_MESH"])
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    gt = {}
    ok = step(out, "grass_type", lambda: gt.setdefault("a", tools.create_asset(
        "LGT_probe", folder, unreal.LandscapeGrassType, unreal.LandscapeGrassTypeFactory())))
    if ok and gt.get("a") is not None:
        v = unreal.GrassVariety()
        ok &= step(out, "variety_mesh", lambda: v.set_editor_property("grass_mesh", mesh))
        ok &= step(out, "variety_density",
                   lambda: v.set_editor_property("grass_density", unreal.PerPlatformFloat(1.0)))
        ok &= step(out, "set_varieties", lambda: gt["a"].set_editor_property("grass_varieties", [v]))
        ok &= step(out, "read_back", lambda: len(gt["a"].get_editor_property("grass_varieties")))
    mat = tools.create_asset("M_probe_grass", folder, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    node = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeGrassOutput, 0, 0)
    out["grass_output_node"] = repr(node)
    out["has_grass_input_struct"] = hasattr(unreal, "GrassInput")
    ok2 = step(out, "grass_types_read", lambda: node.get_editor_property("grass_types"))
    if hasattr(unreal, "GrassInput"):
        def set_types():
            gi = unreal.GrassInput()
            gi.set_editor_property("name", "grass")
            gi.set_editor_property("grass_type", gt.get("a"))
            node.set_editor_property("grass_types", [gi])
            return node.get_editor_property("grass_types")
        ok2 &= step(out, "grass_types_set", set_types)
    else:
        ok2 = False
    out["made_grass_type"], out["made_grass_output"] = bool(ok), bool(ok2)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": f"grass type {'made' if ok else 'not made'}, grass output "
                           f"{'set' if ok2 else 'not set'}", "metrics": out}, f, indent=1)


try:
    main()
except Exception:  # report what broke
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": "grass probe failed", "metrics": {"traceback": traceback.format_exc()[-1500:]}}, f)
    raise
