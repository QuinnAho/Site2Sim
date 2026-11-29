"""lane 2e step 8, the second process: load a level the tree step built, with every world partition actor,
and write the trees judge's dump (trees_judge.py) through the step's own reader. judges nothing.

env: S2S_LEVEL, S2S_PACKAGE (for the variants' paths in build.json), S2S_TREES_OUT (the dump's path).
"""

import json
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from site2sim_build import tree_rules, trees_dump  # noqa: E402

TRACE_TOP_CM, TRACE_BOTTOM_CM = 1_000_000.0, -1_000_000.0


def main():
    level, out_path = os.environ["S2S_LEVEL"], os.environ["S2S_TREES_OUT"]
    with open(os.path.join(os.environ["S2S_PACKAGE"], "unreal", "build.json"), encoding="utf-8") as f:
        build = json.load(f)
    metrics, error = {}, None
    try:
        if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(level):
            raise RuntimeError(f"load_level failed for {level}")
        descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
        unreal.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs])
        metrics["actor_descs"] = len(descs)
        inst, facts, hit_by = trees_dump.read(TRACE_TOP_CM, TRACE_BOTTOM_CM)
        paths = {v: a["path"] for v, a in tree_rules.variants(build["trees"]).items()}
        dump = {"bounds_m": trees_dump.bounds_m(paths), "instances": inst}
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(dump, f)
        metrics.update(instances=len(inst), components=facts, trace_hits=hit_by, bounds_m=dump["bounds_m"])
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        metrics["traceback"] = traceback.format_exc()[-2000:]
    note = f"dumped {metrics.get('instances')} trees" if not error else f"trees dump failed: {error}"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": metrics}, f, indent=2)
    if error:
        raise RuntimeError(note)


main()
