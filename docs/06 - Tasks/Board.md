---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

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
1. Read the Electric Dreams PCG graphs and write down their structure and parameters, as the base for the scatter step (D-032). On the owner's go, once the sample is whole in one place. It needs a way to point the kit at a second project.
2. The ground material on the real landscape: the six picked surfaces blended by mask, with depth from their height maps (D-031), and the rock layer tested on a real slope. It needs the owner's yes on the picks and a go for the lane.
3. The scatter step, designed from step 1 and fed by the paint layers, with the keepers from x2d. Grass needs a system that places thousands per patch.

**Traps:**
- The data drive shows about 93 GB more free room than it has. When it ran out, an Unreal run truncated the generated level and two caches, and later starts crashed in the asset scanner. Prove room with a real 1 GB write before a long run. The repair is in [[Known]].
- A Fab title does not tell the look, and thumbnails cannot be fetched. Install and frame before judging. Save twice after an import.
- A free Fab listing installs straight from a marketplace search. Nothing has to be added to the owner's library by hand (D-030).
- The copy of the oak pack in `.wt/x4` has two foliage meshes rewritten by an export.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

1. **The six surface picks: yes, or name the ones to change.** The sheets are in `.runs/x2c/sheets/` on the dev PC ([[x2c megascans ground surfaces]]).
2. **Read the Electric Dreams PCG graphs: go, and the sample's move.** The sample is split by a cancelled move, about 26 GB in the launcher's cache and about 29 GB on the data drive. It has to be whole in one place, and the move is the owner's to finish or hand over (D-032).
3. **The ground material lane: go or later.** With depth from the height maps (D-031).
4. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
5. **Tree variety from PVE: go or later** (D-029).
6. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
7. **The remote branch `terrain`: delete it, yes or leave.**
8. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
9. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
10. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table and tree density (D-018), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

Nothing is running.

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| x10 | Read the Electric Dreams PCG graphs: their structure, inputs and parameters, as the base for the scatter (D-032) | yes | the owner's go, and the sample whole in one place |
| 2 | The rest of milestone 2: the ground material from the picked Megascans surfaces, blended by mask with depth (D-022, D-030, D-031), the georeference, the level's own checks and frames | yes | the owner's yes on the picks, and a go |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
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
