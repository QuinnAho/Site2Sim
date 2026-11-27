---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Verification loop: design input (UE 5.9.0, read 2026-11-27)

> [!note] Orchestrator review, 2026-11-27
> - Confirmed by the orchestrator with grep on 2026-11-27: DEEP's `tools/*.ps1` on `main` hold no machine-wide mutex.
> - Site2Sim's in-editor checks cannot use `-nullrhi`: landscape edit layers only merge with a real RHI (`LandscapeEditLayers.cpp:7082`).
> - Written while the project was Blueprint-only. A C++ runtime module was added the same day, so the build verb applies here too.
> - The kit's home and base are open calls in [[Architecture - Approaches]], and the orchestrator's picks differ from this note's.


## Recommended design in 8 lines
1. Lift DEEP's ue.ps1 into a generic kit. About 60 percent is already generic (run a process with a timeout, kill the tree, parse a report, one PASS/FAIL line).
2. Put every project-specific name in one `verify.json` per project. The script reads it. No "Deep" left in code.
3. Layers cheapest first: L0 pytest on the Python pipeline, L1 package validator in Python (no Unreal), L2 headless editor build of the level, L3 headless checks inside the editor (Python test_*.py via Automation), L4 fixed-camera frames, L5 perf run, L6 package and smoke (only if a game build ships).
4. For Site2Sim the Unreal checks run as Python, not C++: `-ExecutePythonScript` exits 1 when the script fails, and the PythonAutomationTest plugin turns `Content/Python/test_*.py` into Automation tests with the normal index.json report. No C++ module needed.
5. Every run writes one JSON record (fields in step 5). The PASS/FAIL line is derived from it, not the other way round.
6. Keep MCP/playtest as an optional layer "drive the editor" (generic MCP client, project scenarios).
7. Home for the kit: own git repo used as a submodule (see comparison). Template-copy is the cheap start, plugin is only worth it once C++ helpers exist.
8. Prove the harness first with 5 deliberate failures (step 6) before trusting any green.

---
## Surprises
- The owner's workflow notes say ue.ps1 has a machine-wide mutex. The file does not. `grep -i mutex` over Deep-MegaJam/tools finds only a comment (ue.ps1:198) and the UBT flag `-WaitMutex` (ue.ps1:201). One-Unreal-per-machine is NOT enforced in code in the 634-line file I read. Either it lives elsewhere or the note is ahead of the code.
- playtest.ps1:1266 builds `$extra` (the editor CPU-throttle ini switch) and never passes it on (line 1268 calls `ue.ps1 editor -Port` only). The throttle-off intent is dead code.
- `-TestExit` is handled in Launch (LaunchEngineLoop.cpp:401 `FOutputDeviceTestExit`), not in the AutomationController. Only comment usage found outside it (GDKRuntimeTests.cpp:16). I did not read lines 401-440 in full.

---
## Step 1. ue.ps1 split (Deep-MegaJam/tools/ue.ps1)
Generic (keep as is):
- 47-181 helpers: New-Stamp, Format-Dur, Write-Result (the PASS/FAIL line, 59-64), Stop-Tree (66-69), Invoke-Proc with timeout and tree kill and stderr folding (72-104), Get-MatchLines, Get-TailLines, Test-PortListening (150-155), Get-DirSizeMB (167-171), Test-EngineOk (173-177).
- 184 build error regex (generic, includes the Live Coding and "Unable to build" strings).
- 186-227 build verb body: busy-editor refusal, log file, timeout, exit code, error extract, tail fallback.
- 229-321 test verb body: report parse of index.json, zero-tests is FAIL (287), crash markers (250), exit code folded in (290), top 8 failures with file:line (297-315).
- 323-329 verify (build then test).
- 427-469 smoke body (run exe N seconds, crash regex 459, early exit is FAIL).
- 527-552 editor body, 554-578 info, 580-602 clean (only the folder names are specific).
Project-specific (move to config):
- 1-22 header text, `$Filter = 'Deep'` default (17), `-DeepShot*` (491-492).
- 26-45 paths: `deep` folder (28), `Deep.uproject` (29), `jam.json` (31), `DEEP_UE_ROOT` env and `C:\Program Files\Epic Games\UE_5.9` fallback (33), timeouts 39-42, ports 43-44, `$SizeLimitMB = 1024` (45).
- 132-148 Get-ProjectEditors: the `deep\.uproject` regex at 146.
- 157-165 Find-PackagedDir: `Deep.exe` in 159 and 161.
- 201 target name `DeepEditor`; 193 message names `UnrealEditor-Deep.dll`.
- 343-344 package args: the BuildCookRun flag set is generic, the `Builds` dir is not. 376 jam limit text.
- 381-425 zip verb: all jam-specific (jam.json, team name, 1 GB). Drop or make optional.
- 471-525 shot verb: relies on game-side C++ that reads `-DeepShot`. Not generic. Replace with MCP CaptureGameViewport or a Python script.
- 600, 605-615 strings.
Fix needed for reuse: the default filter must be anchored `^<prefix>` from config (241-243 already does the anchoring, keep).

Proposed `verify.json` (per project, committed):
```
project: name, uprojectPath (relative), editorTarget (null for Blueprint-only), gameTarget
engine: envVar (e.g. UE_ROOT), fallbackPath, expectedVersion "5.9.0"
paths: harnessDir (Saved/Harness), buildsDir, reportsDir
timeoutsMin: build, test, package, script, shot, perf
ports: mcpEditor, mcpHeadless
tests: defaultFilter "^Site2Sim", pythonTestDir "Content/Python", minTests (fail if fewer)
scripts: [ {name, file, args, timeoutMin, expectArtifacts[]} ]   // -ExecutePythonScript steps
checks: [ {id, layer, kind: pytest|script|automation|frames|perf, cmd, passRule} ]
frames: cameras[], baselineDir, tolerance, resolution
perf: map, seconds, budgetMs, csvStat names
package: enabled, platform, config, exeName, sizeLimitMB
crashRegex, buildErrRegex (defaults in kit, overridable)
liveCoding: "off" (adds -LiveCoding=0)
mutex: name (machine-wide), waitMin
externalTools: pythonExe, pytestArgs
```
Blueprint-only: `editorTarget` null means skip `build` (the editor needs no compile). `verify` becomes pytest + headless scripts + tests.

---
## Step 2. mcp.ps1 and playtest.ps1
mcp.ps1 (215 lines, verified by reading):
- Generic nearly all of it: JSON-RPC over HTTP POST to `http://127.0.0.1:<port>/mcp` (30), protocol `2025-11-25` (33), session header (51-52, 62-63), SSE parse (74-84), initialize (105-115), `list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool` (160-212), image results saved to disk (125-131), exit 0 only if no isError (209-211).
- Specific: client name `deep-mcp-ps1` (109), output dir `deep\Saved\Harness\mcp` (29). Two lines. Port and project root should come from verify.json.
playtest.ps1 (1303 lines):
- Generic core, lines 45-293: in-process MCP session with reconnect once (97-126), `Call` with retry while the editor says "running a slow task" (127-137), `Hold` keys through `InputToolset.ApplyInput` (170-179), `Wait-State` poll until a predicate or timeout with the state in the error (233-241), `Start-Pie`/`Stop-Pie` via `EditorToolset.EditorAppToolset.StartPIE/StopPIE` (196-222), `Shot` via `SceneCaptureToolset.CaptureGameViewport` (224-230), the per-scenario runner with notes, PASS/FAIL line and exit code (1256-1294), start the editor if the port is silent (1262-1271).
- Game-specific: everything named `DeepToolset.*` (GetState, Exec, GetArena, lines 139-148), the `DEEPMONSTER` log line parser (151-168), Teleport/Dive/Begin-Run (183, 254-282), scenarios S0 to S13 (296-1254, about 950 lines).
- Lift as: `mcp-lib.ps1` (dot-sourced) + `scenario runner`; project supplies `scenarios/*.ps1` and a small editor-only toolset that exposes `GetState` (JSON). Site2Sim needs an equivalent state tool only if it plays; for frames and perf it can use engine tools directly (no C++).

---
## Step 3. Engine survey (all under D:\UnrealVersions\UE_5.9\Engine)
Automation framework via -ExecCmds
- What: tests registered in C++ or Python; run by `Automation RunTests <filter>`. Used by ue.ps1:244.
- Run: `UnrealEditor-Cmd.exe <uproject> -ExecCmds="Automation RunTests X; Quit" -TestExit="Automation Test Queue Empty" -ReportExportPath=<dir> -unattended -nullrhi`. Same shape in Gauntlet (UE.Automation.cs:224,254) and in a comment (GDKRuntimeTests.cpp:16).
- Report: `<ReportExportPath>/index.json` and `index.html` (AutomationControllerManager.cpp:369,746,795). The old name `-ReportOutputPath` warns (213-219). Artifacts (screenshot compare images) copied to `<path>/imageCompare[/<CL>]` (AutomationControllerManager.cpp:684-687). Parsed fields used by DEEP: `tests[]`, `state`, `fullTestPath`, `entries[].event`.
- Fit: yes, the base layer. `-nullrhi` means no rendering, so not for frames.
CQTest
- What: C++ test macros `TEST_CLASS`, `TEST_METHOD`, `BEFORE_EACH`-style setup, tags (Source\Developer\CQTest\Public\CQTest.h:287-313). Runs inside the same Automation framework, same report.
- Needs a C++ module (macros). Fit: for DEEP yes, for Site2Sim only if a C++ module appears. The plugin on disk `Plugins\Tests\CQTest` only holds CQTest's own tests.
Functional tests with screenshot compare
- What: `AFunctionalTest` (Blueprintable, abstract, Source\Developer\FunctionalTesting\Classes\FunctionalTest.h:22) placed in a map; shows up as `Project.Functional Tests.<map>.<test>` (FunctionalTest.cpp:733). `AScreenshotFunctionalTest` (Blueprintable, ScreenshotFunctionalTest.h:19-20) takes a screenshot and compares with a ground-truth image; `OnComparisonComplete` (ScreenshotFunctionalTestBase.h:64). Default resolution in AutomationTestSettings.h:439-440.
- Run: same `Automation RunTests Project.Functional Tests` but needs a rendering RHI (so no `-nullrhi`). Plugin FunctionalTestingEditor is `EnabledByDefault: false` (uplugin:13), must be enabled in the .uproject.
- Fit: yes for fixed-camera frames, and it works from Blueprints. Baseline images are stored in project (path rules not read: not verified).
PythonAutomationTest plugin (Plugins\Tests\PythonAutomationTest)
- Python tests: YES. Any `test_*.py` under `<Project>/Content/Python` or a plugin's `Content/Python` is found (PythonAutomationTest.cpp:160-214), named `Editor.Python.<Project>.<path>` (190, 202), run with `ExecPythonCommandEx` ExecuteFile (226-229). Flags EditorContext + EngineFilter (191). A package folder with `__init__.py` is skipped unless it has `if __name__ == "__main__"` (115-152).
- Latent steps: `unreal.AutomationScheduler.add_latent_command(fn_or_generator)` runs one step per editor tick, `set_latent_command_timeout(sec)` (unreal_pythonautomationtest.py:97-114).
- Plugin is `EnabledByDefault: false`, `IsBetaVersion: true`, needs PythonScriptPlugin and FunctionalTestingEditor (uplugin). Report: same index.json.
- Fit: best match for Site2Sim. How a test fails (assert vs raise) I did not read (unittest_utilities.py not opened).
ModularTestFramework (+ ModularTestResolver)
- What: "Engine-level framework for authoring and running scoped plugin tests" (uplugin:6). Experimental, off by default. C++ (ModularTest.h, ModularSpec.h, E2E multi-process backend, MTFReport.h).
- Run/report: not read. Fit: no for now, experimental, C++, aimed at plugin-scoped and multiplayer E2E tests.
Gauntlet (Source\Programs\AutomationTool\Gauntlet)
- What: C# test controller under AutomationTool: builds, installs and launches editor or game instances, monitors logs, collects results. Nodes include `UE.EditorAutomation` (UE.Automation.cs:388-390), BootTest, cook tests, Networking; Framework\Horde folder shows Horde reporting.
- Run: `RunUAT RunUnreal -test=UE.EditorAutomation -RunTest="Group:Animation"` (UE.Automation.cs:388-389); `-RunTest` is required (168-171). It adds `-ExecCmds="Automation RunTest ..."` itself (224,254).
- Fit: overkill for solo, needs its own build path and a node class in C#. Useful idea: its pass rule is exit code plus log parsing, same as ue.ps1.
AutomationControllerRpc
- "Enabling the use of the Automation Controller to run registered tests through remote procedure calls" (uplugin:6). Experimental. Source: module + a registration component (AutomationControllerRpcRegistrationComponent.cpp). I did not read the protocol. Fit: no.
CmdLinkServer and CmdLink
- Plugin "Listens to and runs console commands from CmdLink" (uplugin:6), enabled by default. Console vars `console.CmdLink.enable` and `console.CmdLink.key` (CmdLinkServer.cpp:19-31); the pipe name is set by the key. Supports async commands that hold the pipe until finished (`BeginAsyncCommand`/`EndAsyncCommand`, CmdLinkServer.h:26-29).
- The client `CmdLink.exe`: only seen in a cvar description; I did not find the exe or its source folder. Not found.
- Fit: maybe, a way to send console commands to a running editor without HTTP. MCP already does it, so no.
Extra, found on the way: `-ExecutePythonScript="file.py [args]"` (EditorPythonExecuter.cpp:188-205). It runs the script and exits the editor; a failed script exits with code 1 (139-150, guarded by `UE59_COMPAT`). This is the cheapest way to run a Python check headless and get a real exit code.
MCP toolsets (Plugins\Experimental\Toolsets, all experimental; AutomationTestToolset EnabledByDefault false)
- AutomationTestToolset (UAutomationTestToolset, AutomationTestToolset.h:149-226): DiscoverTests(bForceRediscover), ListTests(NameFilter, TagFilter, Limit), RunTests(TestNames[]), RunTestsByFilter(FilterExpression), GetTestResults, GetTestStatus, StopTests. Lets a running editor run tests with no restart.
- SceneCaptureToolset (SceneCaptureToolset.h): Capture(World, Camera, ...), CaptureGameViewport(World, MaxResolution) (479), ListModes, DescribeMode, ListWorlds, ListViews(World), StartViewportRecording, StopViewportRecording, RecordViewport(Options, DurationSeconds), ListViewportRecordings; editor only: ListEditorViewports, CaptureEditorViewport(CaptureTransform, Annotations, ...), GetActiveEditorView, CaptureActiveEditorView(Mode, Options). `Capture` takes a camera struct, so fixed cameras are possible with no game code (camera fields not read in detail).
- PerfToolset: CsvProfilerToolset (GetCsvInfo, ReduceStat, ReadStatValues, ListEvents, TopStats; CsvProfilerToolset.h:229-309), GpuProfilerToolset (TriggerGPUProfile(MinInclusiveMs)), StatsToolset (GetFrameTimings, GetFrameTree, ListStatGroups, GetStatCounters; StatsToolset.h:87-120). Frame rate check = GetFrameTimings in PIE, or a CSV file reduced with ReduceStat.

---
## Step 4. Blueprint-only: what works without a C++ module
Works (all verified from source reading, none run):
- pytest on the pipeline, outside Unreal.
- Python in the editor: `-ExecutePythonScript` (exit 1 on failure) and `test_*.py` Automation tests (needs PythonAutomationTest + PythonScriptPlugin + FunctionalTestingEditor enabled in the .uproject).
- Blueprint functional tests (`AFunctionalTest` and `AScreenshotFunctionalTest` are Blueprintable) in a test map.
- Engine MCP tools: StartPIE, CaptureGameViewport, GetFrameTimings, RunTestsByFilter. No project C++.
- Console commands and cvars through `-ExecCmds` (stat, collision settings).
Needs a C++ module:
- CQTest, `IMPLEMENT_SIMPLE_AUTOMATION_TEST`, ModularTest (C++ macros).
- A custom toolset (DEEP's `DeepToolset.GetState`) that exposes game state as JSON. In a Blueprint-only project the same can be done by a Python reader of level/actor data in the editor, but not in a packaged game.
- Game-side flags like `-DeepShot`. Replace with MCP or functional test.
- Packaging a game target with native code. A Blueprint-only project can still BuildCookRun; no compile of a project module (what the first build does for a project with no Source: not verified).
Caveat: Python API coverage for Landscape height sampling, georeference round trip and collision frame rate was NOT checked. If Python lacks a call, a Blueprint function library or a small C++ module is the fallback. Test this first (one deliberate small script).

---
## Step 5. Design
Layers, cheapest first (time guesses are mine, not measured):
- L0 pytest on pipeline code (seconds). Heights vs source at 100 points, georeference round trip under 2 m can be tested on the data package here, with no engine.
- L1 package validator in Python (seconds): schema, counts, bounds, checksums, file sizes. Fails with a named reason.
- L2 build the level headless: `-ExecutePythonScript` import step; exit code plus "level exists and loads" check. Minutes.
- L3 in-editor checks headless (`-nullrhi`): `test_*.py` via Automation; sample 100 terrain points in the built level against the source within 1 m; actor counts; georeference anchor. Report index.json.
- L4 frames: fixed cameras through functional test or SceneCapture, needs a GPU (an 8 GB card is fine); compare to baseline; keep PNGs in Saved/Harness (not git).
- L5 perf: PIE with collision on, frame timings via StatsToolset or CSV, compare to budget. Run at milestones only.
- L6 package and smoke: only if a build ships (DEEP lessons: cook can break what the editor hides).
Rule from the lessons kept: one PASS/FAIL line, exit 0 only on pass, zero tests is FAIL, missing report is FAIL, crash strings are FAIL, one Unreal process per machine (enforce with a real named mutex, see surprise).

Generic kit file list (the "ue-kit"):
```
ue-kit/
  ue.ps1                 verbs: info build test script verify package smoke editor clean frames perf
  lib/proc.ps1           Invoke-Proc, Stop-Tree, timeouts, tails
  lib/engine.ps1         engine root, version check, editor-running detection, mutex
  lib/report.ps1         parse index.json, write run record, print PASS/FAIL line
  lib/mcp.ps1            JSON-RPC client (from mcp.ps1)
  mcp.ps1                CLI wrapper over lib/mcp.ps1
  scenario-runner.ps1    runs scenarios/*.ps1 over MCP (from playtest.ps1 core)
  verify.schema.json     schema for verify.json, checked at start
  templates/verify.json  starter config
  templates/test_smoke.py   Python Automation test starter
  README.md              recipe and the 5 deliberate failures
```
Run record: one JSON per run at `<harnessDir>/runs/<stamp>-<verb>.json`, fields:
`schema, runId, verb, project, gitCommit, gitDirty, startedUtc, durationSec, pass, exitCode, reason (single string), engineVersion, machine, timedOut, killedTree, command (redacted), logPath, reportPath, counts{run,passed,failed,skipped}, failedTests[{path,messages[0..4],file,line}], crashLines[], artifacts[{kind,path,sizeBytes}], metrics{name:value} (for example heightMaxErrM, georefErrM, frameMsP95, zipMB), thresholds{name:value}, notVerified[]`.
A top-level `latest.json` per verb plus a `history.jsonl` line gives trends (frame time over commits).

How a project plugs in checks:
- `verify.json` `checks[]` entries. A check is one of: pytest command, Python script (`-ExecutePythonScript`, writes `metrics.json`), Automation filter, frames set, perf run.
- Contract for a script check: exit 0/1, plus an optional JSON file with `metrics` that the kit copies into the run record and compares to `thresholds`. The kit never knows what a "height" is.
- Game-specific drivers stay in the project (`scenarios/`, toolset module).

Three homes for the kit
1. Template folder in the owner's private notes repo, copied into each project.
 - Pros: no new repo, nothing to install, each project can edit freely; matches how the owner already works.
 - Cons: copies drift; a bug fix in one project does not reach the others; need a manual "sync" habit.
2. Own git repo as a submodule (`tools/ue-kit`).
 - Pros: one place to fix, versioned (pin a commit per project), projects share fixes by bumping the pin.
 - Cons: new remote (the owner must approve), submodule friction (detached HEAD, forgotten init); changes made inside a project need pushing in two repos.
3. Unreal plugin plus a script.
 - Pros: ships C++ helpers (state toolset, metric emitter, frame capture) with the same plugin; installable per project.
 - Cons: Blueprint-only projects get a C++ plugin (needs a compile on first open); plugin must follow engine versions; most of the loop is PowerShell around the engine, so the plugin only carries a small part.
Pick: start with option 1 now (cheap, Site2Sim and DEEP are the only two users), move to option 2 once the kit has been used in both and the config schema stops changing. Option 3 only if the kit needs C++.

What studios use
- Automation framework (what the engine ships): the base. We use it already.
- Gauntlet: Epic's test controller over RunUAT, verified in source (above). Runs on device farms.
- BuildGraph (XML build scripts) and Horde (CI, reports): standard at studios with many machines. I saw Horde mentioned in Gauntlet's Framework\Horde folder, but I did not open BuildGraph or Horde docs or source.
- For one developer and one machine: Gauntlet, BuildGraph and Horde add servers, C# nodes and XML for no gain. A PowerShell wrapper over `UnrealEditor-Cmd` + Automation reports + a run JSON gives the same pass rule. Revisit if there are multiple machines or CI.

---
## Step 6. First 5 deliberate failures (prove the harness catches problems)
1. Zero tests: filter `^NoSuchPrefix`. Expect FAIL "zero tests ran" (ue.ps1:287 logic). Not exit 0 with no output.
2. Failing check: a `test_fail.py` that asserts false, and a data package with one height 5 m off. Expect FAIL with the test path and message in the line and the run JSON.
3. Python script that raises in `-ExecutePythonScript`. Expect exit code 1 (EditorPythonExecuter.cpp:139-150) and FAIL. If the engine returns 0, the kit must grep the log for the traceback.
4. Hang: a script that sleeps past the timeout. Expect "timed out; process tree killed" and no leftover UnrealEditor process.
5. Missing artifact: a build step that exits 0 but writes no level / no report (delete the report file path in config). Expect FAIL "no report written". Close behind: second harness start while an editor runs, expect it to refuse (this is the one the missing mutex would fail today).
Later: compile error in a C++ project, frame baseline changed by a visible amount, perf over budget, crash string in log.

---
## Verified by opening
- The 4 workflow notes (harness.md, cook-and-package.md, mcp.md, prove SKILL.md), in full.
- ue.ps1 (all 634 lines), mcp.ps1 (all 215), playtest.ps1 lines 1-300 and 1180-1303; scenario list from its header. Middle of playtest.ps1 not read.
- PythonAutomationTest: uplugin, PythonAutomationTest.cpp 105-243, unreal_pythonautomationtest.py 1-124.
- CQTest.h macro lines (grep output), AutomationControllerManager.cpp report-path lines (grep + 675-700, 785-800), UE.Automation.cs grep lines, uplugin descriptions for CmdLinkServer, AutomationControllerRpc, ModularTestFramework, ModularTestResolver, AutomationTestToolset, FunctionalTestingEditor.
- Tool lists for AutomationTestToolset, SceneCaptureToolset and PerfToolset from UFUNCTION declarations in the headers.
- CmdLinkServer.cpp 1-80, EditorPythonExecuter.cpp 125-160.

## Not verified
- Nothing was run (no editor, build or test), as ordered.
- Whether the mutex exists somewhere other than ue.ps1.
- Python API support for terrain height sampling, collision, georeference in the editor; whether Python test failures (assert/raise) mark an Automation test failed (unittest_utilities.py not opened).
- Functional test screenshot baseline path and tolerance fields; SceneCapture camera struct fields.
- ModularTestFramework run flags and report; AutomationControllerRpc protocol; CmdLink.exe (not found); full `-TestExit` implementation (LaunchEngineLoop.cpp:401+ not read).
- BuildGraph and Horde (not opened). Time estimates for layers are guesses.
- Whether a Blueprint-only project needs a first-time compile when plugins are enabled.
