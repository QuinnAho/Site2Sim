---
updated: 2026-11-28
lane: 2d
branch: scatter
worktree: .wt/2d
status: merged to main on 2026-11-28 on the orchestrator's proof (D-037). trees go to lane 2e and grass on by default to 2f (D-038)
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

## Result: the Unreal half

Run 2026-11-28 in the `.wt/2d` worktree, UE 5.9.0, real GPU, never `-nullrhi`, one Unreal process at a time. About 105 minutes against the 210 minute box. The assets are a real copy of the owner's `Content/Fab` (2.1 GB, 458 files) into the worktree.

**How the owner opens it:** open `.wt/2d/ue/Site2Sim.uproject`, then the level `/Game/Sites/hocking_hills/hocking_hills`. In the Outliner click `S2S_Scatter_Area`, then press the Load button in the Details panel: the ground and the plants of the 256 m patch load. Then right-click `S2S_View_Scatter` in the Outliner and pick Pilot: you stand at eye height among the plants. The eight parameters are on the `S2S_Scatter` actor's PCG component. The level is built with the defaults and the scatter on. Why: opened fresh, `S2S_Scatter` and all 64 landscape proxies are unloaded. Force Load on the scatter loads its 16,965 instances but not the ground, and F frames it from about 350 m, past most cull distances. Load on the area loads both (4 proxies and the scatter), and the camera sits 170 cm over the ground at the forest spot the step picks from the tree table (proof in `.runs/2d/loading/`).

**Step 1, the fixture proofs** (the x3 fixture landscape, 127 x 127, two masks; a 17 node graph built by `tools/ue-kit/probes/scatter_fixture_build.py` from the step's own node chains; generated by the step's own editor run; read back by a third process). Lines from `scatter_fixture_proof.py`, in `.runs/2d/proof1/`:

| Proof | Line |
|---|---|
| paint weights on points (route A, the landscape data node) | `PASS weights: 394 of 394 inside the ProbeWest mask` |
| points from a table (the first route, points written onto a create points node) | `PASS table: 20 instances, 20 of 20 places within 1 cm` |
| copy and filter | `PASS copy: 60 copied, 31 after the density filter` |
| generate and save, then a second process | `PASS repeat: 505 instances on the second run, same classes and places` |
| true FAIL, the sampler on the wrong layer | `FAIL weights: 0 of 396 inside the ProbeWest mask, 396 outside (worst x 6271 cm)` |

- Generation: a PCG graph runs only while the editor ticks, and a commandlet does not tick (no synchronous call is exposed, `UPCGComponent::Generate` is hidden from Python). So the graph runs in its own editor process (`uekit.py run --form editor`, `site2sim_build_generate.py`): `ExecuteGraphInstance` through Epic's PCG toolset, then a slate tick callback waits for the result, saves map packages only and quits. `-ExecutePythonScript` quits the editor as soon as the script returns, unless the script calls `EditorPythonScripting.set_keep_python_script_alive(True)` (`EditorPythonExecuter.cpp`). `s2sue build` runs it after the build when `build.json` has a scatter block.
- Two engine facts that cost a round each: an attribute selector set through `PCGAttributePropertySelectorBlueprintHelpers` comes back as the base struct and leaves the node's selector unchanged, so `scatter_graph.selector` fills it from its text form and reads it back. A maths node runs only when both its input pins have data (`PCGMetadataOpElementBase.cpp`), so the same points go into both.

**Step 4, the build step.** `step_scatter.py` only wires: the branch names from `build.json`, one file per branch (`scatter_branch_clusters_on_trees.py`, `_rocks`, `_edges`, `_water_edge`), one file per input (`scatter_input_paint_weights.py`, `scatter_input_trees_table.py`), the node chains in `scatter_graph.py`, the numbers in `scatter_rules.py` (pure, 10 tests), the engine-side numbers in `tuning.py`. 122 nodes for 11 classes. A branch named in `build.json` with no file fails the build with its name. A class whose meshes are not installed fails with its listing link. The graph lives in `step_scatter/` beside the level, the volume is `S2S_Scatter`, not partitioned, generated on demand. Every instance component carries the tag `s2s.scatter.<class>`, which the check reads. No collision on any class (the boulder at its largest scale is under 1 m tall). Cull distances per class from the table, times `CullScale`.
- The parameters: all eight are graph parameters, set on the volume from `build.json`. The six density knobs and `Seed` are wired in the graph and live on the actor. `CullScale` is baked into the cull distances by the step, so turning it on the actor does nothing until the step reruns (the weighted mesh picker takes no attribute overrides). `GrassDensity` belongs to the grass step.
- A knob is the share of the class kept, 0 to 1. A point's density stops at 1, so a noise range past 1 kept everything (measured: every class came out about twice its budget), and a knob above 1 does nothing. To go denser, raise the class's density in the pipeline's table.
- Each class is seeded from its name, not its place in the table, so dropping a branch moves nothing else.
- The runner now clears every step's actors and saves before it deletes any asset folder (`site2sim_build_run.py`). Before, a full rerun left the old scatter volume's file on disk, because the ground material's folder delete collected garbage first.

**Step 5, the budget.** The first build stored 33,150 instances, twice the budget, because of the density clamp above. After the fix, 16,965 on the patch, inside 2,000 to 150,000. Per class (budget in brackets, from the judge): lady fern 3,213 (2,759), bracken 3,183 (2,759), oak branch 1,621 (1,380), leaf pile 4,503 (4,139), mossy stones 3,346 (2,759), sandstone boulder 1 (3), small sandstone 15 (16), pebbles 186 (268), concrete chips 598 (686), asphalt chunk 296 (343), reed grass 3 (4). Per layer: forest floor 15,866, rock and bare soil 202, gravel and asphalt 894, water bed 3. The cluster radius stays 5.5 m.
- The judge's budget changed: density times the patch area where the class's highest layer weight, read bilinearly the way the engine reads it, is inside its weight range (4 x 4 points a cell). Before, it was density times the summed weight, which put the edge classes at less than half of what the graph places on a mid-weight band.

**Step 6, grass.** `step_grass.py` is behind `tuning.SCATTER_GRASS`, off. A script can make it (probe `grass_type_probe.py`: `PASS ... grass type made, grass output set`). With the switch on it built one grass type with 6 varieties (grass clumps 100 and tall grass 33 per 10 x 10 m per mesh) and the ground material's grass output fed by the `grass` layer, compiled clean, 0.7 s. The grass did not show in the capture (`scatter_eye_rock_soil__grass_on`, `scatter_above_30m__grass_on`): the kit's editor draws 64 frames, and whether the engine builds grass in that time is not known. Stopped at about 20 minutes of the 40.

**Step 7, checks.**

| Run | Line |
|---|---|
| the scatter line, true PASS (an earlier seed set, commit 44afa8d) | `PASS s2sue check (46.4s) - PASS scatter: 16973 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok, light: ..., merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| true FAIL, lady fern put on `water_bed` in a scratch build file | `FAIL scatter: ... weights FAIL, lady_fern: 0.0% of 3256 sit in weight 0.5 to 1 on water_bed, want 99%, ground ok, counts FAIL, ...` |
| the level as left (seeded by name) | `FAIL scatter: 16965 instances in 11 classes, weights FAIL, pebbles: 98.9% of 186 sit in weight 0.5 to 1 on rock/bare_soil, want 99%, ground ok, counts ok, repeat ok` |

- Why the level as left fails: the landscape's merged weights differ from the package's masks at 412 of 28.5 million layer vertices, in small patches where two columns swap (in the patch: rows 449 to 456, columns 987 to 990, at a 3 m cliff). The stored edit layer matches the masks exactly. PCG reads the merged weights, so 2 pebbles and 1 branch sit where the engine has rock and the package has forest floor. The same dump judged against the engine's merged weights: `PASS scatter: 16965 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok`. The read-back's 20 weight points do not land there. This is the terrain step's merge, not the scatter, and it is not fixed here.
- The read-back is unchanged: heights 0.000 cm merged, 0.082 cm traced, weights 0.00, the same numbers as lane 2c.

**Step 8, a parameter works** (set on the volume, then generated, the way a hand turn on the actor works):

| ClutterDensity | lady fern | bracken | every other class |
|---|---|---|---|
| 1.0 | 3,213 | 3,183 | unchanged |
| 0.6 | 1,875 | 1,885 | unchanged |
| 0.3 | 986 | 998 | unchanged |
| 0.1 | 337 | 335 | unchanged |

`CullScale` 0.5 and 1 from `scatter_far_cull` (200 m south, 40 m up): the same 16,965 stored, cull distances 32 to 200 m against 64 to 400 m. At 1 the plants read across the near patch, at 0.5 only along its nearest edge.

**The seam.** `rocks` taken out of the branch list: 16,763 instances in 8 classes, the 3 rock classes (202) gone and the other 8 classes the same count to the instance.

**Step 9, frames** in `.runs/2d/frames/`, 1280 x 720, by the main view route:

| Frame | Verdict |
|---|---|
| `scatter_eye_forest_floor__before` / `__scatter` | Works. Ferns, branches and stones in loose patches on the leaf litter, none on the gravel strip. |
| `scatter_eye_rock_soil__before` / `__scatter` | Not yet as a frame. The pose looks across grass, asphalt and bare soil, and holds almost no rocks: pebbles are 186 on the whole patch. |
| `scatter_eye_car_park_edge__before` / `__scatter` | Works. Rubble chips along the edge of the asphalt, none on it. Small. |
| `scatter_above_30m__before` / `__scatter` | Works. Plants only on the forest floor strips between the car park rows, none on asphalt or grass. |
| `scatter_eye_forest_floor__clutter_0.1`, `_0.3`, `_0.6` | Works by the counts. In the frame the change is smaller than the counts say: the nearest ferns are kept at every value. |
| `scatter_far_cull__cull_0.5` / `__scatter` | Works. |

**Step 10, measured.**
- Seconds: the scatter step 0.5 to 2.3 s in the build (2.3 s cold: plans 1.4, graph 0.9). The generate run 30 to 31 s, of which the graph's own run is 3.0 s and the save 0.1 s. A full build 68.4 s before, 94.9 to 104.7 s after. The check 45.7 s. Frames 95.1 s for 4 poses before, 100.4 s for 5 after. A scatter-only rerun, the loop a tuning change pays for: 51 to 54 s (21 s build, 30 s generate).
- Level on disk: 38.4 MB before, 42.6 MB after. The graph asset is 1.8 MB, most of it the tree points written onto its nodes.
- Video memory (`nvidia-smi` once a second, about 1,050 MiB before Unreal): before frames peak 3,899 MiB, full build 4,226 to 4,297, check 1,518, scatter frames 5,171, grass frames 5,182. No out-of-memory line in the engine logs.

**What is swappable:** a class is a row in `scatter_tuning.py`. A branch is a file `scatter_branch_<name>.py` with `INPUTS` and `add()`, picked by its name in `build.json`. An input is a file with `make()`, named in `step_scatter.INPUTS`. The graph's engine-side numbers (cluster radius, seeds, collision height) are in `tuning.py`. Grass is `step_grass.py` behind its switch.

**Not verified:**
- Turning a knob by hand on the actor in a running editor. The knob runs were set through the same graph parameter call and generated.
- The grass in a frame, and whether the landscape grass draws in a play session.
- The frame cost of 17,000 instances in a play session.
- Why the landscape's merged weights swap columns in 412 places.
- The scatter line on the level as left (it fails on the merge above).
- Anything in the owner's project: all of it ran in the worktree.

Run records: fixture proofs `.runs/2d/proof1/`, seam counts `.runs/2d/seam_counts.txt`, knob counts `.runs/2d/clutter_counts.txt`, video memory `.runs/2d/vram_*.csv`, the merged weights `.runs/2d/wfull/`.

## Result: the merged weights

Run 2026-11-28 in the `.wt/2d` worktree, UE 5.9.0, D3D12 on the dev PC's 8 GB card, never `-nullrhi`, one Unreal process at a time. About 150 minutes. Probes and dumps in `.runs/2dw/`.

**Cause.** The engine's weightmap merge, not our import. Measured:
- Deterministic. A terrain-only scratch build gave the same 300 vertices in the same 11 blocks, in process and after a reload.
- Not the import order, the layer count, the batch size or the heights. Reimporting in reverse order, `landscape.BatchedMerge.MaxResolutionPerRenderBatch 512`, a crop with only 2 layers and flat heights all kept the fault. One 127 x 127 component cropped from the real masks shows it at the same local place in 18 s.
- A fixed texel shuffle inside 8 x 4 texel tiles of each 64 texel section: columns 2,3 trade with 4,5 and rows 1 and 2 trade. A single rock strip at local column 107 swapped the whole strip (508 vertices).
- Data dependent. It hits tiles in regions with only two values. Add 1 of 255 of noise and it goes, and a fingerprint mask with all 7 layers gave 0 faults. That is why only a few edges in the real masks show it.
- `r.RDG.TransientAllocator 0` removes it (strip 508 to 0, real crop 32 to 0). `landscape.BatchedMerge.ClearBeforeEachWriteToScratch 1` does not. `r.RDG.ImmediateMode 1` also removes it.
- Where: `Runtime/Landscape/Private/LandscapeEditLayers.cpp:6123-6124` packs every final weightmap in a render graph transient texture, `PackedWeightmap`. Its first draw loads what is already there (`ERenderTargetLoadAction::ELoad`, :6144), and :6197-6201 copies it into the weightmap. The cvar is `RenderCore/Private/RenderGraphPrivate.cpp:249-255`. Our read: the transient memory keeps an old compressed layout that the GPU applies to the tiles it can compress. This last step is inferred, not measured.
- D3D11 hung compiling shaders (watchdog at 440 s) and Vulkan is not in the project's data, so no other RHI was compared.

**Fix.** `step_terrain.set_merge_cvars` sets `tuning.LANDSCAPE_MERGE_CVARS` (`r.RDG.TransientAllocator 0`) first thing, before the landscape exists. It reads the value back and fails the build if it did not take. It stays set for the rest of the build process, because the merge runs at the save. No switch, it is a correctness fix. Heights did not move.

**Read-back.** `readback.py` writes every layer's merged weights to the check's run folder (`weights/w_merged_<layer>.bin`). `weights_judge.py`, outside the engine, holds every vertex to the masks and names the worst. The 20 point line stays (5 tests, five runs green).

| Run | Line |
|---|---|
| true FAIL, the level built by the old import | `FAIL full weights: 300 of 4068289 vertices (412 layer values) off by more than 2 of 255, worst forest_floor at row 293 col 1835: 255 want 0` |
| true PASS, rebuilt with the defaults | `PASS s2sue check (54.1s) - PASS scatter: 16968 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok, PASS full weights: 4068289 vertices x 7 layers within 2 of 255 (worst 0), ..., merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |

- The scatter moved by 3 instances (16,965 to 16,968), now on the weights the masks say. The repeat is two fixed builds.
- Seconds: the terrain step 18.6 to 26.1 s before, 17.6 to 17.9 s after. The full build 94.9 to 104.7 s before, 94.4 and 95.2 s after. The check 45.7 s before, 54.1 to 55.1 s after (it now writes 28 MB of weights). Video memory peak: build 4,524 MiB, check 1,515 MiB.
- The level keeps the area volume, the pilot camera and the scatter (the default steps were rebuilt).

**Not verified:**
- That the swap is GPU compression on aliased memory. The source and the cvar point there, but no GPU capture was taken.
- Any other GPU, driver or RHI.
- A merge run later in the owner's editor, for example after a hand paint. The cvar is set only in the build process, so an editor merge may still swap tiles.
- The probe levels under `ue/Content/Sites/_probe/w2d_*` are still on disk (ignored by git).
