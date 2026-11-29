"""lane 2e step 7, runs inside a fresh editor (`uekit.py run --form editor`): read the console variables
the terrain step sets for the landscape merge (tuning.LANDSCAPE_MERGE_CVARS) and where each value came from.

the value comes from the console manager. its source is the "LastSetBy" the engine prints when a variable's
name is run as a console command (ConsoleManager.cpp), read back from this run's own log after a FLUSHLOG.
the run fails when a value is not tuning's, or when it was not set by an ini file. both go to the sentinel.
"""

import json
import os
import re
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from site2sim_build import tuning as T  # noqa: E402


def log_path():
    m = re.search(r'-abslog="?([^"\s]+)', unreal.SystemLibrary.get_command_line(), re.IGNORECASE)
    return m.group(1) if m else None


def source_of(name, path):
    """the LastSetBy the engine printed for name, read from the log, or None."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, name)
    unreal.SystemLibrary.execute_console_command(world, "FLUSHLOG")
    if not path or not os.path.isfile(path):
        return None, None
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [ln for ln in f if f"{name} = " in ln and "LastSetBy:" in ln]
    if not lines:
        return None, None
    line = lines[-1].strip()
    return line.split("LastSetBy:", 1)[1].strip(), line


def main():
    out, problems = {"cvars": {}}, []
    try:
        path = log_path()
        out["log"] = path
        for name, want in T.LANDSCAPE_MERGE_CVARS.items():
            got = unreal.SystemLibrary.get_console_variable_int_value(name)
            src, line = source_of(name, path)
            out["cvars"][name] = {"value": got, "want": want, "set_by": src, "line": line}
            if got != want:
                problems.append(f"{name} reads {got}, want {want} (set by {src})")
            elif not src or "ini" not in src.lower():
                problems.append(f"{name} reads {got} but was set by {src}, not an ini file")
    except Exception as ex:  # report what broke, then fail the run
        problems.append(f"{type(ex).__name__}: {ex}")
        out["traceback"] = traceback.format_exc()[-2000:]
    parts = ", ".join(f"{k} = {v['value']} set by {v['set_by']}" for k, v in out["cvars"].items())
    note = f"{'PASS' if not problems else 'FAIL'} editor setting: {parts or 'nothing read'}"
    if problems:
        note += "; " + "; ".join(problems)
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": out}, f, indent=2)
    print(note, flush=True)
    if problems:
        unreal.log_error(note)
        raise RuntimeError(note)


main()
