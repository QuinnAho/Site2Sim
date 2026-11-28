---
updated: 2026-11-28
lane: 2d
branch: scatter
worktree: .wt/2d
status: go given (D-035). the note is written. it waits for the unreal slot, which lane 2c holds
---
# Lane 2d: the ground scatter, our own graph on a 256 m patch

**The ask:** build the scatter on what Electric Dreams already does, fed from the site's data, with the right parameters exposed (D-032). The pick is approach B: our own small graph in that sample's shape, built by script (D-035). The lane has its go.

**What it is:** the fourth step of stage 2. The ground gets ferns, branches, leaf piles, stones, rubble and reeds, each inside the bounds its paint layer sets (D-022). First on one 256 m patch, judged by frames and numbers. The whole site comes after the owner's look.

## What exists

Checked on 2026-11-28 by reading files. Nothing new was run in Unreal.

- **The picks** ([[Scatter Step - Approaches]]): the graph is B. Grass through grass types and the eight named parameters are taken as recommended, not confirmed. Trees first is still open, so this lane's frames show no trees.
- **The sample's shape** ([[Electric Dreams PCG Graphs]]): the dense floor has no sampler of its own. A small cluster of points is copied onto every tree point, thinned by noise and one knob, dropped onto the ground and spawned by weight. Rocks have their own surface sampler with a slope filter and a spacing rule. No collision on forest plants. A cull distance per class.
- **A graph built by script is proven as far as 3 nodes.** `tools/site2sim-ue/x10/x10_fixture.py:22-29` makes a graph in memory with `add_node_of_type` and `add_edge`, and `:36` sets a graph parameter through Epic's PCG tool. It was dumped back exactly. It was never saved and never generated.
- **Read and never run** ([[UE 5.9 PCG Scatter]]):
  - the landscape's paint weights arrive on points as one attribute per layer, named after the layer, and need a PCG world actor
  - the editor's PCG subsystem has script calls to make a graph, add and connect nodes, spawn a graph instance, set its parameters, run it and wait
  - a component's own generate call is hidden from Python
  - a commandlet builder bakes PCG in a partitioned level, and skips new components unless told to take the normal editing mode
  - one point per row of a data table, which needs a row struct
- **The tree table:** `unreal/trees.csv` in the package, 47,870 rows with a place, a height, a crown radius and a species. 15,963 were detected and 31,907 filled in. About 770 fall in a 256 m square, if spread evenly.
- **The paint layers** are on the landscape, seven of them, read back exactly ([[2b ground material]]).
- **The scatter assets** are installed in the owner's project ([[x2d megascans ground scatter]]): 21 listings, with keepers named per group. Rocks and debris are single Nanite meshes under `Fab/Megascans/3D`. Plants are 3 to 12 mesh variants each under `Fab/Megascans/Plants`. All free, with their links in the experiment's result.
- **How the package names assets today:** `pipeline/src/site2sim/process/surface_tuning.py` holds one row per paint layer, `build.json` 0.4.0 carries a `surface` block per layer, and the check `unreal.surfaces` holds the table to the layers (`pipeline/src/site2sim/validate/surface_checks.py`). The scatter follows the same pattern.
- **A landscape fixture exists:** `tools/ue-kit/probes/make_landscape_fixture.py` makes a 127-vertex landscape with two weight masks, built and read back in x3.
- **PCG is on in the project.** x10's fixture ran in this project.
- **The light and the capture** come from lane [[2c lighting]]. This lane's branch is cut from `light` once 2c passes its gate, so the frames have real light. If 2c is not usable, it is cut from main and the frames say so.

## How the graph is laid out

About 50 nodes, in four branches that share the landscape and the parameters. Each class is one row in the package's table: a paint layer, a branch, its meshes, a density, a scale range, a slope limit and a cull distance.

| Branch | Fed by | Classes | From the sample |
|---|---|---|---|
| Clusters on trees | the tree table's points, on `forest_floor` | lady fern, bracken fern, oak branch, leaf pile, mossy stones | the cluster copied onto tree points, thinned by noise and `ClutterDensity` or `DebrisDensity` |
| Rocks | a surface sampler on `rock` and `bare_soil` | sandstone boulder, small sandstone, pebbles | the slope filter and the spacing rule, `RockDensity` |
| Edges | a surface sampler on `gravel` and `asphalt`, kept where the weight is between 0.2 and 0.8 | concrete chips, asphalt chunk | `RubbleDensity` |
| Water edge | a surface sampler on `water_bed`, kept near its edge the same way | reed grass | `WaterEdgeDensity` |

Left out: the 9 m sandstone slab, which needs placing by hand, the stump, the mushrooms, the clover and the giant reed.

## Built to be swapped

The owner's rule, said again on 2026-11-28: everything built is modular and open to change. For this lane that means four seams, each named in the result.

| What | How it changes |
|---|---|
| **A class** (a fern, a stone) | one row of data in the pipeline's table. Add, drop or retune it with no code change |
| **A branch** (clusters on trees, rocks, edges, water edge) | one file with one function that adds its nodes to the graph. `build.json` lists the branches to run, by name. A new idea, such as logs or wildflowers, is a new file. Dropping one is deleting a file |
| **An input** (where tree points come from, where bounds come from) | one file per source. Tree points come from the table now, and from placed trees once a tree step exists. Bounds come from paint weights now. The branch does not know which source it got |
| **A parameter** | a named number in `build.json`. A new knob is one row and one wire |

Grass is its own step file behind its own switch, so the engine's grass system can be swapped for PCG grass later without touching the graph.

## Steps

1. **Prove the four unknowns on the fixture landscape,** before the real one. One small graph of 6 to 10 nodes, built by script, saved, generated, and read back by a second process.
   - **Paint weights on points.** Route A: the landscape data node with layer weights. Route B, if A fails after 45 minutes: the mask image as a texture, placed by an absolute transform. Proof: every spawned instance sits where the fixture's mask is 0.5 or more.
   - **Points from a table.** Get 20 known points into the graph. Try in this order and keep the first that works: points written straight onto a create-points node, a data table with a row struct, a PCG data asset. Proof: 20 instances within 1 cm of the 20 places in X and Y.
   - **Copy and filter nodes by script.** A 3 point cluster copied onto the 20 points, then a density filter. Proof: 60 instances before the filter, fewer after, the same count on a second run with the same seed.
   - **Generate and save from a script.** Route A: the PCG subsystem's run and wait calls inside the build's own process. Route B: the commandlet builder as a second process. Proof: the second process finds the instances after a reload.
   - One true FAIL: the wrong layer named for the sampler puts instances outside the mask, and the proof says so.
2. **The package names the scatter.** A table in the pipeline's tuning data, one row per class: the scan id, the title, the listing link, the license and the date, the paint layer, the branch, a density per m2, a scale range, a slope limit and a cull distance. `process` writes a `scatter` block into `build.json` (schema 0.5.0, an optional field) with the classes, the eight parameters and the patch's bounds. The manifest records source, date and license per class. A package check `unreal.scatter` holds the table to the layers, with one fault it catches.
3. **The patch.** A 256 m square around the gorge car parks, picked by a small script from the package's masks: it holds at least 5 of the 7 layers at 1% or more each, and at least 300 trees. Its bounds go in the tuning data. The whole site is the same block with no bounds.
4. **The build step,** `step_scatter.py`, one file, after the ground material. It reads only `build.json`. It runs when the file has a scatter block and does nothing without one.
   - It builds the graph by script, in the step's own folder beside the level. The pure rules (which class goes where, the numbers per class) sit in a file beside it and are tested in the gate.
   - The step itself only wires: it reads the branch names from `build.json`, calls each branch's file to add its nodes, and joins them to the shared inputs and parameters. A branch named in the file and missing on disk fails the build with its name.
   - The eight parameters are graph parameters with those names: `Seed`, `ClutterDensity`, `DebrisDensity`, `RockDensity`, `RubbleDensity`, `WaterEdgeDensity`, `GrassDensity`, `CullScale`. The step sets them from `build.json`. On the actor in the editor they can be turned by hand.
   - It finds each mesh by its scan id and fails with the listing's link when one is not installed, the way the ground step does.
   - No collision on anything under 1 m. Cull distances per class from the sample: leaf piles 64 to 128 m, ferns 100 to 200 m, stones and boulders 200 to 400 m, each times `CullScale`.
   - Everything it makes carries the step's tag, so a rerun clears and redoes it alone.
5. **The budget.** Start at 0.5 stored instances per m2 on the forest floor. The patch is 65,536 m2, so about 30,000 instances. Measure, then change the numbers in the tuning data, not in the graph.
6. **Grass through grass types,** a step of its own, `step_grass.py`, behind a switch that is off by default. The ground material gets a grass output fed by the `grass` layer, and one grass type holds the grass clumps and the tall grass at `GrassDensity`. Time box 40 minutes. If a script cannot make the grass type, drop it and say what the engine said.
7. **Checks.**
   - `s2sue check` gets a scatter line when `build.json` has a scatter block. The second process dumps each instance's class and place. The judge, outside the engine, reads the package's mask images and holds:
     - 99% or more of each class's instances sit where their layer's weight is inside the class's limits
     - every instance sits within 1 m of the ground under it, more for classes sunk on purpose
     - the count per class is inside its budget
     - two builds with one seed give the same count and the same places, to 1 cm
   - One true PASS and one true FAIL: a class put on the wrong layer in a scratch build file fails the line.
   - The read-back passes with lane 2b's numbers: heights and weights do not move.
   - The gate: `python tools/gate.py`.
8. **A parameter works.** `ClutterDensity` at 0.1, 0.3 and 0.6 from one pose, and `CullScale` at 0.5 and 1 from one far pose. Counts for each.
9. **Frames for the owner,** 1280 x 720, in `.runs/2d/frames/`, each as `<pose>__before.png` (no scatter) and `<pose>__scatter.png`:
   - one pose at eye height, 1.7 m, on each layer the patch holds
   - one at the edge of the car park, for the rubble
   - two from above the patch, at 30 m and at 120 m
   - the existing `terrain_car_parks`
   - the three `ClutterDensity` frames, and grass off and on if step 6 was kept
   - a verdict per frame, "Works" or "Not yet", from looking at it.
10. **Measured and reported:** stored instances per class and per layer, seconds for the scatter step, the level's size on disk before and after, and video memory sampled the way lane 2c does it. Also the seconds of one round (build, read-back, frames) before and after, and of a rerun of the scatter step alone, which is the loop a tuning change pays for (D-036).

## Decided by

Fixed before the run.

- The fixture's four proofs pass, with the true FAIL.
- The scatter line passes on the patch, with the true FAIL.
- The seams hold: one branch taken out of `build.json`'s list builds a level without that branch's classes and nothing else changed, by the counts.
- The read-back is unchanged.
- The frames, by the owner.
- The numbers: instances per class, build seconds, size on disk, video memory.

## Not in this lane

- Trees. The tree build step waits for its own yes. No posts and no stand-ins.
- The whole site. It is one build after the owner's look at the patch.
- Any asset from the Electric Dreams sample. The pattern is taken, nothing else.
- Assemblies, hand-placed slabs, logs, wildflowers, new Fab installs.
- Runtime generation, PCG grass on the GPU, wind.
- Collision tuning, and the frame cost in a play session.
- Any change to `ue/Config` or the project file. If a PCG interop plugin is needed, stop and say which.

## Reuse check

- The editor's PCG subsystem script calls, and Epic's PCG tools over MCP, before any hand-rolled graph code. x10 already wraps two of them.
- Epic's PCG skills under `Engine/Plugins/PCG/Skills/`: `manual-edit` and `performance`. Read both before the fixture.
- The engine's commandlet builder for PCG, for the bake.
- The engine's landscape grass types, for grass.
- PCG Biome Core was read and set aside: experimental, and no script can configure it ([[UE 5.9 PCG Scatter]]).

## What it changes in the owner's project

One or two new step files in the build plugin, a table in the pipeline, and `build.json` 0.5.0. The 21 scatter assets are already installed there. The generated level changes only when it is rebuilt after the merge.

## Eyes before merge

Scatter is something seen. The lane stays on its branch until the owner has looked at the frames. The builder works in its worktree, on copies of the installed assets and of the package.

## Stop clause

Stop and report after 210 minutes, or if paint weights cannot be put on points by either route after 90 minutes, if the patch stores under 2,000 or over 150,000 instances, if video memory passes 7.8 GB, if the read-back fails and the reason is not found in 20 minutes, if a write to the data drive fails, or if an Unreal process appears that the builder did not start.

## Result: the pipeline half

Built on branch `scatter` with no Unreal process. Steps 2, 3 and 7 of this note, the pipeline and judge parts only.

- **The table:** `process/scatter_tuning.py`, 13 classes (5 forest floor, 3 rocks, 2 edges, 1 water edge, 2 grass), the eight parameters with defaults, the patch rule and the patch bounds as data. `process` writes the `scatter` block in `build.json` 0.5.0 and a `scatter_assets` block (source, date, license per class) in `site.json` 0.6.0. A site with no row in `PATCHES` gets no block. The 126 m golden fixture takes the whole site (bounds null). A 0.4.0 package reads and validates as before, and its `unreal.scatter` line says "no result".
- **The patch:** `python -m site2sim.process.scatter_patch sites/hocking_hills -2000 -66500` from `pipeline/`. Nearest qualifying 256 m square, 4.1 m from the car parks pose, bounds x -15200 to 10400 cm, y -79200 to -53600 cm. Shares: forest floor 41.9%, grass 27.5%, bare soil 6.4%, rock 2.9%, gravel 2.3%, asphalt 19.0%, water bed 0.0%. 381 trees.
- **The stored-instance budget for the patch:** 18,250 (grass not counted, the engine draws it). By class: lady fern 2,748, bracken 2,748, oak branch 1,374, leaf pile 4,122, mossy stones 2,748, boulder 3, small sandstone 18, pebbles 305, concrete chips 2,789, asphalt chunk 1,394, reed 2. The water bed holds 0.0% of the patch, so the reed row has almost nothing to do there. Boulders and reeds are near zero by area.
- **The checks:** `unreal.scatter` on the real package, `PASS validate hocking_hills ... ok unreal.scatter [gating]: 0 problems 13 scatter classes on 7 paint layers, 4 branches`. The true FAIL is the fault `scatter_on_wrong_layer` (lady fern on the water bed), caught in the faults test.
- **The judge:** `tools/site2sim-ue/scatter_judge.py`, pure, four rules. The dump format is at the top of the file. Its numbers are in `s2sue.json` under `scatter`. It is not wired into `s2sue check`. With one dump and no second build the repeat rule says "repeat not run" and the verdict is FAIL, on purpose. One true PASS and one true FAIL per rule in `tests/test_scatter_judge.py`.
- **Gate:** `PASS gate all (72.8s) - 462 tests, 8 skipped, lint clean`, exit 0, run bare. Before: 433 tests.

Not verified: any of it in Unreal. The class densities, scale ranges, slope limits and the grass cull distances are starting guesses, not measured. The judge's weight rule reads the weight bilinearly, the engine's own sampling may differ at layer edges. The budget counts all weight area, not only weights inside the class's range. The listing links and publish dates come from the x2d run's raw replies, not re-read from Fab.
