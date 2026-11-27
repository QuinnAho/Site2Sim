---
updated: 2026-11-27
lane: 0b
branch: kit
worktree: .wt/kit
status: building
---
# Lane 0b: the Unreal kit, first version

**The ask:** go given by the owner on 2026-11-27. The owner chose Epic's own agent tools as the base (D-007), and wants the verification loop generic enough for other Unreal projects (D-002).

**What it is:** the first piece of the generic kit: one command that runs an editor Python script headless and tells the truth about how it went. Everything Unreal in this project will go through it.

## What exists

Read from the engine on 2026-11-27, nothing run yet:

- `Engine/Extras/AgentTools/Skills/unreal-headless-run/SKILL.md`: the recipe. `UnrealEditor-Cmd.exe <project> -AgentMode -run=pythonscript -script=<file>`, the watchdog switches, the result file, the exit codes (0 ok, 1 error, 3 crash, 124 timeout, 125 no progress, 126 hang).
- `Engine/Extras/AgentTools/ue_instances.py`: lists running Unreal processes for a project, with their MCP ports.
- `Engine/Extras/AgentTools/ue_log_digest.py`: reads a log down to its errors.
- `Engine/Extras/AgentTools/mcp/mcp_smoke.py`: a standard-library MCP client.
- `Engine/Extras/AgentTools/look/compare.py`: image comparison, for a later lane.
- The Unreal project is `ue/Site2Sim.uproject`, Blueprint-only. That the editor opens it since the C++ module was removed is not checked yet.
- `tools/gate.py` is the Python gate. Its verdict line and run record are the model to follow.

## Scope

1. `tools/ue-kit/uekit.py`, standard library only, with no project name in it. Project facts live in `tools/ue-kit.json`.
2. **Find the engine** from the project's `EngineAssociation` and the launcher's install record, with an environment variable as override. No machine path in git.
3. **`info`**: the engine version, the project, and whether an Unreal process is already running on it.
4. **`run <script.py>`**: run the script headless under agent mode, with a real GPU (never `-nullrhi`), its own log and result file, the engine's watchdogs and an outer timeout that kills the whole process tree.
5. **One Unreal at a time**: a machine-wide named mutex held for the whole run. A second run refuses with a clear reason. A run also refuses when an editor is already open on the project.
6. **The verdict**: PASS only when the exit code is 0, the result file says `ok`, and the script wrote its own sentinel file. One `PASS` or `FAIL uekit run (time) - reason` line, exit 0 only on pass, and a run record under `.runs/` in the same shape as the gate's.
7. **`editor`**: open the editor with the MCP server on the configured port and return once the port answers. Needed by lane x2.

## Files the builder may touch

`tools/ue-kit/`, `tools/ue-kit.json`, and scratch scripts under `tools/ue-kit/probes/`. Nothing in `ue/` is edited.

## Acceptance checks

- A no-op script passes, and its run record holds the engine version and the seconds the run took. This also proves the project opens.
- A script that raises fails, with the script's error in the reason.
- A script that hangs past the limit fails as timed out, and no Unreal process is left behind.
- A second `run` started while one is running refuses.
- A `run` while `editor` has the project open refuses.
- A script that exits cleanly but writes no sentinel fails.
- Measured and reported: the seconds for the first run and for a second run.

## Reuse check

Adopt Epic's agent mode, result file, instance registry and log digest as they are. Do not copy their code into the repo: call it from the engine folder.

## Not in this lane

The landscape probe, MCP tools of our own, frames, packaging, anything C++.

## Stop clause

Stop and report if the project will not open, if a plugin would have to be enabled in the `.uproject`, or if a deliberate failure cannot be made to fail.
