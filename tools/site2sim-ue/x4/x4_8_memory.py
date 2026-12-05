#!/usr/bin/env python3
"""x4 step 8: what holds video memory on the tree levels. measures, does not judge, the build does not change.

python tools/site2sim-ue/x4/x4_8_memory.py [--dry] [--summarize <stamp>]
needs an editor the kit started (x4_start.py editor), and a GPU nobody else is using. --dry prints the plan
and touches nothing. --summarize re-parses a saved run folder with no editor.

for each level (92,020 trees first, it was never measured, then 47,520), each pose, with
r.InstancedSkinnedMeshes.ForceRefPose set to each value of ref_pose_modes in x4.json, default [0] only.
the value 1 is possible by editing that list, but toggling it at 47,520 skinned instances crashed 5.9.0 on
2026-12-05 with the assertion in SkinningSceneExtension.h, ObjectSpaceBufferOffset == INDEX_NONE ||
ObjectSpaceBufferOffset <= (1 << 22) - 1.
if the engine dies mid-run the finished runs are still summarized
and the exit code is 1, with a line naming the run it died in.
1. load the level and every World Partition actor (the trees sit in spatially loaded tile actors, a bare
   load_level loads none), the way s2sue.py's FRAME_SCRIPT does. the count is saved in gpu.json.
2. draw the scene: one warm-up capture_frame at the pose through the frames verb's route (the editor's own
   level viewport does not draw, that route does), a settle, then a second capture kept in the run folder as
   capture.json and the image, the proof the trees were on screen.
3. x4_5's engine_measure (CSV profiler, GPUMem/LocalUsedMB, GPUSceneInstanceCount).
4. the commands below, and save each command's slice of the editor log to
.runs/x4/memory/<stamp>/<level>/<pose>/refpose<mode>/<command>.txt. ForceRefPose is set back to 0 at the end.

the guard: a run whose scene instance count (the larger of GPUSceneInstanceCount and the skinning stat's
Num Primitives) is under the level's tree count fails with an "empty scene" line, and then a DynamicWind
filter that matched 0 resources is no gap, it is reported as "0 matched". one unfiltered
rhi.DumpResourceMemory <rhi_top_all> lists the largest resources of any name, to read the real owners.

how each command's output reaches a file (no screen reading):
- stat dumpframe, stat dumpnonframe: UE_LOGF(LogStats, Log, ...) in Core/Private/Stats/StatsCommand.cpp
  (DumpHistoryFrame line 271-, DumpNonFrame line 336-), value text from FStatsUtils::DebugPrint,
  Core/Private/Stats/StatsData.cpp:1863. The group itself must be on (`stat <Group>`), it draws on screen
  and writes nothing to the log, the dump commands are what write to the log.
- rhi.DumpResourceMemory: BufferedOutput.CategorizedLogf, then RedirectTo(OutputDevice), RHI/Private/RHI.cpp
  lines 896-1048 and 1054-1112. Only under RHI_ENABLE_RESOURCE_INFO (RHI.cpp:548 to 1147).
- rhi.DumpMemory: OutputDevice.Logf, RHI.cpp:101-130, only under #if STATS, and it lists only the RHI stat
  group's memory stats.
- execute_console_command goes through ProcessUserConsoleInput(*Command, *GLog, World)
  (Engine/Private/KismetSystemLibrary.cpp:577), so every output device above is the log.
the host reads ue/Saved/Logs/<project>.log from the size it had before the command.
MB in the engine's own text is MiB (divided by 1024*1024), and this file keeps it as MiB.
"""
import argparse
import json
import re
import sys
import time

import x4common as C

kitmcp = C.kitmcp

MEM_KEY = "GPUMem/LocalUsedMB"
INSTANCE_KEY = "GPUSceneInstanceCount"
FRAME_CFG_KEYS = ("frame_route", "frame_settle_frames", "frame_settle_sec", "frame_ray_tracing")

# one stat line as DebugPrint writes it: "<value>  -  <description> - <short name> - <group> - <category>"
STAT_LINE = re.compile(r"(?:Log\w+:\s+|^\s*)(-?\d[\d.]*)(MB|ms)?(?:\s*\(\s*\d+\))?\s+-\s+(.+?)\s*$")
RHI_ENTRY = re.compile(r"Name: (.*?) - Type: (.*?) - Size: ([\d.]+) MB - Flags: (.*?) - Owner: (.*?)\s*$")
RHI_SHOWN = re.compile(r"Shown (-?\d+) entries(?: with name (.*?))?\. Size: ([\d.]+)/([\d.]+) MB")
RHI_TOTAL = re.compile(r"Total tracked resource size: ([\d.]+) MB")
RHI_COUNTS = re.compile(r"Tracked RHIResources \((\d+) total with info, (\d+) total tracked\)")
DUMPMEM_TOTAL = re.compile(r"([\d.]+)MB total")


def parse_stat_lines(text):
    """stat dump text to a list of {value, unit, desc, group}. value is a float, MB values stay MiB."""
    out = []
    for line in text.splitlines():
        m = STAT_LINE.search(line)
        if not m:
            continue
        parts = [p.strip() for p in m.group(3).split(" - ")]
        group = next((p for p in parts if p.startswith("STATGROUP_")), None)
        out.append({"value": float(m.group(1)), "unit": m.group(2), "desc": parts[0], "group": group})
    return out


def stat_values(text, group=None):
    """description to value, for the lines of one stat group (name without the STATGROUP_ prefix)."""
    want = f"STATGROUP_{group}" if group else None
    return {r["desc"]: r["value"] for r in parse_stat_lines(text) if want is None or r["group"] == want}


def parse_rhi_resources(text):
    """rhi.DumpResourceMemory text: matched count, listed sum, and the Shown line's sizes in MiB."""
    entries = [{"name": m.group(1), "type": m.group(2), "mib": float(m.group(3)), "owner": m.group(5)}
               for m in map(RHI_ENTRY.search, text.splitlines()) if m]
    shown = next((m for m in map(RHI_SHOWN.search, text.splitlines()) if m), None)
    total = next((m for m in map(RHI_TOTAL.search, text.splitlines()) if m), None)
    counts = next((m for m in map(RHI_COUNTS.search, text.splitlines()) if m), None)
    return {
        "listed": len(entries),
        "listed_mib": round(sum(e["mib"] for e in entries), 3),
        "matched": int(shown.group(1)) if shown else None,
        "shown_mib": float(shown.group(3)) if shown else None,
        "of_total_mib": float(shown.group(4)) if shown else None,
        "all_tracked_mib": float(total.group(1)) if total else None,
        "tracked_resources": int(counts.group(2)) if counts else None,
        "top": sorted(entries, key=lambda e: -e["mib"])[:5],
    }


def parse_dump_memory(text):
    """rhi.DumpMemory text: the RHI stat group's memory items and the total, MiB."""
    total = next((m for m in map(DUMPMEM_TOTAL.search, text.splitlines()) if m), None)
    items = {r["desc"]: r["value"] for r in parse_stat_lines(text) if r["unit"] == "MB"}
    return {"items": items, "total_mib": float(total.group(1)) if total else None}


def commands(m):
    """the ordered (file name, console command) list for one pose."""
    cmds = [("skinning_dumpframe", "stat dumpframe -ms=0"),
            ("nanite_dumpnonframe", "stat dumpnonframe NaniteStreaming")]
    for o in m["owners"]:
        cmds.append((f"rhi_{o}_list", f"rhi.DumpResourceMemory {m['rhi_show']} Name={o}"))
        cmds.append((f"rhi_{o}_summary", f"rhi.DumpResourceMemory summary Name={o}"))
    cmds.append(("rhi_top_all", f"rhi.DumpResourceMemory {m['rhi_top_all']}"))
    cmds.append(("rhi_dumpmemory", "rhi.DumpMemory"))
    return cmds


def scene_count(gpu, skin):
    """the larger of the GPU scene's instance count and the skinning stat's primitives, or None."""
    vals = [v for v in (gpu.get(INSTANCE_KEY), skin.get("Num Primitives")) if v is not None]
    return max(vals) if vals else None


def guard_fail(count, trees):
    """None when the scene holds at least the level's trees, else the plain failure line."""
    if count is None:
        return "empty scene: no scene instance count was read"
    if count < trees:
        return f"empty scene: {count:g} instances in the GPU scene, the level has {trees} trees"
    return None


def frame_args(pose, folder, cfg, suffix=""):
    """capture_frame's arguments for a pose, the same shape as s2sue.capture_args."""
    return {"location": pose["location"], "rotation": pose["rotation"], "fov": pose["fov"],
            "mode": pose.get("mode", "Lit"), "width": pose["width"], "height": pose["height"],
            "name": pose["name"] + suffix, "out_dir": str(folder), "route": cfg["frame_route"],
            "settle_frames": cfg["frame_settle_frames"], "ray_tracing": cfg["frame_ray_tracing"]}


def frame_cfg(m):
    """the frames verb's route and settle numbers, read from its own config."""
    c = json.loads((C.ROOT / m["frame_config"]).read_text(encoding="utf-8"))
    return {k: c[k] for k in FRAME_CFG_KEYS}


def parse_run(files, m, guard_ok=False):
    """parsed numbers for one (level, pose, refpose) from its saved slices, plus the names that gave nothing.

    files: command name to text, or missing. guard_ok: the scene held its trees, so a name filter that
    matched 0 resources is a finding (res["zero_matched"]), not a gap.
    """
    res, missing = {}, []
    skin = stat_values(files.get("skinning_dumpframe", ""), "SkinningSceneExtension")
    res["skinning"] = skin
    if not skin:
        missing.append("skinning_dumpframe: no SkinningSceneExtension lines")
    nan = stat_values(files.get("nanite_dumpnonframe", ""), "NaniteStreaming")
    res["nanite"] = nan
    if "Total Pool Size (MB)" not in nan:
        missing.append("nanite_dumpnonframe: no Total Pool Size (MB) line")
    res["rhi_owners"], res["zero_matched"] = {}, []
    for o in m["owners"]:
        lst = parse_rhi_resources(files.get(f"rhi_{o}_list", ""))
        summ = parse_rhi_resources(files.get(f"rhi_{o}_summary", ""))
        res["rhi_owners"][o] = {"mib": summ["shown_mib"], "resources": summ["matched"],
                                "of_all_tracked_mib": summ["of_total_mib"], "top": lst["top"]}
        if summ["shown_mib"] is None:
            missing.append(f"rhi_{o}_summary: no Shown line")
        elif not summ["matched"]:
            if guard_ok:
                res["zero_matched"].append(o)
            else:
                missing.append(f"rhi_{o}_summary: Name={o} matched 0 resources")
        if not lst["listed"] and not (guard_ok and summ["matched"] == 0):
            missing.append(f"rhi_{o}_list: no resource lines")
    top = parse_rhi_resources(files.get("rhi_top_all", ""))
    res["rhi_top_all"] = top["top"]
    if not top["listed"]:
        missing.append("rhi_top_all: no resource lines")
    dm = parse_dump_memory(files.get("rhi_dumpmemory", ""))
    res["rhi_dumpmemory"] = dm
    if dm["total_mib"] is None:
        missing.append("rhi_dumpmemory: no total line")
    return res, missing


def gpu_means(csv_lines):
    """the CSV profiler's Unreal-own video memory columns, mean over the window."""
    import x4_5_measure as M

    return M.csv_means(csv_lines) if csv_lines else {}


# engine side, runs inside the editor

async def engine_load_actors(level):
    """load the level and every World Partition actor, as s2sue.py's FRAME_SCRIPT does. returns the count."""
    import asyncio as aio

    import unreal

    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None or world.get_path_name().split(".")[0] != level:
        if not lvl.load_level(level):
            raise RuntimeError(f"load_level failed for {level}")
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    guids = [d.get_editor_property("guid") for d in descs]
    if guids:
        unreal.WorldPartitionBlueprintLibrary.load_actors(guids)
    await aio.sleep(1.0)
    return len(guids)


async def engine_command(cmd, wait_sec):
    import asyncio as aio

    import unreal

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, cmd)
    await aio.sleep(wait_sec)
    return True


def read_log_from(path, offset, polls, poll_sec):
    """bytes of the log after offset, once its size stops growing."""
    last, same = -1, 0
    while same < polls:
        size = path.stat().st_size if path.exists() else 0
        same = same + 1 if size == last else 0
        last = size
        time.sleep(poll_sec)
    with open(path, "rb") as f:
        f.seek(offset)
        return f.read(max(0, last - offset)).decode("utf-8", errors="replace")


def plan(t, stamp):
    m = t["memory"]
    root = C.ROOT / m["runs_dir"] / stamp
    rows = []
    for lv in m["levels"]:
        for mode in m["ref_pose_modes"]:
            for pose in m["poses"]:
                d = root / lv["name"] / pose / f"refpose{mode}"
                rows.append((lv, pose, mode, d))
    return m, root, rows


def summarize(t, root, skip_unrun=False):
    m = t["memory"]
    out, fails = {"levels": {}}, []
    meta = json.loads((root / "run.json").read_text(encoding="utf-8")) if (root / "run.json").exists() else {}
    out["card_before_editor_mb"] = meta.get("card_before_editor_mb")
    for lv in m["levels"]:
        lvl = out["levels"].setdefault(lv["name"], {"trees": lv["trees"], "poses": {}})
        for pose in m["poses"]:
            for mode in m["ref_pose_modes"]:
                d = root / lv["name"] / pose / f"refpose{mode}"
                if skip_unrun and not d.exists():
                    continue
                files = {f.stem: f.read_text(encoding="utf-8", errors="replace") for f in d.glob("*.txt")} \
                    if d.exists() else {}
                gpf = d / "gpu.json"
                gp = json.loads(gpf.read_text(encoding="utf-8")) if gpf.exists() else {}
                skin = stat_values(files.get("skinning_dumpframe", ""), "SkinningSceneExtension")
                empty = guard_fail(scene_count(gp, skin), lv["trees"])
                res, missing = parse_run(files, m, guard_ok=empty is None)
                if empty:
                    missing.insert(0, empty)
                res["actors_loaded"] = gp.get("actors_loaded")
                res["card_at_pose_mb"] = gp.get("vram_used_mb")
                res["unreal_local_used_mb"] = gp.get(MEM_KEY)
                if res["unreal_local_used_mb"] is None:
                    missing.append(f"gpu: no {MEM_KEY} in the CSV profiler file")
                if res["card_at_pose_mb"] is None:
                    missing.append("gpu: no nvidia-smi reading")
                tag = f"{lv['name']} {pose} refpose{mode}"
                fails += [f"{tag} {x}" for x in missing]
                lvl["poses"].setdefault(pose, {})[f"refpose{mode}"] = res
    (root / "memory.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    n = sum(len(r) for v in out["levels"].values() for r in v["poses"].values())
    zero = [f"{lv} {pose} refpose{k[-1]}: {o}" for lv, v in out["levels"].items()
            for pose, runs in v["poses"].items() for k, r in runs.items() for o in r["zero_matched"]]
    if fails:
        print(f"FAIL x4 memory - {len(fails)} gaps over {n} runs")
        for f in fails:
            print("  no numbers:", f)
        return 1
    print(f"PASS x4 memory - {n} runs, every command gave numbers, {root / 'memory.json'}")
    if zero:
        print(f"  0 matched ({len(zero)}): " + "; ".join(zero))
    return 0


def run(t, stamp):
    m, root, rows = plan(t, stamp)
    pj = json.loads((C.ROOT / m["poses_file"]).read_text(encoding="utf-8"))
    poses = {p["name"]: p for p in pj["poses"]}
    log = C.ROOT / m["log_file"]
    bl = C.ROOT / ".runs/x4/gpu_baseline.txt"
    root.mkdir(parents=True, exist_ok=True)
    card_before = int(bl.read_text().split()[0]) if bl.exists() else C.gpu_memory_mb()[0]
    (root / "run.json").write_text(json.dumps({
        "card_before_editor_mb": card_before,
        "card_before_source": "gpu_baseline.txt" if bl.exists() else "nvidia-smi at script start"}),
        encoding="utf-8")
    import x4_5_measure as M

    mm = t["measure"]
    fc = frame_cfg(m)
    died = None
    with C.session() as s:
        try:
            last_mode = None
            for lv, pose, mode, d in rows:
                died = f"{lv['name']} {pose} refpose{mode}"
                d.mkdir(parents=True, exist_ok=True)
                if mode != last_mode:
                    C.call_engine(s, "x4_8_memory", "engine_command",
                                  f"r.InstancedSkinnedMeshes.ForceRefPose {mode}",
                                  m["ref_pose_settle_sec"] * mode)
                    last_mode = mode
                actors = C.call_engine(s, "x4_8_memory", "engine_load_actors", lv["path"])
                print(f"{lv['name']} {pose} refpose{mode}: loaded {actors} actors")
                for suffix, folder in (("_warmup", d / "warmup"), ("", d)):
                    reply = kitmcp.tool(s, C.VK_TOOLSET, "capture_frame",
                                        frame_args(poses[pose], folder, fc, suffix), {"steps": []},
                                        time.monotonic)[1]
                    if suffix == "_warmup":
                        time.sleep(fc["frame_settle_sec"])
                (d / "capture.json").write_text(json.dumps(reply, indent=2, default=str), encoding="utf-8")
                r = C.call_engine(s, "x4_5_measure", "engine_measure", lv["path"], poses[pose],
                                  t["perf_cvars"], mm["warmup_sec"], mm["seconds"],
                                  [f"r.InstancedSkinnedMeshes.ForceRefPose {mode}"])
                means = M.csv_means(r.pop("csv_lines")) if r.get("csv") else {}
                r.pop("tick_ms", None)
                (d / "gpu.json").write_text(json.dumps({**r, "actors_loaded": actors, **means}, indent=2),
                                            encoding="utf-8")
                for g in m["stat_groups"]:
                    C.call_engine(s, "x4_8_memory", "engine_command", f"stat {g}", m["command_wait_sec"])
                for name, cmd in commands(m):
                    off = log.stat().st_size if log.exists() else 0
                    C.call_engine(s, "x4_8_memory", "engine_command", cmd, m["command_wait_sec"])
                    text = read_log_from(log, off, m["log_stable_polls"], m["log_poll_sec"])
                    (d / f"{name}.txt").write_text(f"# {cmd}\n{text}", encoding="utf-8")
                    print(f"{lv['name']} {pose} refpose{mode} {name}: {len(text)} chars")
                for g in m["stat_groups"]:
                    C.call_engine(s, "x4_8_memory", "engine_command", f"stat {g}", 0.5)
            died = None
        except Exception as e:  # the engine can die mid-run, the finished runs are still summarized
            print(f"FAIL x4 memory - the engine failed in run {died}: {type(e).__name__}: {str(e)[:200]}")
        finally:
            try:
                C.call_engine(s, "x4_8_memory", "engine_command",
                              "r.InstancedSkinnedMeshes.ForceRefPose 0", 0.5)
            except Exception:
                pass  # the editor is gone, nothing to reset
    code = summarize(t, root, skip_unrun=died is not None)
    return 1 if died else code


def dry(t, stamp):
    m, root, rows = plan(t, stamp)
    print(f"dry run, nothing touched. run folder {root}")
    print(f"log read from {C.ROOT / m['log_file']}")
    for lv, pose, mode, d in rows:
        print(f"{lv['name']} ({lv['trees']} trees) {lv['path']} pose {pose} ForceRefPose {mode}")
        mm = t['measure']
        fc = frame_cfg(m)
        print(f"  load: level, then every World Partition actor (count kept in {d / 'gpu.json'})")
        print(f"  draw: capture_frame warm-up, settle {fc['frame_settle_sec']} s, capture_frame by route"
              f" {fc['frame_route']} -> {d}")
        print(f"  guard: scene instances under {lv['trees']} fails the run as an empty scene")
        print(f"  settle: engine_measure {mm['warmup_sec']} s, csv profiler {mm['seconds']} s,"
              f" then {m['command_wait_sec']} s per command")
        for g in m["stat_groups"]:
            print(f"  console: stat {g}  (group on, screen only)")
        for name, cmd in commands(m):
            print(f"  console: {cmd}  ->  {d / (name + '.txt')}")
    print(f"then ForceRefPose 0, parse into {root / 'memory.json'}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--summarize", metavar="STAMP")
    args = ap.parse_args(argv)
    t = C.tuning()
    if args.summarize:
        return summarize(t, C.ROOT / t["memory"]["runs_dir"] / args.summarize)
    if args.dry:
        return dry(t, "<stamp>")
    return run(t, C.stamp())


if __name__ == "__main__":
    sys.exit(main())
