"""runs the scatter graph on a built level and saves what it made. run by `uekit.py run --form editor`.

env: S2S_LEVEL (the level), S2S_SCATTER_PARAMS (optional, a JSON object of graph parameters to set on the
volume first, for a scratch run), S2S_SCATTER_TIMEOUT_SEC (optional).
a PCG graph only runs while the editor ticks, and a commandlet does not tick, so this is its own editor
process (route A of lane 2d's step 1, in a second process). it starts the run, waits on the editor's tick
for the PCG subsystem's result, counts the instances per class, saves, writes the sentinel and quits.
"""

import json
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site2sim_build import common, scatter_dump  # noqa: E402
from site2sim_build import scatter_graph as G  # noqa: E402
from site2sim_build import scatter_rules as R  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

state = {"out": {}, "t0": time.perf_counter(), "handle": None, "done": False}


def finish(error):
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(state["handle"])
    out = state["out"]
    out["error"], out["total_sec"] = error, round(time.perf_counter() - state["t0"], 2)
    c = out.get("counts", {})
    note = (f"scatter generated: {sum(c.values())} instances in {len(c)} classes in {out.get('generate_sec')} s"
            if not error else f"scatter generate failed: {error}")
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": out}, f, indent=2)
    # the editor quits with exit 0 either way, so a caller reads the note: it starts "scatter generate failed"
    if error:
        unreal.log_error(note)
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def field(result, name):
    try:
        return result.get_editor_property(name)
    except Exception:  # noqa: BLE001 - some async result fields are read only to python
        return getattr(result, name)


def done(result):
    out = state["out"]
    out["generate_sec"] = round(time.perf_counter() - state["t_gen"], 2)
    err = str(field(result, "error") or "")
    out["pcg_error"] = err
    out["pcg_messages"] = str(field(result, "value") or "")[:3000]
    if err:
        raise RuntimeError(f"the graph run failed: {err}")
    rows, facts = scatter_dump.read(state["volumes"])
    out["counts"] = R.counts(rows)
    out["components"] = facts
    ed = unreal.EditorLoadingAndSavingUtils
    out["dirty"] = [str(p.get_name()) for p in list(ed.get_dirty_map_packages()) + list(ed.get_dirty_content_packages())]
    t = time.perf_counter()
    # map packages only: loading a fab mesh can dirty its material, and the installed assets are not ours
    out["save_dirty_packages"] = ed.save_dirty_packages(True, False)
    out["save_sec"] = round(time.perf_counter() - t, 2)


def tick(_dt):
    if state["done"]:
        return
    try:
        if field(state["result"], "is_complete"):
            done(state["result"])
            finish(None)
        elif time.perf_counter() - state["t_gen"] > state["timeout"]:
            finish(f"the graph did not finish in {state['timeout']} s")
    except Exception as ex:  # report what broke, then fail the run
        state["out"]["traceback"] = traceback.format_exc()[-2000:]
        finish(f"{type(ex).__name__}: {ex}")


def start():
    level = os.environ["S2S_LEVEL"]
    out = state["out"]
    out["level"] = level
    state["timeout"] = float(os.environ.get("S2S_SCATTER_TIMEOUT_SEC", T.SCATTER_GENERATE_TIMEOUT_SEC))
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not lvl.load_level(level):
        raise RuntimeError(f"load_level failed for {level}")
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    guids = [d.get_editor_property("guid") for d in descs]
    if guids:
        unreal.WorldPartitionBlueprintLibrary.load_actors(guids)
    out["actor_descs"] = len(guids)
    vols = scatter_dump.volumes()
    if len(vols) != 1:
        raise RuntimeError(f"want one scatter volume tagged {common.tag('step_scatter')}, found {len(vols)}")
    state["volumes"] = vols
    params = os.environ.get("S2S_SCATTER_PARAMS")
    if params:
        G.tool("SetGraphInstanceParams", vols[0], params)
        out["params_set"] = json.loads(params)
    comp = vols[0].get_component_by_class(unreal.PCGComponent)
    state["t_gen"] = time.perf_counter()
    state["result"] = G.tool("ExecuteGraphInstance", comp)
    # -ExecutePythonScript quits the editor once the script returns, unless the script asks to stay
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    state["handle"] = unreal.register_slate_post_tick_callback(tick)


try:
    start()
except Exception as ex:  # report what broke, then fail the run
    state["out"]["traceback"] = traceback.format_exc()[-2000:]
    finish(f"{type(ex).__name__}: {ex}")
