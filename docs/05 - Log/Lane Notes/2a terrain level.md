---
updated: 2026-11-27
lane: 2a
branch: terrain, merged
worktree: none
status: merged on 2026-11-27 at e6ecbee, and built in the owner's project
---
# Lane 2a: the real terrain in a level

**The ask:** go given by the owner on 2026-11-27 (D-019).

**What it is:** the first step of stage 2 of the [[Roadmap]]. One command turns the Hocking Hills package into a level with the real terrain and its seven paint layers. No material beyond flat colours, no trees, no sky work. It is also the first real-size landscape: only a 127-vertex fixture has been built so far.

## What exists

- The package for the first site, checked: `sites/hocking_hills/unreal/build.json` (layout 16 x 2 x 63, 2017 vertices, scales, the landscape's location, the height encoding, north up, no flip, the paint layers in order), `height.png` (16-bit), seven `layer_<name>.png` (8-bit, every cell's weights sum to 255) and `trees.csv` ([[1c package]]).
- The landscape recipe, run on a fixture ([[x3 landscape probe]]): create a World Partition level, create the landscape, add paint layers, import the height image and the weight images, save. It works as the commandlet with `-AllowCommandletRendering`. The plain commandlet leaves the terrain flat. A north-up image needs no flip.
- The kit: `python tools/ue-kit/uekit.py run <script>` with exit code, result file and sentinel, and `--no-progress-sec` for the cold shader cache.
- Lane 0c's three tools (a level summary, traces at points, a frame from a pose) are merged and proven in the engine, with the `mcp` and `smoke` verbs ([[0c mcp tools]]).
- The build file lists the paint layers by name and image, with no colour. The manifest's class table has a colour for each.

## Scope

1. **The build plugin's first step.** `ue/Plugins/Site2SimBuild/`, content only, editor Python. One file per build step. The first step reads `build.json` and builds the terrain and its paint layers. It reads nothing else and works nothing out: every number comes from the build file.
2. **One command:** `python tools/ue-kit/uekit.py run` on the step, with the package folder as its input. The level lands under `/Game/Sites/<site id>/`, which git ignores.
3. **The package carries its own checkpoints.** `process` writes `unreal/checkpoints.json`: 100 named points with the height the level must have there, and 20 with their paint weights, in engine units. The build file gains a display colour per paint layer. Both are optional fields, so the versions go up by a minor step, and a package check holds the checkpoints to the layers.
4. **A read-back check in a second process:** load the level, read heights and paint weights at the checkpoints, by the landscape's own data and by traces, and judge them outside the engine with a pure function. It fails the run when a height is off by more than 2 height steps or a weight by more than 2 of 255.
5. **Frames for the owner:** four frames from fixed poses over the gorge, the lake, the car parks and the whole site, and one in the collision view. A plain material that shows each paint layer in its colour is wanted for these frames and has a time box of its own: a material built by script has only been read about, never run.
6. **Measured and reported:** seconds for the build and the check, peak video memory if the engine reports it, the level's size on disk.

## Decided by

The read-back numbers and the frames. A pass is the real terrain in a level, built by one command with no hand step, that a second process reads back within the limits.

## Not in this lane

A landscape material, trees, grass, water, sky, the PCG graph, Nanite, the MCP tools, anything C++.

## What it changes in the owner's project

One new plugin folder under `ue/Plugins/`, and its entry in the project file. Generated levels stay out of git.

## Eyes before merge

A level is something seen. The lane stays on its branch until the owner has looked at the frames. After the merge the orchestrator builds the level in the owner's own project, so it can be opened in the editor.

## Stop clause

Stop and report if the 2017-vertex landscape will not build on the 8 GB card, if the read-back disagrees with the package and the reason is not found in 20 minutes, or if the engine wants a hand step. If the coloured material is not working after 30 minutes, drop it, take the frames with the default material and the collision view, and say so.

## Result

Run 2026-11-27 on UE 5.9.0 in the `.wt/terrain` worktree, real GPU (8018 MB adapter), never `-nullrhi`. Package: a scratch copy of `sites/hocking_hills` under `.runs/`, then `process` run once on the real package, which now has the same `build.json` and `checkpoints.json` bytes. Validate on it: `PASS validate hocking_hills - 36 checks, 32 passed`.

**Commands** (from the worktree root, Git Bash needs `MSYS_NO_PATHCONV=1`):

- build: `python tools/site2sim-ue/s2sue.py build <package> --level /Game/Sites/hocking_hills/hocking_hills` (runs `uekit.py run` on the plugin's runner with `-AllowCommandletRendering`)
- check: `python tools/site2sim-ue/s2sue.py check <package> --level /Game/Sites/hocking_hills/hocking_hills`
- frames: `python tools/site2sim-ue/s2sue.py frames <package> --level ... --poses tools/site2sim-ue/poses/hocking_hills.json --out .runs/previews`
- view: `python tools/site2sim-ue/s2sue.py view start_view --poses tools/site2sim-ue/poses/hocking_hills.json` (an editor with its MCP server must be open)

**What was built.**
- Package side:
  - `unreal/checkpoints.json`: 100 height points and 20 weight points, picked by a seeded rule. It takes the highest point, the lowest, the 12 steepest kept apart, each paint layer's middle plus seeded picks where that layer is strongest, then blends, then seeded picks anywhere.
  - `build.json` 0.3.0 with a colour per paint layer and a `start` block, plus the schemas.
  - The check `unreal.checkpoints` with its fault `checkpoint_height_off`, and the fault `start_at_origin` for `unreal.build_matches`.
- Engine side: `ue/Plugins/Site2SimBuild/`, editor Python only, one file per step (`step_terrain`, `step_sun`, `step_start`, `step_preview_material`) and a thin runner. Every actor carries `s2s.<step>`. A rerun clears the requested steps, saves, then builds.
- The project's own Unreal checks live in `tools/site2sim-ue/`, a proposed home outside the generic kit: the in-engine reader, the pure judge with its tests in the gate, the CLI and the poses.

**Verdict lines:**

| Run | Line |
|---|---|
| first build, cold shader cache (terrain, sun) | `PASS uekit run (315.5s) - built /Game/Sites/hocking_hills/hocking_hills (step_terrain, step_sun)` |
| fresh full build, warm | `PASS s2sue build (69.8s) - ... (step_terrain, step_sun, step_start, step_preview_material)` |
| full rebuild of the existing level | `PASS s2sue build (113.0s) - ...`, 70 actor files on disk before and after |
| read-back on the final level | `PASS s2sue check (40.7s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| true FAIL, Z scale 10% high in a scratch `build.json` | `FAIL s2sue check (42.5s) - merged: 100/100 heights off by more than 2 steps, worst low 536.78 cm (2748.3 steps); trace: 100/100 heights off ...` |
| true FAIL, player start left at the origin | `FAIL s2sue check (45.0s) - no ground under the player start at [0.0, 0.0, 0.0]` |
| frames | `PASS s2sue frames (94.7s) - 6 frames ... terrain_gorge spread 71.5, terrain_lake 43.6, terrain_car_parks 66.7, terrain_site 67.6, terrain_gorge_collision 26.7, start_view 66.5` |

**Read-back numbers.** One height step is 0.1953 cm (Z scale 25). The merged heights match the package exactly at all 100 points (0.000 cm). Straight-down traces are worst at `bare_soil_middle`, 0.082 cm (0.42 steps). The 140 weights (20 points x 7 layers) match to 0.00007 of 255. The landscape actor sits on `location_cm` to the centimetre: -100800, -100800, 27238.17.

**Measured.**
- Build: 315.5 s on a cold shader cache, 269.5 s of it the first save. Warm: 64 to 70 s for a new level, 113 s for a full rebuild of an existing one. `create_landscape` takes 16 to 24 s, and all seven weight imports take about 1 s together.
- Check: 40 to 45 s, of which the merged height read is 19.6 s and the 100 traces 0.006 s.
- On disk: 37 MB for the level's 70 external actor files (one landscape, 64 streaming proxies, sun, sky light, player start, the minimap and data layers), plus 72 KB for the map, the layer infos and the material.
- Video memory: the commandlet reports only the adapter (8018 MB) and a 4567 MB texture pool, not a peak.
- The 2017-vertex landscape built on the 8 GB card without trouble.

**What the engine proved different from what was read or from the fixture:**

- `create_landscape` takes the landscape's centre, not the actor's corner that `build.json` gives. The step adds half the quads times the scale, then checks the actor lands on the stated corner. The function's last argument is the World Partition grid size (2 components per proxy, so 64 proxies), not a LOD flag.
- A rerun of the terrain step cannot recreate the layer infos ("already exists"), and cannot delete them while the editor holds them (an ensure in `ForceDeleteObjects`). The step reuses them.
- Deleting an asset folder collects garbage, which drops deleted actors' pending packages. A save after that left a second landscape and a second sun on disk (137 actor files). The runner now clears every step and saves before it builds, and the check fails on a second landscape.
- A sky light with real-time capture and no sky atmosphere writes a red warning over every frame. Real-time capture is now off. Shadows are black without an atmosphere.
- The first capture from a pose catches textures still streaming: proxies near the camera showed the default material or flat low-mip patches. The frames verb now loads once, sets `r.Streaming.FullyLoadUsedTextures 1`, waits, takes every pose once to warm it, then takes it for real.
- Git Bash turned `/Game/...` into `C:/Program Files/Git/Game/...`. `s2sue` now refuses a level path that does not start with `/Game/`.

**The coloured material worked** on the first run, by script: one landscape layer blend node with a flat colour per layer (`const_layer_input`, from `build.json`'s colours turned from sRGB to linear) into base colour. It compiled with no errors in 2 s.

**Frames** in `.runs/previews/` at 1280 x 720:

- `terrain_gorge.png`: the gorge from the south-east, walls and floor in their shapes. The walls are black in shadow and the sunlit slopes wash out pale green.
- `terrain_lake.png`: the lake in blue with the shore trail and the wooded hills around it. The clearest frame.
- `terrain_car_parks.png`: three grey asphalt rows with grass between them, the roads around them, and the gorge's dark wall in front. The sunlit ground washes out.
- `terrain_site.png`: the whole site from the south. The gorge, the lake, the roads and the car parks all read. The sky is black.
- `terrain_gorge_collision.png`: the gorge in the collision view, continuous, the same shapes as the lit frame.
- `start_view.png`: the `start_view` pose, about 150 m above the ground south of the centre, looking north.

**The owner's report: "you need to be higher we start under the terrain".** The level's origin is at height zero and the terrain sits 218 to 326 m above it, so an editor view or a play session that starts at the origin is under the ground. What changed:

- `build.json` has a `start` block, written by `process`, over the centre vertex 2 m above the ground there, facing north (yaw -90). `step_start` places a tagged Player Start there.
- The check traces down from the Player Start, and the ground must be 1 to 5 m below it. It reads 2.00 m. Left at the origin, it fails.
- The landscape, `location_cm` and the height encoding did not move.
- **The saved editor view cannot be set by script** (read in the engine source, not run). 5.9 keeps it in `UWorld::EditorViews`, marked only `NonTransactional`, so Python cannot reach it. A per-user copy in `LevelEditorViewportSettings.EditorViews` (config) wins when the level loads.
- The helper `s2sue.py view <pose>` moves an open editor's perspective view through `UnrealEditorSubsystem.set_level_viewport_camera_info`. It is proven on the agent's own editor: the view read back as (0, 40000, 46000), pitch -20, yaw -90. It needs an editor started with its MCP server.

**Not verified:**

- A play session from the Player Start: only its trace was checked.
- The `view` helper on a level opened by a person, and whether the editor then saves that view as the level's own.
- Peak video memory.
- Rebuilding one step alone after the save-before-build change. The sun step alone was proven before that change, and a full rebuild after it.
- Ambient light: a sky light without an atmosphere gives none, so shadows are black.
- The report page in the real package was not regenerated, and still describes the old manifest.

## After the merge

Run by the orchestrator on 2026-11-27, after the owner's OK (D-023).

- **Merged in order:** the branch's seven commits went onto main with no conflict, head `e6ecbee`. The gate on that head, with the downloaded data present: `PASS gate all (79.9s) - 384 tests, lint clean`.
- **The package:** `validate` from main on the real package: `PASS validate hocking_hills - 36 checks, 32 passed`.
- **Built in the owner's own project,** from the main checkout with no editor open:
  - `PASS s2sue build (76.1s) - built /Game/Sites/hocking_hills/hocking_hills (step_terrain, step_sun, step_start, step_preview_material)`
  - `PASS s2sue check (45.1s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`
  - `PASS s2sue frames (104.6s) - 6 frames`, with the same pixel spreads as on the branch. The orchestrator looked at `terrain_site` and `start_view`: the gorge, the lake, the roads and the car parks all read, and the sky is black.
- **On disk:** 70 actor files, 37 MB, ignored by git. `git status` was clean after all three runs.
- **To open it:** `python tools/ue-kit/uekit.py editor`, open `/Game/Sites/hocking_hills/hocking_hills`, then `python tools/site2sim-ue/s2sue.py view start_view --poses tools/site2sim-ue/poses/hocking_hills.json`. The frames are in `.runs/previews/` on the dev PC.
- **Still not verified:** a play session, the `view` helper on an editor a person opened, and peak video memory.

