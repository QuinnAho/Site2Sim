"""thin runner for the site2sim build steps, run inside unreal by `uekit.py run`.

env: S2S_PACKAGE (the site package folder), S2S_LEVEL (e.g. /Game/Sites/hocking_hills/hocking_hills),
S2S_STEPS (optional, comma separated step names, default DEFAULT_STEPS in order), S2S_CODE_FROM_OUT
(optional, a json file to write the folder site2sim_build was imported from), S2S_TUNING (optional, a JSON
object of tuning names this build sets, tuning_override.py).
each step first clears what an earlier run of it made, then builds. the sentinel gets what each step
made and seconds per call, and the run fails when a step fails.
"""

import importlib
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site2sim_build  # noqa: E402
from site2sim_build import DEFAULT_STEPS, STEPS, common, tuning, tuning_override  # noqa: E402

# a worktree's build runs in the main checkout's project, whose own plugin folder is on the engine's path
# too. this says which copy of the steps really ran, so s2sue can refuse the wrong one
CODE_FROM = os.path.dirname(os.path.abspath(site2sim_build.__file__))


def main():
    package, level = os.environ["S2S_PACKAGE"], os.environ["S2S_LEVEL"]
    steps = [s for s in os.environ.get("S2S_STEPS", ",".join(DEFAULT_STEPS)).split(",") if s]
    out = {"runner": "site2sim_build", "package": package, "level": level, "steps": steps,
           "code_from": CODE_FROM}
    where = os.environ.get("S2S_CODE_FROM_OUT")
    if where:
        with open(where, "w", encoding="utf-8") as f:
            json.dump({"code_from": CODE_FROM}, f)
    error, t0 = None, time.perf_counter()
    ctx = None
    try:
        overrides = tuning_override.parse(os.environ.get("S2S_TUNING"))
        out["tuning_set"] = tuning_override.apply(tuning, overrides)
        # names worked out from other names follow the overrides, an explicit one wins
        out["tuning_derived"] = tuning_override.derive(tuning, overrides)
        unknown = [s for s in steps if s not in STEPS]
        if unknown:
            raise RuntimeError(f"unknown steps {unknown}, known {list(STEPS)}")
        ctx = common.Context(package, level)
        out["build_schema_version"] = ctx.build.get("schema_version")
        out["level_was"] = common.open_level(ctx)
        mods = [importlib.import_module(f"site2sim_build.{s}") for s in steps]
        # clear every step's actors first and save, then delete the asset folders: deleting a folder
        # collects garbage, which drops deleted actors' pending packages, so a save after it would leave
        # their files on disk (two steps that clear, step_scatter's volume and step_ground_material's
        # folder, did that, lane 2d)
        for s in reversed(steps):
            mod = mods[steps.index(s)]
            out[f"cleared:{s}"] = common.clear(ctx, s, False)
            # a module that takes another's place in its slot clears what that one made too
            for other in getattr(mod, "REPLACES", ()):
                out[f"cleared:{other}"] = common.clear(ctx, other, False)
        if any(c["actors"] for k, c in out.items() if k.startswith("cleared:")):
            common.save(ctx)
            out["saved_after_clear"] = dict(ctx.out)
        for s, mod in zip(steps, mods):
            if getattr(mod, "CLEAR_FOLDER", False):
                out[f"cleared_folder:{s}"] = common.clear(ctx, s, True)["folder_deleted"]
        for s, mod in zip(steps, mods):
            ctx.timed(s, mod.run, ctx)
        common.save(ctx)
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-2000:]
    if ctx is not None:
        out.update(made=ctx.out, seconds=ctx.seconds)
    out["error"], out["total_sec"] = error, round(time.perf_counter() - t0, 2)
    note = f"built {level} ({', '.join(steps)})" if not error else f"build failed: {error}"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": out}, f, indent=2)
    if error:
        raise RuntimeError(note)


main()
