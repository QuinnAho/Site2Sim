---
updated: 2026-11-27
status: proposed on the night loop (D-014). the stage order is the spec's, the content of each stage is a proposal. the flight side is parked (D-016)
---
# Roadmap

How Site2Sim grows from its foundations into a pipeline that can be trusted. The backbone is the spec's five milestones ([[Spec Site2Sim]]). This note adds what each stage must prove before the next one builds on it, and where the experiments feed in. There are no dates: a stage is done when its proof exists.

Design: [[Architecture]]. Checks: [[Validation]]. Outside software: [[Third Party]]. Open work: [[Board]].

## Stages

| # | Stage | Ends with | Proven by | Waits on |
|---|---|---|---|---|
| 0 | Foundations, done on 2026-11-27 | The gate, CI, the Unreal kit, the frame maths, the flight log slot, and the landscape recipe proven on a tiny fixture | Deliberate failures of the gate and the kit. The probe's read-back after a reload | nothing |
| 1 | Data in hand (milestone 1) | A site package of the first site with its manifest, and a page where the layers line up | The package validator. A rerun gives the same hashes. Terrain, registration and ground cover measured | the first site, and a go for lanes 1b to 1d |
| 2 | Base world (milestone 2) | One command builds the level from the package: terrain, 8 paint layers, a plain material, the georeference | Heights read back from the engine at 100 points. Frames from fixed geographic poses | stage 1, lane 0c |
| 3 | Living world (milestone 3) | Ground material, trees, scatter, grass, water, wind, and stand-ins for tracks and buildings | Canopy cover and tree heights against a canopy model made from lidar. The sim view beside real video | stage 2, the Fab sign-in, the tree asset pick |
| 4 | One command (milestone 4) | A request becomes a level and a report with no hand editing | A second site builds with no code change | stage 3 |
| F | Fly, a side track. Parked by the owner on 2026-11-27 (D-016) | A logged flight replayed, then PX4 flying in the level | Height above ground along a real track. A PX4 mission flown with its home point matching the georeference | C++ build tools, and Linux or WSL2 for PX4 |
| 5 | Scan patch (milestone 5, slice 2) | One scanned patch registered into the base world | The measured seam | its own decision, as the spec says. The owner wants this closer layer next, from low drone and car imagery (D-022). Its research has started |

One change to the spec's order. Its milestone 2 demo is "fly it in SITL". Here stage 2 ends with a camera moved along a path, and the flight stack is a track of its own. The owner has since parked that track: the work is generation only for now (D-016). The first reason still holds for later: the bridge to PX4 needs compiled code, and PX4 does not run natively on Windows ([[PX4 with Unreal]]).

## What each stage adds, and what it leaves out

### 1. Data in hand
- **Adds:** the request and fetch stages, one module per slot, the site grid, the manifest with provenance and a license per layer, the package validator, a golden fixture, the report page.
- **Leaves out:** anything Unreal, buildings, a trained model.
- **Fed by:** the wetness experiment and the lidar experiment ([[Terrain Tools]]), and rules against a small model for ground masks ([[Land Cover Mapping]]).

### 2. Base world
- **Adds:** the `Site2SimBuild` plugin with one build step per file, the `Site2Sim` MCP tools (coordinates to engine and back, height and layer weights at a coordinate), frames from geographic poses.
- **Leaves out:** assets, scatter, anything judged by its look.
- **Fed by:** the landscape probe (x3), now done: the commandlet with rendering allowed, and no flip of the image.

### 3. Living world
- **Adds:** the ground material recipe, tree assets, the PCG graph and its bake, grass, a water plane, wind.
- **Leaves out:** facades, scripted road geometry, a frame-rate limit (frame time is recorded, D-010).
- **Fed by:** assets through Fab (x2), PVE trees with wind (x4, the owner's first choice, D-016) against library tree meshes, grass types against runtime grass, a material built by recipe against the engine's sample material ([[Landscape Material Grass and Water]]).

### 4. One command
- **Adds:** the single entry point, stages that resume, the full report, the first release with a version number.
- **Proof worth having:** a clean clone on a second machine builds site two.

### F. Fly (parked, D-016)
1. **Replay.** A real track drives a camera through the level. No physics and no flight stack, so it needs only stage 2.
2. **A first PX4 spike** on PX4's own built-in physics. Unreal only draws the pose stream, so no physics code is written.
3. **The runtime plugin:** PX4's simulator interface in lockstep, with an inertial unit, GPS, a barometer, a rangefinder traced against the level, and a camera.
- **Leaves out:** any AirSim fork. None lists 5.9, and each pins an old PX4 version.

### 5. Scan patch
- **Adds:** reconstruct, register, cut and blend.
- **Fed by:** the Mesh Terrain experiment ([[Mesh Terrain Deep Dive]]): a small patch, a stamped texture and a carved hole, to see whether the experimental terrain is good enough for overhangs and seams. The base terrain stays on Landscape either way.
- **Why it moved up:** the owner's view after the first terrain level is that a height map alone may not be good enough, and that imagery from closer to the ground should make better recreations (D-022). The first site shows the limit plainly: its gorge walls and rock shelters are overhangs, which a height map cannot hold.

### Later, with no stage yet
Sites outside the US, where the free ground model is 30 m and includes the treetops. Sites larger than one landscape. Urban sites. Exports to USD and 3D Tiles. The kit in its own repo. A runner with a GPU for the Unreal checks. Each starts as an experiment when something needs it.

## How an idea moves

1. **Experiment.** A branch, a lane note with a "decided by" line, and the smallest fixture that can answer it.
2. **Module behind a switch.** Merged, off by default, judged by the same checks as the default.
3. **Default.** One line changes, and the Decision Log says why.
4. **Removal.** The loser's file is deleted, or kept as a named fallback.

A check moves the same way: proposed, measured, proven, gating ([[Validation]]). The queue of experiments is on the [[Board]].

## What would change the plan

| If | Then |
|---|---|
| The commandlet with rendering stops keeping a landscape edit, for example after an engine update | The editor form is the fallback. Both were proven in x3, and the verify probe would go red |
| Rule-based ground masks score badly on the labelled points | The small-model experiment runs, with the win margin it states up front |
| PVE trees are too heavy for the video memory, or a script cannot drive them | Trees come from library meshes and PVE stays an experiment |
| The engine moves to 6.0 | The landscape scripting API changes. Each engine call sits in one module per step, so the change stays local |
| A second project adopts the kit | The kit moves to its own repo (call 4) |
| Real flights over a built site exist | The image and replay rungs of [[Validation]] start to gate, and the site that was flown becomes the golden site |
