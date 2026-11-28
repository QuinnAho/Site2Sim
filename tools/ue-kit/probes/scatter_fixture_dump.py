"""lane 2d step 1, process three: reload the fixture level in a fresh commandlet and dump every scatter
instance with the step's own reader. env: UEKIT_LEVEL, S2D_DUMP_OUT."""

import json
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from landscape_common import write_sentinel  # noqa: E402
from site2sim_build import scatter_dump  # noqa: E402
from site2sim_build import scatter_rules as R  # noqa: E402

out, error = {}, None
try:
    level = os.environ["UEKIT_LEVEL"]
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(level):
        raise RuntimeError(f"load_level failed for {level}")
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs])
    rows, facts = scatter_dump.read(scatter_dump.volumes())
    out["counts"], out["components"] = R.counts(rows), facts
    with open(os.environ["S2D_DUMP_OUT"], "w", encoding="utf-8") as f:
        json.dump(rows, f)
except Exception as ex:  # report what broke, then fail the run
    error = f"{type(ex).__name__}: {ex}"
    out["traceback"] = traceback.format_exc()[-1500:]
write_sentinel({"note": error or f"dumped {out.get('counts')}", "metrics": out})
if error:
    raise RuntimeError(error)
