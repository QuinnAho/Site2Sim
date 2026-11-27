---
updated: 2026-11-27
lane: 2a
branch: terrain
worktree: .wt/terrain
status: in progress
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
