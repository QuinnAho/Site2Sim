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
    f = {"skinning_dumpframe": SKIN, "nanite_dumpnonframe": NANITE, "rhi_dumpmemory": DUMPMEM}
    for o in m["owners"]:
        f[f"rhi_{o}_list"] = LIST
        f[f"rhi_{o}_summary"] = SUMMARY
    return f


M_CFG = {"owners": ["DynamicWind", "Nanite", "GPUScene"], "rhi_show": 40}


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
    assert len(names) == len(set(names)) == 2 + 2 * 3 + 1
