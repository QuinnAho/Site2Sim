"""the x4 memory parsers, with no unreal. fixtures are text in the format the engine source prints.

sources, engine 5.9, Engine/Source/Runtime:
- stat lines: Core/Private/Stats/StatsData.cpp:1863-1901 (FStatsUtils::DebugPrint, value padded to 14 chars,
  then "  -  <desc> - <short name> - <group> - <category>"), logged by StatsCommand.cpp:271- and 336- with
  UE_LOGF(LogStats, Log, "  %ls", ...). memory stats print "%.3fMB", counters "%llu", floats "%.1f".
- rhi.DumpResourceMemory lines: RHI/Private/RHI.cpp:936, 976, 1011-1038, 1043 (format strings quoted there).
- rhi.DumpMemory: RHI/Private/RHI.cpp:101-122 ("%.3fMB total").
the short name text after the description is a guess of the real log, the parser does not depend on it.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "x4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ue-kit"))
import x4_8_memory as M  # noqa: E402

TAIL = " - STAT_X - STATGROUP_SkinningSceneExtension - Advanced"
SKIN = (
    "[2026.11.30-10.00.00:001][100]LogStats: Single Frame 100 ---------------------------------\n"
    "[2026.11.30-10.00.00:002][100]LogStats: SkinningSceneExtension\n"
    "[2026.11.30-10.00.00:003][100]LogStats:        12.500MB  -  Header Buffer Size" + TAIL + "\n"
    "[2026.11.30-10.00.00:003][100]LogStats:       300.250MB  -  Bone Transform Buffer Size" + TAIL + "\n"
    "[2026.11.30-10.00.00:003][100]LogStats:         47520  -  Num Primitives" + TAIL + "\n"
    "[2026.11.30-10.00.00:003][100]LogStats:          0.4ms  -  Something Else - STAT_Y - STATGROUP_Other\n"
)
NANITE = (
    "[t][1]LogStats: Full non-frame data ---------------------------------\n"
    "[t][1]LogStats:           2.4  -  Hierarchy Size (MB) - STAT_N - STATGROUP_NaniteStreaming - Advanced\n"
    "[t][1]LogStats:         512.0  -  Total Pool Size (MB) - STAT_N2 - STATGROUP_NaniteStreaming\n"
)
LIST = (
    "LogRHI: Tracked RHIResources (900 total with info, 1000 total tracked)\n"
    "LogRHI: Showing 2 of 2 matched resources\n"
    "LogRHI: Name: DynamicWind.Pool - Type: Buffer - Size: 30.000000000 MB - Flags: UAV - Owner: None\n"
    "LogRHI: Name: DynamicWind.B - Type: Buffer - Size: 1.500000000 MB - Flags: None - Owner: Scene\n"
)
SUMMARY = "LogRHI: Shown 2 entries with name DynamicWind. Size: 31.50/4000.25 MB (0.79% of total)\n"
DUMPMEM = ("RHI resource memory (not tracked by our allocator)\n"
           "          20.000MB  -  Texture memory - STAT_A - STATGROUP_RHI - Advanced\n"
           "           5.500MB  -  Buffer memory - STAT_B - STATGROUP_RHI - Advanced\n"
           "25.500MB total\n")


def test_memory_stat_group_filter_and_units():
    v = M.stat_values(SKIN, "SkinningSceneExtension")
    print("skinning", v)
    assert v == {"Header Buffer Size": 12.5, "Bone Transform Buffer Size": 300.25, "Num Primitives": 47520.0}


def test_memory_stat_float_accumulators():
    v = M.stat_values(NANITE, "NaniteStreaming")
    print("nanite", v)
    assert v["Total Pool Size (MB)"] == 512.0 and v["Hierarchy Size (MB)"] == 2.4


def test_memory_rhi_list_and_summary():
    a, b = M.parse_rhi_resources(LIST), M.parse_rhi_resources(SUMMARY)
    print(a["listed"], a["listed_mib"], b["matched"], b["shown_mib"], b["of_total_mib"])
    assert a["listed"] == 2 and a["listed_mib"] == 31.5 and a["tracked_resources"] == 1000
    assert b["matched"] == 2 and b["shown_mib"] == 31.5 and b["of_total_mib"] == 4000.25


def test_memory_dump_memory():
    d = M.parse_dump_memory(DUMPMEM)
    print(d)
    assert d["total_mib"] == 25.5 and d["items"]["Texture memory"] == 20.0


def good_files(m):
    f = {"skinning_dumpframe": SKIN, "nanite_dumpnonframe": NANITE, "rhi_dumpmemory": DUMPMEM,
         "rhi_top_all": LIST}
    for o in m["owners"]:
        f[f"rhi_{o}_list"] = LIST
        f[f"rhi_{o}_summary"] = SUMMARY
    return f


M_CFG = {"owners": ["DynamicWind", "Nanite", "GPUScene"], "rhi_show": 40, "rhi_top_all": 60}


def test_memory_parse_run_true_pass():
    res, missing = M.parse_run(good_files(M_CFG), M_CFG)
    print(missing)
    assert missing == [] and res["rhi_owners"]["Nanite"]["mib"] == 31.5


def test_memory_parse_run_true_fail_names_every_gap():
    f = good_files(M_CFG)
    del f["nanite_dumpnonframe"]
    f["rhi_GPUScene_summary"] = "LogRHI: Shown 0 entries with name GPUScene. Size: 0.00/4000.00 MB\n"
    f["rhi_dumpmemory"] = ""
    _, missing = M.parse_run(f, M_CFG)
    print(missing)
    assert any(x.startswith("nanite_dumpnonframe") for x in missing)
    assert any("GPUScene" in x and "matched 0" in x for x in missing)
    assert any(x.startswith("rhi_dumpmemory") for x in missing)


def test_memory_commands_list():
    names = [n for n, _ in M.commands(M_CFG)]
    print(names)
    assert len(names) == len(set(names)) == 2 + 2 * 3 + 2
    assert dict(M.commands(M_CFG))["rhi_top_all"] == "rhi.DumpResourceMemory 60"


ZERO = "LogRHI: Shown 0 entries with name DynamicWind. Size: 0.00/4000.00 MB\n"


def test_memory_guard_true_pass():
    # skinning fixture says 47520 primitives, the csv says 50000: the larger, 50000, is over 47520 trees
    v = M.stat_values(SKIN, "SkinningSceneExtension")
    n = M.scene_count({"GPUSceneInstanceCount": 50000.0}, v)
    print(n, M.guard_fail(n, 47520), M.guard_fail(47520.0, 47520))
    assert n == 50000.0 and M.guard_fail(n, 47520) is None and M.guard_fail(47520.0, 47520) is None


def test_memory_guard_true_fail():
    # csv read 12 instances and the skinning stat had no lines: 12 is under 47520 trees
    n = M.scene_count({"GPUSceneInstanceCount": 12.0}, {})
    line = M.guard_fail(n, 47520)
    print(line)
    assert line == "empty scene: 12 instances in the GPU scene, the level has 47520 trees"
    assert M.guard_fail(M.scene_count({}, {}), 47520).startswith("empty scene: no scene")


def test_memory_zero_match_is_a_finding_when_guard_passed():
    f = good_files(M_CFG)
    f["rhi_DynamicWind_summary"] = ZERO
    f["rhi_DynamicWind_list"] = "LogRHI: Showing 0 of 0 matched resources\n"
    _, missing = M.parse_run(f, M_CFG)
    res, ok_missing = M.parse_run(f, M_CFG, guard_ok=True)
    print(missing, ok_missing, res["zero_matched"])
    assert any("DynamicWind" in x and "matched 0" in x for x in missing)
    assert ok_missing == [] and res["zero_matched"] == ["DynamicWind"]


def test_memory_top_all_needs_lines():
    f = good_files(M_CFG)
    f["rhi_top_all"] = ""
    _, missing = M.parse_run(f, M_CFG, guard_ok=True)
    print(missing)
    assert missing == ["rhi_top_all: no resource lines"]


def test_memory_frame_args():
    pose = {"name": "p", "location": {"x": 1}, "rotation": {"yaw": 2}, "fov": 90, "width": 640, "height": 360}
    cfg = {"frame_route": "main_view", "frame_settle_frames": 64, "frame_ray_tracing": False}
    a = M.frame_args(pose, "out", cfg, "_warmup")
    print(a)
    assert a["name"] == "p_warmup" and a["mode"] == "Lit" and a["route"] == "main_view"
    assert a["settle_frames"] == 64 and a["out_dir"] == "out" and a["ray_tracing"] is False


def test_memory_plan_order_and_modes():
    t = M.C.tuning()
    _, _, rows = M.plan(t, "s")
    order = [(r[0]["name"], r[1], r[2]) for r in rows]
    print(order)
    assert len(rows) == 4 and order[0][0] == "crowns_92020" and order[-1][0] == "trees_47520"
    assert {r[2] for r in rows} == {0}
    t["memory"]["ref_pose_modes"] = [0, 1]
    assert len(M.plan(t, "s")[2]) == 8
