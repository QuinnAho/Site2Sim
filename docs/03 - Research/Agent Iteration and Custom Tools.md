---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Agent iteration loops and custom MCP tools in UE 5.9

> [!note] Orchestrator review, 2026-11-27
> - Same correction as [[MCP Toolset Catalogue]]: in the editor the MCP server starts by itself on this install.
> - This note recommends `-run=pythonscript`, while [[UE 5.9 Landscape Import]] found that a commandlet cannot merge landscape edit layers. The first Unreal experiment runs both forms.


Paths: ENG = D:\UnrealVersions\UE_5.9\Engine, EXP = ENG\Plugins\Experimental. All seconds are estimates unless a source says otherwise.

## 0. Answer first

Python for anything the editor does at build time and for the agent's probes. C++ only for runtime simulation and for fast native tools. Blueprint only where the owner wants to hand-edit. Data (JSON, DataAsset) for tuning. Epic ships an agent harness in 5.9 that matches this (ENG\Extras\AgentTools, section 3), so use it and do not invent a new one.

Big surprise: a project can add MCP tools in pure Python with no C++ (section 4), and `execute_python` is already an MCP tool, so a warm editor plus MCP covers what Python remote execution does, with typed results.

## 1. Split table (step 7)

| Work | Pick | Why, with the source fact |
|---|---|---|
| World building at editor time (landscape, Geometry Script, PCG calls) | Python | These APIs are Python-callable (known fact). Runs in the warm editor (execute_python, EXP\Toolsets\EditorToolset\Content\Python\editor_toolset\toolsets\python_scripting.py:636) or headless (`-run=pythonscript -script=`, PythonScriptCommandlet.cpp:12-60). No compile step. |
| Verification probes (counts, bounds, georef checks, screenshots) | Python, exposed as a custom MCP tool | A Python tool is one decorated static method (demo_toolset.py:41-59). Typed args and returns become the JSON schema. No build, reload in-editor (section 7). |
| Custom MCP tools (the "extensive collection") | Python first. C++ toolset only for hot paths and for runtime (game) tools | Python: `toolset_registry.tool_call` (toolset_registry\__init__.py:48). C++: `meta=(AICallable)` or `AIRuntimeCallable` (StatsToolset.h, LiveCodingToolset.h:40). Only runtime-callable tools can exist in a cooked game (FunctionLibraryToolset.cpp:195-206). |
| Runtime drone simulation | C++ | Ships in the build and needs speed. Python is editor-only: PythonScriptPlugin module type is "UncookedOnly" (PythonScriptPlugin.uplugin). |
| Runtime probes of the simulation (frame time, state dump) | C++ `AIRuntimeCallable` tool | Epic's PerfToolset does this: StatsToolset.h GetFrameTimings, and `EnableCookedRuntimeSupport` in PerfToolsetModule.cpp. |
| Materials | Python or MaterialToolset to build, hand-tune in editor | Binary .uasset, unmergeable (known fact). Commit the Python recipe so the asset can be regenerated. |
| PCG graphs | Python builds and runs them, graph asset is data | PCGToolset ships skills for runtime generation setup and validation (ENG\Plugins\PCG\Skills\SKILL.md). Offline PCG authoring skills are "not yet covered" (SKILL.md line 8). |
| Tuning data (road widths, drone params) | Data: JSON, DataTable or DataAsset, read by both Python and C++ | Text diffs and merges. EditorToolset has DataTable, DataAsset and CurveTable toolsets (UHT header names in EditorToolset\Intermediate). |
| Editor UI for the owner | Blueprint editor utility widget, or a Python-generated one | EditorToolset has a skill `create_editor_utility_widget.py`. Hand use stays in Blueprint. |
| Gameplay Blueprints an agent must edit | Avoid. If needed, use the Blueprint DSL | blueprint_basics.py skill: read the graph as text, edit the text, write it back. Still a binary asset on disk. |

## 2. Loop comparison (step 6)

No loop was run. Measure on the real project before trusting any number here.

| Loop | Can change | Steps | s/cycle (estimate) | Failure modes |
|---|---|---|---|---|
| (a) Cold headless: `UnrealEditor-Cmd <uproject> -AgentMode -run=pythonscript -script=f.py` | Anything Python reaches, saved assets, files | 1 start process, 2 load project and plugins, 3 run, 4 exit, 5 read exit code and Saved/Logs/*.result.json | 30-120 first run, then about 20-60. Editor boot dominates. `-nullrhi` is faster but some render-dependent calls may not work. | Exit code is the authority (0 ok, 1 error, 3 crash, 124/125/126 watchdogs; unreal-headless-run SKILL.md section 3). Exit 0 is not proof: read `reason` and check the script's own output. Two processes on one project share Saved/ and Zen. Git Bash mangles `/Game/...` (agent mode exits 1, AgentMode.cpp:210-218). |
| (b) Warm editor plus MCP tools (Python toolsets, `execute_python`) | Same as (a) plus in-memory state, undoable edits | 1 editor up with `-ModelContextProtocolStartServer`, 2 call a tool, 3 read JSON result | 1-10 per call. Reload of a changed Python toolset about 1-3. | Server is off by default (`bAutoStartServer=false`, ModelContextProtocolSettings.h). Default port 8000, path /mcp. Runs on the game thread: a long sync script freezes the editor, so yield with `await asyncio.sleep(0)` (python_scripting.py:540-546). Non-top-level imports and blocking calls (time.sleep, requests, subprocess.run) are rejected (python_scripting.py:51-82). `print` goes to the log, not the result. If the editor crashes the MCP session dies. |
| (c) Warm editor plus Python remote execution | Same as (b) | 1 enable setting, 2 import remote_execution.py, 3 start and wait for a node, 4 open_command_connection, 5 run_command, read result and output list | 1-5 | Needs the setting on. Multicast 239.0.0.1:6766 and TCP 127.0.0.1:6776 (remote_execution.py:21-23). No auth, no tool schema, text result only. TTL 0 means same machine only. |
| (d1) C++ full build plus editor restart | Anything in C++ | 1 close editor, 2 UBT build (`RunUBT.bat <Project>Editor Win64 Development -Project=...`, ProjectTemplate\AGENTS.md "Build"), 3 relaunch, 4 test | 60-300 or more (module size and link time dependent) | AGENTS.md: close the editor (or use Live Coding) before a build that relinks the editor module. One UBT per engine tree at a time. Header or UCLASS layout changes need the full rebuild. |
| (d2) C++ Live Coding via LiveCodingToolset.CompileLiveCoding | Function bodies, some new code | 1 editor with Live Coding on, 2 `IsLiveCodingReady`, 3 `CompileLiveCoding` (async; returns status, LogLiveCoding output and UBT diagnostics), 4 test | 10-60 | Result strings: Success, NoChanges, Failure, CompileStillActive, NotStarted, Cancelled, InProgress (LiveCodingToolset.cpp:62-73). 1800 s timeout net. If Live Coding was off at launch, call `EnableLiveCoding` first (.h:48-50). Tool is hidden when the permission provider is restricted (cpp:~275). That structural changes need a restart is general UE knowledge, not read here. |
| (e) Blueprint edits via BlueprintToolsets | Blueprint graphs, nodes, variables | Per-node tools, or DSL Read/Write/Edit/Diff, then compile, save | 5-30 per logical edit | Binary asset, unmergeable. The DSL cannot round-trip every graph; skill says fall back to per-node tools (blueprint_basics.py). Compile once per logical unit. Hands-only steps from the last project were not re-tested. |

Fastest safe pattern: (b) to iterate, (a) for the final proof with exit code and result.json. Cold run is evidence, warm run is speed.

## 3. Agent mode (step 3)

Read in full: ENG\Source\Runtime\Core\Public\Misc\AgentMode.h and Private\Misc\AgentMode.cpp (235 lines). Also RunResult.h (first 80 lines).

Turns on with `-AgentMode` or env `UE_AGENT_MODE=1` or `true`. `-NoAgentMode` is checked first and wins (cpp:36-48). Without the switch nothing changes (h:20).

What it changes (cpp:157-228). The brief listed two switches, the source has more:
1. Appends if missing: `-AgentMode -unattended -nosplash -nopause`, `-JsonStdOut` (unless `-AgentModeTextStdOut`), `-FullStdOutLogOutput`, and `-RenderOffScreen` (unless `-nullrhi`).
2. Windows error mode: no crash or critical-error boxes, inherited by children (cpp:75-80).
3. Sets env `UE_AGENT_MODE=1` and `UE_AGENT_MODE_PARENT=<pid>` for every child (cpp:81-87).
4. Message boxes are answered with the default and logged (AgentMode.h:16).
5. Run result file `<ProjectSaved>/Logs/<exe>-<pid>.result.json` (or `-ResultFile=<path>`) and `UE_RUN <KIND> ... t=<ms>` markers (RunResult.h:7-24). Exit codes 0 ok, 1 error, 3 fatal, 124 timeout, 125 no progress, 126 hang, 130 killed. Watchdogs `-ExitTimeout`, `-NoProgressTimeout`, `-HangTimeout`.
6. Seed: `-AgentSeed=<n>`, else clock-derived. After engine init, `FMath::RandInit` and `SRandInit` get it and `UE_RUN SEED <n>` is printed (cpp:186-208). It drives the engine's FMath random streams only, not Python's `random` or your own C++ RNG.
7. Mangled arguments exit 1 with `UE_RUN ERROR {"kind":"mangled_argument",...}` (cpp:210-218). It checks for Git Bash `/Program Files/Git/`, `/d/...` drive paths, and `E:Projects` lost backslashes.
8. Inherited mode: a child with only `UE_AGENT_MODE=1` and a different parent pid gets dialog suppression only (cpp:~140-150; h:27-31).

JSON-lines stdout: switch `-JsonStdOut`, read in OutputDeviceStdOut.cpp:181. The exact line shape was not read. The headless skill says "JSON on stdout for commandlets", and a `-game` run prints nothing to stdout without `-stdout`.

Meant for: editor, commandlets, `-game`, packaged game, and UAT children (unreal-headless-run SKILL.md table). Combinations:
- `-ExecutePythonScript=<f>`: editor stays up while the script runs, then quits; exit 1 on script failure under UE59_COMPAT (EditorPythonExecuter.cpp:138-151).
- `-run=pythonscript -script=<f>`: commandlet form, returns -1 on error (PythonScriptCommandlet.cpp). Epic's project template recommends this form with -AgentMode (ProjectTemplate\AGENTS.md "Run headless").
- MCP: `-ModelContextProtocolStartServer` and `-ModelContextProtocolPort=<n>` (ModelContextProtocolSettings.cpp:21-45). A commandlet only starts the server with that explicit flag (cpp:49-56). Give each editor its own port (mcp\README.md).

Epic harness (READMEs read): ENG\Extras\AgentTools\{run,mcp,look,Skills,ProjectTemplate}, plus ue_log_digest.py, ue_crash_triage.py, ue_instances.py. `mcp\mcp_smoke.py live --port N --min-tools 1 --call <tool>` is a ready MCP client for a smoke check. `ProjectTemplate\AGENTS.md` is a ready notes file for the project.

## 4. Step 1: writing a custom toolset

### 4a. Python (no C++)
Declare: a class deriving `unreal.ToolsetDefinition` under `@unreal.uclass()`. Each tool is a `@toolset_registry.tool_call` `@staticmethod` with full annotations (demo_toolset.py:41-59; docs in toolset_registry\__init__.py:48-74: "Tool method params and return types must be annotated", must be static).

Smallest real example (demo_toolset.py:41-59):
```python
@unreal.uclass()
class DemoPythonToolset(unreal.ToolsetDefinition):
    """Demo implementation of an AI Toolset written in Python."""
    @toolset_registry.tool_call
    @staticmethod
    def hello_world(msg: str) -> str:
        """Demo hello tool function.
        Args:
            msg: Message to display to the world.
        Returns:
            String to be displayed.
        """
        return f'Hello, world! {msg} from demo toolset'
```
Typing: str, int, float, list, dict, set, Optional, unreal structs, enums and objects are all demoed. Custom structs use `@unreal.ustruct()` and `unreal.uproperty(int, meta={'ClampMin': 0, 'ClampMax': 50})`, which becomes schema minimum and maximum (demo_toolset.py:7-24).
Access mode: `tool_call(mode=unreal.ToolAccessMode.READ)` is baked into `annotations.accessMode`; MCP `readOnlyHint` derives from it (ModelContextProtocolToolsetRegistryAdapter.cpp:57-68).
Async tools (`async def`) work and honour host cancellation (tool_call_impl.py:~110-170).
Errors: a Python exception is caught and raised as a script error that the registry reports as the tool's error (tool_call docstring; ErrorProneToolset in demo_toolset.py). It must run on the game thread for the error to be seen.
Register: `Registration([MyToolset]).register()` from toolset_registry\registration.py, called in `init_unreal.py` (EditorToolset init_unreal.py:11-14).
Discovery: the MCP module adapts the native toolset registry. With tool search on (default true, `bEnableToolSearch`) the client sees only `list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool`, and finds the rest on demand (ModelContextProtocolSettings.h; ModelContextProtocolToolSearch.cpp:100,228-233). With it off, every tool is a native MCP tool.
No C++ needed? By the mechanism, yes. `init_unreal.py` runs for plugin Content/Python folders (PythonScriptPlugin.cpp:3495, 3821) and EditorToolset is exactly that. Not verified: that `<Project>/Content/Python/init_unreal.py` is picked up (same mechanism, code path not opened), and that ToolsetRegistry is enabled in a plain project (its .uplugin says EnabledByDefault false; MCP and AllToolsets are default-on). List it in the .uproject to be safe.

### 4b. C++
Declare: a `UCLASS` deriving `UToolsetDefinition`; tools are `static UFUNCTION(meta=(AIRuntimeCallable, AIAccessMode="Read"))` (StatsToolset.h). Use `AICallable` for editor-only (LiveCodingToolset.h:40). Header comments become descriptions.

Smallest real example (StatsToolset.h GetFrameTimings; body StatsToolset.cpp:464-473):
```cpp
UFUNCTION(meta = (AIRuntimeCallable, AIAccessMode = "Read"), Category = "StatsToolset")
static FFrameTimings GetFrameTimings();
```
Register in the module: `UToolsetRegistry::RegisterToolsetClass(UStatsToolset::StaticClass());` in StartupModule, `UnregisterToolsetClass` in ShutdownModule, and `UToolsetRegistry::EnableCookedRuntimeSupport(TEXT("PerfToolset"))` for game builds (PerfToolsetModule.cpp). Build.cs needs "ToolsetRegistry" and "AsyncFunctionResult" (PerfToolset.Build.cs). Another pattern: an `UEditorSubsystem` that registers itself in Initialize (LiveCodingToolset.cpp:124-157).
Results: return a value or USTRUCT; long tools return `UAsyncFunctionResultString*` or a `UAsyncFunctionResultJson` subclass. Errors on async: `MakeErrorResult<T>(TEXT("Error: ..."))` or `SetError` (LiveCodingToolset.cpp). How a plain synchronous C++ tool reports an error: not found.

### Which to pick
Python by default: no build, reload while the editor runs, whole `unreal` API, can call other tools through `call_tool`. C++ for game-side tools and heavy loops.

## 5. Step 2: skills
Two kinds (ENG\Extras\AgentTools\Skills\README.md):
- Markdown skills: `<root>/Skills/<name>/SKILL.md` with `name` and `description` front matter, optional `scripts/`. Roots scanned: every enabled plugin's `Skills/`, `Engine/Platforms/<P>/Skills/`, `Engine/Extras/AgentTools/Skills/`, and `<Project>/Skills/` (README table; MarkdownAgentSkills.cpp:30-47). ENG\Plugins\PCG\Skills\SKILL.md is this kind.
- Python `@agent_skill` classes: an `unreal.AgentSkill` subclass, docstring = description, `instructions` string = body (toolset_registry\agent_skill.py; EditorToolset skills\placing_actors.py).
PCGToolset\Content\Skills holds `Skill_*.uasset` (binary) plus a SKILL.md; the PCG SKILL.md says the editor exposes them through ListSkills and GetSkills.
Readers: the agent, through MCP tools `ListSkills` and `GetSkills` of UAgentSkillToolset (AgentSkill.h:60-75). Visibility filter: allow and block lists in ToolsetRegistrySettings.h.
Add your own: `<Project>/Skills/site2sim-<topic>/SKILL.md`, no plugin needed. Epic's style guide: unreal_skill_best_practices.py (novel content, concise trigger-led description, about 100-200 characters).

## 6. Step 4: Python remote execution
Enable: Project Settings > Plugins > Python > "Enable Remote Execution?" = `bRemoteExecution` (PythonScriptPluginSettings.h:127-128, `config=Engine, defaultconfig`, so it lands in DefaultEngine.ini; the exact ini section name is inferred from the class, not opened). Other keys: `RemoteExecutionMulticastGroupEndpoint` (default 239.0.0.1:6766), `RemoteExecutionMulticastBindAddress` (127.0.0.1), send and receive buffers 2 MB, `RemoteExecutionMulticastTtl` 0 (PythonScriptPluginSettings.cpp:14-20).
Protocol: JSON, version 1, magic "ue_py". UDP multicast for ping, pong, open_connection, close_connection. Then a TCP command channel that the CLIENT hosts at 127.0.0.1:6776 and the editor connects to. `command` carries {command, unattended, exec_mode}; `command_result` returns {success, command, result, output[{type, output}]} (PythonScriptRemoteExecution.cpp:24-86; remote_execution.py:12-26).
Outside process: yes. Epic ships the client, EXP\PythonScriptPlugin\Content\Python\remote_execution.py: `RemoteExecution().start()`, wait for `remote_nodes`, `open_command_connection(node_id)`, `run_command(code, exec_mode=MODE_EXEC_FILE, raise_on_failure=True)` returns the dict with result and log output (remote_execution.py:62-126). Modes: ExecuteFile (a script or file path), ExecuteStatement, EvaluateStatement (returns a value). Epic uses it to reload toolsets: toolset_registry\tests\reload_remote.py.
Limits: runs from the plugin's Tick on the game thread (PythonScriptPlugin.cpp:2325), so it blocks the editor like any script. Needs multicast on the machine. No auth. Result is text.
Versus MCP: the same job is `PythonScriptingTools.execute_python` (python_scripting.py:636-657), with `read_me`, `search_symbols`, `get_symbol` for API lookup. MCP gives schema, access hints, cancellation and tool search. Remote execution needs no server. Prefer MCP, keep remote execution as a fallback.

## 7. Step 5: Python in the editor
Reload without restart: `unreal.reload("module")` (PyCore.cpp:2586) for plain modules. `toolset_registry.reload_module(pkg)` unregisters the toolsets in the package, reloads every submodule in dependency order, then re-registers them (_reload.py:164-200). Drive it from outside with reload_remote.py. Not tested here: whether every edit survives, for example a changed USTRUCT layout.
PythonFoundationPackages (PythonFoundationPackages.uplugin, "PythonRequirements", all hash-pinned): certifi 2023.7.22, chardet 3.0.4, charset-normalizer 2.1.1, filelock 3.13.1, fsspec 2023.10.0, idna 2.10, Jinja2 3.1.2, MarkupSafe 2.1.3, mpmath 1.3.0, networkx 3.2.1, numpy 1.26.4, Pillow 10.1.0, protobuf 4.24.0, requests 2.28.1, scipy 1.11.4, sympy 1.13.1, typing-extensions 4.12.2, urllib3 1.25.11. PyTorch is not in this list despite the description. PythonMLPackages is a separate plugin, not opened.
Your own pip packages: yes. A plugin's .uplugin may carry `"PythonRequirements": [{"Platform": "All", "Requirements": [...], "ExtraIndexUrls": [...]}]`. PipInstall merges them into `<Project>/Intermediate/PipInstall/merged_requirements.in` and installs into `<Project>/Intermediate/PipInstall/Lib/site-packages` (PipInstall.cpp:213-302; PythonScriptPluginSettings.h:95-101). Settings, all restart-required: `bRunPipInstallOnStartup` (default true), `bPipStrictHashCheck` (default true, so each requirement needs `--hash=`), `bOfflineOnly`, `OverrideIndexURL`, `ExtraInstallArgs` (h:101-124). Command line `-ForcePipInstallOnInit` (PythonScriptPlugin.cpp:1775). Env `UE_PIPINSTALL_PATH` overrides the target (PipInstall.cpp:186). Install runs at editor start, so a new package means a restart. Python is 3.11, so C-extension packages need a cp311 win_amd64 wheel.
Other path knobs: `StartupScripts`, `AdditionalPaths`, `bIsolateInterpreterEnvironment` (default true) (h:66-81).

## 8. Suggested first actions
1. Time one no-op run of loop (a) and one of loop (b) on the real project. Replace my estimates.
2. Copy ENG\Extras\AgentTools\ProjectTemplate\AGENTS.md into the project and trim it.
3. Write one Python probe toolset in `<Project>/Content/Python` with `init_unreal.py` calling `Registration(...).register()`. Prove it with `mcp_smoke.py live --call <tool>`.
4. Decide Live Coding versus full build once the first runtime C++ class exists.

## Verified by opening
- AgentMode.h and AgentMode.cpp (full), RunResult.h (first 80 lines).
- EXP\ToolsetRegistry: uplugin, toolset_registry\__init__.py, registration.py, demo_toolset.py (full), agent_skill.py, _reload.py (parts), tool_call_impl.py (parts), reload_remote.py; AgentSkill.h, MarkdownAgentSkills.cpp, ToolsetRegistrySettings.h by grep.
- EditorToolset: uplugin, init_unreal.py, toolsets\__init__.py, python_scripting.py (lines 1-140, 530-700, 795-880), blueprint.py head, skills placing_actors, unreal_skill_best_practices, blueprint_basics.
- LiveCodingToolset .h and .cpp (full); PerfToolset StatsToolset.h, PerfToolsetModule.cpp, Build.cs.
- ModelContextProtocol: Settings.h, Settings.cpp, Module.cpp (lines 20-75), adapter cpp (first 120 lines); AllToolsets.uplugin head.
- PythonScriptPlugin: PythonScriptPluginSettings.h and .cpp, protocol comment in PythonScriptRemoteExecution.cpp, remote_execution.py (lines 1-140), PythonScriptCommandlet.cpp, EditorPythonExecuter.cpp (100-170), PipInstall.cpp by grep.
- PythonFoundationPackages.uplugin (full). ENG\Extras\AgentTools: run, mcp, look, Skills READMEs, ProjectTemplate\AGENTS.md, unreal-headless-run SKILL.md; PCG\Skills\SKILL.md head.

## Not verified
- Exact JSON-lines stdout format (OutputDeviceStdOut.cpp read only for the flag).
- That `<Project>/Content/Python/init_unreal.py` runs and that ToolsetRegistry is on in a plain project (inference).
- How a plain synchronous C++ tool reports an error. BlueprintToolsets DSL tool names and error behaviour (only the Python skill text and file names seen).
- Every timing (estimates). Live Coding limits on structural changes.
- Message-box suppression code and the DefaultEngine.ini section name for `bRemoteExecution`.
- That remote execution multicast works on the owner's network. Nothing was run.
- Web sources: none used.
