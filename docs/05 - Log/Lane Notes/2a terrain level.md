---
updated: 2026-11-27
lane: 2a
branch: none yet
worktree: none yet
status: proposed. waits for the owner's go and the Unreal slot
---
# Lane 2a: the real terrain in a level

**The ask:** none yet. The orchestrator asked the owner on 2026-11-27 whether to build the real terrain in a level as soon as the package had heights. This note is the scope that a "go" would start.

**What it is:** the first step of stage 2 of the [[Roadmap]]. One command turns the Hocking Hills package into a level with the real terrain and its seven paint layers. No material beyond flat colours, no trees, no sky work. It is also the first real-size landscape: only a 127-vertex fixture has been built so far.

## What exists

- The package for the first site, checked: `sites/hocking_hills/unreal/build.json` (layout 16 x 2 x 63, 2017 vertices, scales, the landscape's location, the height encoding, north up, no flip, the paint layers in order), `height.png` (16-bit), seven `layer_<name>.png` (8-bit, every cell's weights sum to 255) and `trees.csv` ([[1c package]]).
- The landscape recipe, run on a fixture ([[x3 landscape probe]]): create a World Partition level, create the landscape, add paint layers, import the height image and the weight images, save. It works as the commandlet with `-AllowCommandletRendering`. The plain commandlet leaves the terrain flat. A north-up image needs no flip.
- The kit: `python tools/ue-kit/uekit.py run <script>` with exit code, result file and sentinel, and `--no-progress-sec` for the cold shader cache.
- Lane 0c's three tools (a level summary, traces at points, a frame from a pose) are built on a branch, and their editor checks have not run. This lane does not wait for them: it can read heights back through the landscape calls the probe used.

## Scope

1. **The build plugin's first step.** `ue/Plugins/Site2SimBuild/`, content only, editor Python. One file per build step. The first step reads `build.json` and builds the terrain and its paint layers. It reads nothing else and works nothing out: every number comes from the build file.
2. **One command:** `python tools/ue-kit/uekit.py run` on the step, with the package folder as its input. The level lands under `/Game/Sites/<site id>/`, which git ignores.
3. **A read-back check in a second process:** load the level, read the heights at 100 named points and the paint weights at 20, and compare with the package's own layers. It fails the run when a height is off by more than 2 height steps or a weight by more than 2 of 255.
4. **Frames for the owner:** four frames from fixed poses over the gorge, the lake, the car parks and the whole site, in a lit view with flat colours per paint layer, and one in the collision view.
5. **Measured and reported:** seconds for the build and the check, peak video memory if the engine reports it, the level's size on disk.

## Decided by

The read-back numbers and the frames. A pass is the real terrain in a level, built by one command with no hand step, that a second process reads back within the limits.

## Not in this lane

A landscape material, trees, grass, water, sky, the PCG graph, Nanite, the MCP tools, anything C++.

## What it changes in the owner's project

One new plugin folder under `ue/Plugins/`, and its entry in the project file. Generated levels stay out of git.

## Stop clause

Stop and report if the 2017-vertex landscape will not build on the 8 GB card, if the read-back disagrees with the package and the reason is not found in 20 minutes, or if the engine wants a hand step.
