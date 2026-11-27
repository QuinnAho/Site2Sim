---
updated: 2026-11-27
lane: 0c
branch: mcp
worktree: .wt/mcp
status: in progress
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

Run on 2026-11-27, offline part only. The owner's editor held the Unreal slot for the whole 30-minute wait (12:42 to 13:12), so the stop clause applied and nothing ran in the engine.

**Built:**
- `uekit.py mcp list | describe <toolset> | call <toolset> <tool> --args <json> [--expect <text>]`, in `tools/ue-kit/kitmcp.py`. It uses Epic's client, loaded from the engine folder. Image parts are saved into the run folder, the raw reply goes to `reply.json`, and the run record goes to `run.json` and `history.jsonl` as `run` writes them. It takes no Unreal slot, because it only talks to a server that is already up.
- `uekit.py smoke <scenario.json> [--level <path>] [--no-open]`, in `tools/ue-kit/kitsmoke.py`. If no editor answers it opens one, taking the slot only then, and it closes what it opened. It checks that the toolset is listed, loads the level through `execute_python` (load_level, then load_actors), calls the three tools and judges the answers. `judge()` is a pure function.
- The plugin `tools/ue-kit/VerifyKit/`: content only, toolset `verify_kit.toolset.VerifyKit` with `level_summary`, `trace_points` and `capture_pose`, all with access mode READ. `capture_pose` calls `SceneCaptureToolset.ListWorlds` and `Capture` through `toolset_registry.execute_tool`, then works out the mean and spread with a standard-library PNG reader (`verify_kit/pixels.py`).
- `ue/Site2Sim.uproject`: `AdditionalPluginDirectories: ["../tools/ue-kit"]` and a `VerifyKit` entry, enabled, editor only.
- `make_landscape_fixture.py` also writes `scenario.json`. It has 5 points (nw, ne, sw, se, c), each stepped 10 cm in from its vertex, with the exact surface height there (119.984, 119.984, 100.016, 100.016 and 110.060 m), a 5 cm limit, resolution 127, and one 640 x 360 Unlit pose looking north. Taking the x3 traces as given, the built level would be within 0.5 cm and the flat level about 10 m off at four of the five points.
- Gate step `kit` in `tools/gate.json` (part of `all`): 25 offline tests of the kit.

| Acceptance check | Verdict |
|---|---|
| `python tools/gate.py` on the branch | `PASS gate all (10.8s) - 84 tests, 8 skipped, lint clean` (the 8 skips are the pipeline's data tests, the kit has none) |
| Offline: good call, tool error, refused connection, no content | PASS in the gate. The lines were `PASS uekit mcp ... call TS.good ok`, `FAIL ... tool error: Error: no tool named nope`, `FAIL ... no MCP server at http://127.0.0.1:<port>/mcp: ...` and `FAIL ... reply has no content`. The same good call also passes through Epic's real client where the engine folder exists, and skips where it does not. |
| The gate's true FAIL | A wrong expectation in a kit test gave `FAIL gate kit (10.1s) - 1 failed: ...test_smoke_fails_on_flat_ground` |
| `mcp list` shows the VerifyKit toolset | not run (slot taken) |
| `smoke` on x3_b: PASS | not run. Offline against a fake editor: `PASS uekit smoke` |
| `smoke` on x3_a: FAIL on the heights | not run. Offline: `FAIL ... heights 0/2 within 5 cm, worst a off by 600.0 cm` |
| `smoke --no-open` with no editor: FAIL, no hang | Offline on a closed port: `FAIL ... no editor answers on port <port> and --no-open was given`, in under 15 s |
| `mcp call` with an unknown tool: FAIL | not run in the editor. Offline: the tool-error FAIL above |
| 1,000 traces in one call | not run |
| Seconds: warm `mcp call`, `smoke` from a closed editor | not measured |

**Differs from the research note:** nothing seen yet, since nothing ran in the editor. The registry names a Python toolset `<module>.<Class>`, as Epic's own Python toolsets are named (`editor_toolset.toolsets.python_scripting.PythonScriptingTools`), so this one should be `verify_kit.toolset.VerifyKit`.

**Not verified:**
- That `init_unreal.py` runs for a plugin found through `AdditionalPluginDirectories` (relative paths resolve from the project folder, per ProjectDescriptor.cpp), and that the toolset registers.
- That `list[float]`, `unreal.Vector` and `unreal.Rotator` arguments come through MCP as `{"x","y","z"}` and `{"pitch","yaw","roll"}`, as in Epic's demo toolset.
- What `execute_tool` returns for `Capture`. `find_image` searches the whole answer for a `data` and `mimeType` pair.
- Telling World Partition apart by whether the world has a data layer manager, and the return shape of `get_actor_descs` (both are handled defensively).
- That Unlit gives a frame that is not blank on a landscape with no material.
- Every acceptance check marked "not run" above.

**Next, with the slot:** build x3_b and x3_a, `uekit.py editor`, `uekit.py mcp list --expect verify_kit.toolset.VerifyKit`, `uekit.py smoke <fixture>/scenario.json` and the same with `--level /Game/Sites/_probe/x3_a`, a 1,000-point `mcp call ... trace_points`, an unknown tool, then `editor --stop` and `smoke --no-open`.
