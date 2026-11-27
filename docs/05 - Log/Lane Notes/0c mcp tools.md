---
updated: 2026-11-27
lane: 0c
branch: mcp
worktree: .wt/mcp
status: done, merged on 2026-11-27
---
# Lane 0c: the MCP client, three VerifyKit tools, a smoke check

**The ask:** go given by the owner on 2026-11-27 (D-016). The owner wants an extensive set of MCP tools as part of the verification loop, generic enough for other Unreal projects (D-002).

**What it is:** the second piece of the generic kit. A command-line client, so any script or agent can call the editor's tools and get a verdict. The first three tools of our own. One smoke check that proves the whole chain on a level whose heights are known.

**Why these three tools:** stage 2 has to prove that a built level matches its package. That needs three things the engine's own toolsets do not give in a form a check can use ([[MCP Toolset Catalogue]]): what is in the level, the height of the ground at named points, and a frame from a named pose.

## What exists

Run on 2026-11-27:

- `tools/ue-kit/uekit.py` has `info`, `run` and `editor`. `editor` opens the project with the MCP server on port 8000 and waits for it (`do_editor`). One Unreal at a time is a named mutex (`MUTEX_NAME`).
- The server shows four tools only: `list_toolsets`, `describe_toolsets` (takes `toolset_names` and `include_schemas`), `describe_tools`, and `call_tool` (takes `toolset_name`, `tool_name`, `arguments`). Every real tool is reached through `call_tool`.
- Epic's client, `Engine/Extras/AgentTools/mcp/mcp_smoke.py`: `Client(url)`, `initialize()`, `call(name, arguments)`, `close()`, and the fake server its self-test uses. A one-off script on it loaded a level, listed worlds and saved captures.
- Toolset names have two parts, for example `SceneCaptureToolset.SceneCaptureToolset` and `editor_toolset.toolsets.python_scripting.PythonScriptingTools`. `execute_python` takes `{"script": {"content": ..., "language": "Python"}}` and returns the last expression.
- The landscape probe: `tools/ue-kit/probes/make_landscape_fixture.py`, `landscape_build.py` and `landscape_verify.py`. Built with rendering allowed, traces at 5 points read 119.98, 119.98, 100.02, 100.02 and 110.06 m. Built by the plain commandlet, the terrain is flat at 110.06 m ([[x3 landscape probe]]).
- After `load_level` on a World Partition level, the actors have to be loaded with `WorldPartitionBlueprintLibrary.load_actors` before any read. A hit result is read with `to_tuple()`.

Read and not run ([[Agent Iteration and Custom Tools]], sections 4a and 7):

- A Python toolset is a class on `unreal.ToolsetDefinition` under `@unreal.uclass()`. Each tool is a static method under `@toolset_registry.tool_call` with typed arguments. It is registered from an `init_unreal.py` in a plugin's `Content/Python`, and `toolset_registry.reload_module` reloads it in a running editor.
- Not verified: that a plugin reached through `AdditionalPluginDirectories` gets its `init_unreal.py` run, and that the toolset registry plugin is on in this project.

## Scope

1. **`uekit.py mcp`**: `mcp list`, `mcp describe <toolset>`, and `mcp call <toolset> <tool> --args <json>`. It uses Epic's client from the engine folder and does not copy it. Image parts of a reply are saved into the run folder. One PASS or FAIL line, exit 0 only on pass, and a run record like the one `run` writes.
2. **The VerifyKit plugin** at `tools/ue-kit/VerifyKit/`: content only, Python only, with no project name in it. The project reaches it through `AdditionalPluginDirectories` in the `.uproject`. That is the lane's one edit under `ue/`.
3. **Three tools,** read-only, with engine units in and out (centimetres and degrees):
   - `level_summary`: the level's path, whether it is World Partition, actor counts by class, the bounds, and for each landscape its resolution, component count, edit layers and paint layers.
   - `trace_points`: straight-down traces at a list of X and Y. For each one: hit or not, the hit point, the normal, the actor, and the physical material's name. At least 1,000 points in one call.
   - `capture_pose`: a frame from a location, a rotation and a field of view, in a named view mode, saved as a PNG in a folder the caller names. It returns the path, the size, and the mean and spread of the pixel values, so a blank frame can be told from a real one.
4. **`uekit.py smoke <scenario.json>`**: open the editor if none is up, check the toolset is listed, load the scenario's level, call the three tools, compare with the scenario's expected values, and close what it opened. One verdict line and a run record.
5. **The scenario for the probe level,** written by the fixture maker: the level, 5 points with their heights and a 5 cm limit, the expected landscape resolution (127), and one pose.

## Names are an interface

The tools `level_summary`, `trace_points` and `capture_pose`, and the verbs `mcp` and `smoke`. Renaming one later needs a Decision Log entry ([[Architecture]], contract 4).

## Files the builder may touch

`tools/ue-kit/`, `tools/ue-kit.json`, `ue/Site2Sim.uproject` (the plugin folder and plugin entries only), `tools/gate.json` only to add a step for the kit's own offline tests, and the Result section of this note.

## Acceptance checks

- `python tools/gate.py` passes on the committed branch.
- Offline, inside the gate: the `mcp` verb against a fake server. A good call passes. A tool error, a refused connection and a reply with no content each fail, with the reason in the line.
- With the editor: `mcp list` shows the VerifyKit toolset.
- `smoke` on the level built with rendering: PASS, 5 heights within 5 cm, resolution 127, and a PNG of the asked size that is not blank.
- `smoke` on the level built by the plain commandlet: FAIL on the heights. This is the check's true FAIL.
- `smoke` with no editor up and told not to open one: FAIL, with no hang.
- `mcp call` with an unknown tool: FAIL.
- 1,000 traces in one call, with the seconds it took.
- Measured and reported: the seconds for a warm `mcp call`, and for a full `smoke` from a closed editor.

## Reuse check

Epic's client and fake server, the engine's capture and trace calls, and the toolset registry. No new dependency: the kit stays standard library only, and the plugin uses only what the editor's Python already has.

## Not in this lane

The Site2Sim toolset (coordinates, layer weights at a coordinate: stage 2). Frame timings, waits, sweeps, saving a level. Image comparison. Anything C++. The Fab experiment.

## The Unreal slot

One Unreal process at a time, and the owner's open editor takes the slot. The builder checks before every Unreal command, never stops a process it did not start, and does the offline part first.

## Stop clause

Stop and report if the toolset cannot be registered from a plugin folder outside `ue/` after 30 minutes of trying, if a tool turns out to need C++, or if the Unreal slot is still taken 30 minutes after the offline part is done.

## Result

Offline part built on 2026-11-27 while the owner's editor held the slot. Editor part run the same day, once the slot was free. Engine 5.9.0.

**Built:**
- `uekit.py mcp list | describe <toolset> | call <toolset> <tool> --args <json> [--expect <text>]`, in `tools/ue-kit/kitmcp.py`. It uses Epic's client from the engine folder. Image parts go into the run folder, the raw reply to `reply.json`, the run record to `run.json` and `history.jsonl`.
- `uekit.py smoke <scenario.json> [--level <path>] [--no-open]`, in `tools/ue-kit/kitsmoke.py`. It opens an editor only if none answers, and closes what it opened. `judge()` is pure.
- `uekit.py editor` now waits until the editor runs tools, not just until the port answers (`kitmcp.wait_ready`). `editor --stop` asks the editor to quit through MCP (`kitmcp.ask_quit`, which calls `quit_editor`) and kills it only if it is still up after `editor_quit_wait_sec`.
- The plugin `tools/ue-kit/VerifyKit/`: content only, toolset `verify_kit.toolset.VerifyKit` with `level_summary`, `trace_points` and `capture_pose`, all READ.
- The probe fixture now carries a sun (`fixture.json` key `sun`), and `landscape_build.py` adds one movable directional light, so a Lit frame of the probe level is not black.
- Gate step `kit`: 30 offline tests of the kit.

| Acceptance check | Verdict |
|---|---|
| `python tools/gate.py` on the branch | `PASS gate all (67.2s) - 352 tests, lint clean` (with `S2S_DATA_DIR` at the main data folder) |
| Offline: good call, tool error, refused connection, no content | PASS in the gate, as before |
| `mcp list` shows the VerifyKit toolset | `PASS uekit mcp (0.2s) - list ok, 1 text, 0 image parts, 0.07s` with `--expect verify_kit.toolset.VerifyKit`. The first try, 25 s after start, gave `FAIL ... tool error: Not run: the Unreal Editor is running a slow task` (fixed, see below) |
| `smoke` on x3_b (built with rendering): PASS | `PASS uekit smoke (4.2s) - resolution 127, 5/5 heights within 5 cm (worst 0.0 cm), frame south_overview 640x360 spread 45.9` |
| `smoke` on x3_a (plain commandlet): FAIL on the heights | `FAIL uekit smoke (3.5s) - heights 1/5 within 5 cm, worst sw off by 1004.4 cm`. The true FAIL |
| `smoke --no-open` with no editor: FAIL, no hang | `FAIL uekit smoke (2.1s) - no editor answers on port 8000 and --no-open was given` |
| `mcp call` with an unknown tool: FAIL | `FAIL uekit mcp (1.2s) - tool error: Unknown tool no_such_tool in toolset verify_kit.toolset.VerifyKit. Closest tools: capture_pose, trace_points, level_summary`. An unknown toolset gives `FAIL ... Toolset 'no.such.Toolset' not found` |
| 1,000 traces in one call | `PASS uekit mcp (1.4s) - call verify_kit.toolset.VerifyKit.trace_points ok`: 1000 points, 1000 hits, 0.081 s inside the engine, 1.34 s for the call |
| `smoke` from a closed editor, after the fixes, on x3_c (x3_b plus the sun) | `PASS uekit smoke (31.2s) - resolution 127, 5/5 heights within 5 cm (worst 0.0 cm), frame south_overview 640x360 spread 45.9` |

The 5 traces on x3_b read 11998.409, 11998.405, 10001.581, 10001.580 and 11005.972 cm, against 11998.413, 11998.413, 10001.587, 10001.587 and 11005.976 expected: all within 0.01 cm.

**Seconds, measured:**
- Warm `mcp call`, one fresh session per call: 1.0 to 1.4 s. Inside one session, calls after the first take 0.02 to 0.7 s (`level_summary` 0.03, `trace_points` 0.02, `capture_pose` 0.24 to 0.57, the `execute_python` level load 0.7 to 1.1).
- `uekit.py editor` from closed: 24 s, of which 7 s busy with the slow task.
- Full `smoke` from a closed editor: 58.5 s with the old stop (30 s of it waiting for a close that never came), 31.2 s with the quit through MCP.
- `smoke` with the editor already up: 3.5 to 4.2 s.
- `editor --stop`: 32 s by taskkill (forced in the end), about 6 s by `quit_editor`.

**Frames** (in `.runs/previews/` of the main checkout, ignored), 1280 x 720 from the south overview pose on x3_c:
- `verifykit_capture_lit.png`: the grey checker landscape with the bump in the north east, lit from the south east, its far side in shadow. Mean 53.2, spread 51.9. The same pose on x3_b, which has no light, was black (mean 0.09, spread 0.29). The engine's own `SceneCaptureToolset.Capture` gave the same numbers there, so the black came from the level, not the tool.
- `verifykit_capture_collision.png` (VisibilityCollision): the flat grey collision surface with the bump shaded. Mean 63.3, spread 61.1.

**What the engine proved wrong:**
- A fresh editor answers `initialize` well before it runs tools. For about 7 to 10 s every tool, even `list_toolsets`, is refused with "the Unreal Editor is running a slow task". `editor` used to return then, so a smoke from a closed editor would have failed. It now waits for a tool to run (`busy_marker`, `ready_wait_sec` and `ready_retry_sec` in `tools/ue-kit.json`).
- `taskkill` without `/F` never closed the editor: 30 s, then a forced kill, and the log has no exit lines. `quit_editor` through `execute_python` exits cleanly in about 6 s. Its reply is `tool error: Canceled`, since the editor exits mid call, so the kit judges by the process.
- `level_summary` gave `bounds: null` for a World Partition landscape. The `Landscape` actor holds no components, its streaming proxies do. It now uses `Landscape.get_loaded_bounds()`.
- `capture_pose` wrote paths with mixed slashes. Now normalised.
- A new probe level has no light, so Lit is black. The fixture now adds a sun.

**What the guesses got right:**
- The plugin is found through `AdditionalPluginDirectories` ("Mounting External plugin VerifyKit"), its `init_unreal.py` runs at start (159 ms), and the toolset registers as `verify_kit.toolset.VerifyKit`.
- `list[float]` comes through as an array of numbers, `unreal.Vector` as `{x,y,z}` and `unreal.Rotator` as `{pitch,yaw,roll}`, with the docstring `Args` as descriptions.
- `execute_tool` inside the editor hands back the capture with the image inline, and `find_image` finds it. Over MCP the same `Capture` answer carries a `urn:toolresult:` string in `returnValue.image` and the image as a separate part.
- `get_actor_descs()` returned a plain list. World Partition was told apart by the data layer manager (true on x3_b).
- Unlit on a landscape with no material is not blank: the default checker, spread 45.9.

**Differs from the research note:** nothing. `toolset_registry.reload_module(verify_kit)`, run through `execute_python`, re-registered the toolset in the running editor ("Re-instancing VerifyKit after reload", then a `tools/list_changed` broadcast), and the next call ran the new code. No restart was needed.

**Not verified:**
- `level_summary` on a level without World Partition.
- The 100,000-point limit of `trace_points`, and a `--args` that long on a Windows command line.
- Why a fresh MCP session costs about 1 s. The editor log shows about 0.33 s between frames while it is in the background, so the editor's background throttle is the likely cause. Not tested.
- `editor` failing with "answers but runs no tools", and `editor --stop` falling back to a kill. Both are written, and tested offline only.
- x3_a and x3_b were not smoked again after the fixes. The fixes did not touch traces or the judge, and x3_c was smoked from a closed editor instead.
- Captures in a PIE world.

**Next:** stage 2 can call the three tools through `uekit.py mcp` or `smoke`. Turning off the background throttle for the kit's own editor might bring a call down from about 1 s.
