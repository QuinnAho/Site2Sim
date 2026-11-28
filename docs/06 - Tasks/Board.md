---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## State, 2026-11-28 early morning

Newer than the handoff below it. Read this first.

- **Step 1 of the handoff is done:** x10 read the Electric Dreams graphs and is merged ([[x10 electric dreams graphs]], [[Electric Dreams PCG Graphs]]). On main: `PASS gate all (81.7s) - 388 tests, lint clean`.
- **Step 2 is merged:** lane 2b, the ground material, after the owner's look at the frames (D-034, [[2b ground material]]). On main: `PASS gate all (157.1s) - 407 tests, lint clean`.
- **Not done yet, and first for the next session:** build the level in the owner's own project. With no Unreal process running: prove room with a real 1 GB write, copy the ten `High/` surface folders (1.10 GB, listed in the lane note) from `.wt/2b/ue/Content/Fab` into `ue/Content/Fab`, run `process` on the real package, `validate` it, then `s2sue build` and `s2sue check` from the main checkout, and take the frames again. Until then the owner's level shows flat mask colours.
- **The worktree `.wt/2b` stays** until that build passes: it holds the 4K surfaces and the level the owner looked at.
- **Step 3 waits for a pick:** [[Scatter Step - Approaches]].
- **The owner asked for no frames page:** say which folder and which files to open.

## Handoff, 2026-11-27 late night

Written at the end of a long session, so the next one starts fresh. Read this, then the tables below.

**Done and on main, all pushed:**
- Lane 2a: the real terrain in a level, built in the owner's project and read back exactly ([[2a terrain level]]).
- Experiment x4: a script places all 47,870 oaks as skinned instances and sets a tree's height. Its scripts are on main and the owner turned its plugins on (D-027, D-028). Frame cost and a clean wind proof are still missing ([[x4 pve trees and wind]]).
- Three asset passes in the owner's project: saved scans survive a restart ([[x2b assets second pass]]), six of seven paint layers have a picked surface ([[x2c megascans ground surfaces]]), and 21 scatter assets are installed ([[x2d megascans ground scatter]]). About 1.1 GB under `ue/Content/Fab`, ignored by git.
- A research note on Epic's dense samples ([[PCG in Dense Sample Projects]]), and decisions D-024 to D-032.
- Last proof on main's code: `PASS gate all (69.4s) - 384 tests, lint clean`, and with the plugins on `PASS s2sue build (61.0s)` and `PASS s2sue check (39.5s)`.

**In flight:** nothing. No builder is running and the Unreal slot is free. Left over: branch `pve-wind` with worktree `.wt/x4`, where the owner looks at the tree test levels, and the remote branch `terrain`, fully on main.

**The next three steps:**
1. Read the Electric Dreams PCG graphs and write down their structure and parameters, as the base for the scatter step (D-032). The go is given (D-033). The sample is whole again since 2026-11-27: 54.2 GB and 23,517 files in the folder `UnrealSamples` at the top of the data drive, with its project file under `data/`. Write the lane note first. It needs a way to point the kit at a second project, and the sample is made for engine 5.5.
2. The ground material on the real landscape: the six picked surfaces blended by mask, with depth from their height maps (D-031), and the rock layer tested on a real slope. The picks have the owner's yes and the lane has its go (D-033). Write its lane note first.
3. The scatter step, designed from step 1 and fed by the paint layers, with the keepers from x2d. Grass needs a system that places thousands per patch.

**Traps:**
- The data drive shows about 93 GB more free room than it has. When it ran out, an Unreal run truncated the generated level and two caches, and later starts crashed in the asset scanner. Prove room with a real 1 GB write before a long run. The repair is in [[Known]].
- A Fab title does not tell the look, and thumbnails cannot be fetched. Install and frame before judging. Save twice after an import.
- A free Fab listing installs straight from a marketplace search. Nothing has to be added to the owner's library by hand (D-030).
- The copy of the oak pack in `.wt/x4` has two foliage meshes rewritten by an export.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **The scatter step: four picks** in [[Scatter Step - Approaches]] (D-032). The graph, grass, the named parameters, and whether trees come first. A few words answer it.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
2. **Tree variety from PVE: go or later** (D-029).
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain` and `x10`: delete them, yes or leave.** Both are fully on main.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table and tree density (D-018), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).


Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Where |
|---|---|---|---|
| 2b | The ground material is merged. Left: rock b in the surface table (branch `rock-b`, no Unreal), then the build in the owner's project, which needs every editor closed | yes, for the build | branch `rock-b`, worktree `.wt/rock` |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 2 | The rest of milestone 2 after 2b: the georeference, the level's own checks and frames | yes | 2b |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
| | Displaced geometry, tuned (D-034). The gravel frame at 4 cm is liked, the rest is not judged yet. Try the relief per surface, the fade with distance, and the walls, where it runs 4 times too large. Behind its switch | ground material | yes | frames from the same close poses with the switch off and on, the read-back unchanged, build seconds and size on disk |
| | A material blending pass (D-034). Hide the repeat of tiled surfaces, and soften the edges where layers meet: grass against leaves is harsh. Candidates: a second tiling size blended in by distance, a large noise that varies colour, a wider and noisier blend band, blending rock in by slope | ground material | yes | frames from fixed poses: the grass and leaves edge up close, and each surface from 30 m and 300 m, before and after. The read-back unchanged |
| | Geometry detail added by hand (D-034). The gorge walls do not look great. Find where hand work can live so a rebuild keeps it and the measured layer stays readable: a second landscape layer, landscape patches, or cliff meshes on the walls. An approaches note first | terrain builder | yes | a hand edit survives a rebuild, and the read-back of the measured layer still passes |
| | Terrain detail: the level reads as low in resolution up close (D-023). Compare ways to add detail finer than the 1 m data: depth from the ground material (D-031: layers blended by height map, a parallax effect, displaced geometry on a Nanite landscape), lidar points gridded finer where they are dense enough, and an erosion-style pass | terrain builder, ground material | yes | frames from the same close poses, and the measured surface must not move: heights at the checkpoints stay within the read-back limit, or the result says where they do not |
| | Tree variety from PVE: the four pack oaks look too alike in a stand (D-029). Find what a script can change to grow different trees from one PVE asset (the grower's seed did nothing in x4), then grow 8 to 12 variants and place them mixed | trees | yes | frames of the same stand with 4 trees and with the grown set, side by side, and the count of distinct silhouettes in a row of 12 |
| x5 | Mesh Terrain on a 256 m patch with a stamped texture and a carved sphere ([[Mesh Terrain Deep Dive]]) | terrain builder | yes | it builds, saves, reloads and traces at the right heights |
| x6 | Wetness at 1 m against 3 m, checked against mapped streams ([[Terrain Tools]]) | terrain derivatives | no | over 70% of stream length inside the wettest 10% of cells, no false ponds at roads, under 2 minutes |
| x7 | Lidar points to ground and canopy with no PDAL | elevation, canopy | no | median difference to the 1 m terrain under 0.2 m, under 5 minutes |
| x8 | Rules against a small model for ground masks ([[Land Cover Mapping]]) | ground masks | no | 900 hand-labelled points. The model must win by 5 points overall |
| | A material built by recipe against the engine's `PCG_LandscapeLarge` | ground material | yes | frames from the same poses |
| | Landscape grass types against PCG runtime grass | grass | yes | frames and frame time from the same poses |
| | A water plane against a Water plugin lake | water | yes | the baked heights are unchanged after the lake is added |
| | Depth and labels from one pose: a landscape, three labelled cubes and a hill, captured as 32-bit depth and as class ids ([[Sensors and Labels]]) | labels, sensors | yes | depth at a cube's centre within 1 cm, class ids exact, a cube behind the hill reads as ground |
| | The sun from a date and place: set the light by script, read it back, and measure the shadow of a 2 m post ([[Sun Sky and Weather]]). The pure sun function and its test need no Unreal | sky | partly | the shadow's bearing within 3 degrees and its length within 15%, and two renders that match with exposure fixed |

## Parked with the flight side (D-016)

Not dropped. They come back when the owner reopens the flight side.

- x9: PX4 on its own physics with Unreal drawing the pose ([[PX4 with Unreal]]). It also needs Linux or WSL2.
- Three more flight log readers: `px4_ulog`, `zurich_mav`, and `telemetry-parser` as one reader for several cameras.
- The replay rung of [[Validation]] (V6), and the runtime plugin for the drone and its sensors.

What is known and what is not verified yet: [[Known]].
