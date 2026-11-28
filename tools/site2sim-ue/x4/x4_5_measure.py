#!/usr/bin/env python3
"""x4 step 5: frame time, the GPU's share and video memory at each count, from two fixed poses.

python tools/site2sim-ue/x4/x4_5_measure.py [--counts 1000,10000,47870] [--mode-at-max],
with an editor the kit started and step 3's levels. no pass limit (D-010): this records, it does not judge.
how each number is read:
- frame ms and GPU ms: the engine's CSV profiler (csvprofile start/stop) over the editor's level viewport,
  moved to the pose. its FrameTime and GPUTime columns, averaged over the frames of the window.
- frame ms cross check: the editor's own tick delta from a slate post tick callback over the same window.
- video memory: nvidia-smi's memory.used for the whole card, read in the middle of the window, minus the
  card's use before the editor started (gpu_baseline.txt).
writes .runs/x4/measure.json, prints one PASS line when every window gave numbers.
"""
import argparse
import json
import sys

import x4common as C

COLUMNS = ("FrameTime", "GameThreadTime", "RenderThreadTime", "RHIThreadTime", "GPUTime",
           "GPUMem/LocalUsedMB", "GPUMem/LocalBudgetMB", "GPUSceneInstanceCount")


def mean(xs):
    return round(sum(xs) / len(xs), 3) if xs else None


def csv_means(lines):
    """mean of FrameTime, GPUTime and the thread times from a CSV profiler file's lines."""
    import csv

    rows = list(csv.reader(lines))
    head = rows[0]
    want = [c for c in head if c in COLUMNS]
    idx = {c: head.index(c) for c in want}
    vals = {c: [] for c in want}
    n = 0
    ft = head.index("FrameTime")
    for r in rows[1:]:
        if len(r) < len(head) or not r[ft].replace(".", "", 1).isdigit():
            continue  # the header repeated at the end and the metadata row
        n += 1
        for c, i in idx.items():
            try:
                vals[c].append(float(r[i]))
            except (ValueError, IndexError):
                pass
    return {"frames": n, **{c: mean(v) for c, v in vals.items()}}


# engine side, runs inside the editor

async def engine_measure(level, pose, perf_cvars, warmup, seconds, extra_cvars):
    import asyncio
    import glob
    import os
    import time

    import unreal

    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None or world.get_path_name().split(".")[0] != level:
        if not lvl.load_level(level):
            raise RuntimeError(f"load_level failed for {level}")
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # the editor's background throttle setting has no python class in 5.9, the t.IdleWhenNotForeground
    # cvar in perf_cvars is what is left
    for c in [*perf_cvars, *extra_cvars]:
        unreal.SystemLibrary.execute_console_command(world, c)
    # a level viewport that is not realtime draws the scene only when something changes
    lvl.editor_set_viewport_realtime(True)
    loc, rot = pose["location"], pose["rotation"]
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(loc["x"], loc["y"], loc["z"]), unreal.Rotator(roll=rot["roll"], pitch=rot["pitch"],
                                                                     yaw=rot["yaw"]))
    await asyncio.sleep(warmup)
    csv_dir = os.path.join(unreal.Paths.project_saved_dir(), "Profiling", "CSV")
    before = set(glob.glob(os.path.join(csv_dir, "*.csv")))
    deltas = []
    handle = unreal.register_slate_post_tick_callback(lambda dt: deltas.append(dt))
    unreal.SystemLibrary.execute_console_command(world, "csvprofile start")
    t0 = time.perf_counter()
    await asyncio.sleep(seconds / 2)
    p = await asyncio.create_subprocess_exec("nvidia-smi", "--query-gpu=memory.used",
                                             "--format=csv,noheader,nounits",
                                             stdout=asyncio.subprocess.PIPE)
    vram = int((await p.communicate())[0].decode().strip().splitlines()[0])
    await asyncio.sleep(seconds / 2)
    unreal.SystemLibrary.execute_console_command(world, "csvprofile stop")
    wall = time.perf_counter() - t0
    unreal.unregister_slate_post_tick_callback(handle)
    new = []
    for _ in range(40):  # the profiler writes its file a few frames after stop
        await asyncio.sleep(0.25)
        new = sorted(set(glob.glob(os.path.join(csv_dir, "*.csv"))) - before, key=os.path.getmtime)
        if new:
            await asyncio.sleep(1.0)
            break
    lines = open(new[-1], encoding="utf-8", errors="replace").read().splitlines() if new else []
    return {"csv": os.path.basename(new[-1]) if new else None, "csv_lines": lines, "vram_used_mb": vram,
            "tick_ms": [round(d * 1000, 3) for d in deltas], "wall_sec": round(wall, 2)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--counts")
    ap.add_argument("--parse-only", action="store_true", help="read the last run's csv files again")
    ap.add_argument("--mode-at-max", action="store_true",
                    help="also measure DynamicWind.Mode 0 at the top count")
    args = ap.parse_args(argv)
    t = C.tuning()
    counts = [int(c) for c in args.counts.split(",")] if args.counts else t["counts"]
    pj = json.loads((C.out_dir() / "poses.json").read_text(encoding="utf-8"))
    poses = {p["name"]: p for p in pj["poses"]}
    base = int((C.out_dir() / "gpu_baseline.txt").read_text().split()[0])
    m = t["measure"]
    wind = ["DynamicWind.Mode 1", f"DynamicWind.OverrideSpeed {t['wind']['speed_mps']}",
            f"DynamicWind.OverrideAmplitude {t['wind']['amplitude']}"]
    runs = [(n, name, "force", wind) for n in counts for name in ("ground", "high")]
    if args.mode_at_max:
        cheap = ["DynamicWind.Mode 0", *wind[1:]]
        runs += [(max(counts), name, "parametric", cheap) for name in ("ground", "high")]
    out, fails = [], []
    if args.parse_only:
        old = json.loads((C.out_dir() / "measure.json").read_text(encoding="utf-8"))["rows"]
        csv_dir = C.ROOT / "ue/Saved/Profiling/CSV"
        for r in old:
            lines = (csv_dir / r["csv"]).read_text(encoding="utf-8", errors="replace").splitlines()
            r.update(csv_means(lines))
            out.append(r)
            if not r.get("frames"):
                fails.append(f"{r['count']} {r['pose']} {r['wind_mode']}: no csv frames")
        runs = []
    with C.session() as s:
        for n, name, mode, extra in runs:
            r = C.call_engine(s, "x4_5_measure", "engine_measure", f"{t['level']}_{n}", poses[name],
                              t["perf_cvars"], m["warmup_sec"], m["seconds"], extra)
            stats = csv_means(r.pop("csv_lines")) if r["csv"] else {}
            ticks = r.pop("tick_ms")
            row = {"count": n, "pose": name, "wind_mode": mode, **r, **stats,
                   "tick_mean_ms": mean(ticks), "ticks": len(ticks),
                   "vram_over_baseline_mb": r["vram_used_mb"] - base}
            out.append(row)
            print(json.dumps(row))
            if not stats.get("frames"):
                fails.append(f"{n} {name} {mode}: no csv frames")
    C.write_json("measure.json", {"baseline_vram_mb": base, "rows": out})
    note = "; ".join(f"{r['count']} {r['pose']} {r['wind_mode']}: frame {r.get('FrameTime')} ms, "
                     f"gpu {next((v for k, v in r.items() if k.startswith('GPUTime')), None)} ms, "
                     f"vram {r['vram_used_mb']} MB" for r in out)
    print(f"{'PASS' if not fails else 'FAIL'} x4 measure - {note}{' | ' + '; '.join(fails) if fails else ''}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
