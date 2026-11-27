# Site2Sim

One command turns a real-world site into a georeferenced Unreal 5.9 level a drone can fly in SITL.
Python outside the engine decides what the world contains and writes a site package. A thin Unreal step only builds from it.

## Memory

The vault is `docs/`. Read `docs/00 - Start Here.md`, then `docs/06 - Tasks/Board.md`. Open another note only when the task touches it.

- Decisions go in `docs/05 - Log/Decision Log.md`.
- Write back in the same turn: the Board, and a few Devlog lines per milestone.
- Modes, lanes and the gate: `docs/04 - Workflow/How We Work.md`.

## This repo is public

- No personal names, employer names, emails, account names, machine names or local user paths in any file or commit message. Say "the owner".
- Decisions are recorded in plain words. The owner's exact words stay in private notes, not here.
- Real site coordinates never go in git. Public example sites are fine.
- A local pre-push hook scans for private terms. The term list is not in the repo.
- Every push is publishing. Scan staged files for secrets first.

## Who owns what

- `docs/01 - Spec/` is the owner's. Propose changes there, and edit only when asked.
- `ue/` is the Unreal project. The owner made it and works in it. Check for a running editor before any Unreal command, and never save a map or asset that is open.
- Everything else is built by agents, lane by lane, on the owner's go.

## Hard rules

- The site package is the only thing the Unreal step reads. No map-data logic inside the engine.
- Every stage and build step is a slot with swappable modules, one file each. An idea is a new module, not a rewrite.
- The engine is pinned at 5.9.0. Experimental features sit behind a switch that is off by default.
- One Unreal process on the dev PC at a time. The Unreal build needs a real GPU, so never pass `-nullrhi` to a step that touches the landscape.
- A step that touches the landscape runs as the commandlet with `-AllowCommandletRendering`. The plain commandlet saves the data but leaves the terrain flat.
- Site packages, caches, downloaded data and generated levels never go in git (`sites/`, `cache/`, `data/`, `ue/Content/Sites/`).
- Every data layer records its source, date and license in the manifest. Nothing research-only or non-commercial in the default path.
- Environments and caches stay inside the repo folder, ignored by git. Nothing goes in the user profile.
- Research notes say what was read, not what was run. Prove a recipe on a small fixture before building on it.
- Physically accurate, and metric. A level keeps real heights, real sizes and real positions. A convenience never moves the data: fix it some other way (D-022).
- Map data sets bounds. The aerial image and the map layers decide where things go, and are never projected onto the geometry as its material. Materials come from real assets inside those bounds (D-022).

## Checks

`python tools/gate.py` is the only gate: lint, then tests, one PASS or FAIL line, exit 0 only on pass. Run it bare, never through a pipe. Its config is `tools/gate.json`, and each run leaves a record under `.runs/`.

- Tests that need downloaded data read `S2S_DATA_DIR` (default `data/`) and skip when it is absent. A verdict that says "skipped" is not full proof.
- A new check is trusted only after one true PASS and one true FAIL.
- Unreal scripts run through `python tools/ue-kit/uekit.py run <script.py>`. It passes only on exit code 0, an `ok` result file and the script's own sentinel.
- `uekit.py mcp call <toolset> <tool> --args <json>` calls a tool in a running editor, and `uekit.py smoke <scenario.json>` proves the whole chain on a level whose heights are known. The kit's offline tests are in the gate. Nothing that needs Unreal is.

## Python

The pipeline lives in `pipeline/` and is run with `uv`: `cd pipeline && uv sync`, then `uv run ...`. Add a dependency only when a lane needs it, and commit `uv.lock` with it.

## Git

- Commits: all lowercase, casual, two sentences at most, no co-author line.
- Push is allowed. `ue/Saved/` holds a login code in its logs and must stay ignored.
