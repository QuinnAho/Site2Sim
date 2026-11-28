"""x4: runs inside an editor started by `uekit.py run --form editor`. the start itself compiles the global
shaders into the cache, this loads the four oaks so their meshes and materials build too, then quits."""
import json
import os

import unreal

FOLDER = "/Game/Megaplant_Library/Tree_English_Oak/Tree_English_Oak_Forest_01"
NAMES = [f"Tree_English_Oak_Forest_01_{v}" for v in "ABCD"]

loaded = [n for n in NAMES if unreal.load_asset(f"{FOLDER}/{n}") is not None]
sup = unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem).get_export_support()
with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
    json.dump({"note": f"warm: {len(loaded)} oaks loaded, nanite foliage supported "
                       f"{sup.get_editor_property('nanite_foliage_supported')}",
               "metrics": {"loaded": loaded}}, f)
unreal.SystemLibrary.quit_editor()
