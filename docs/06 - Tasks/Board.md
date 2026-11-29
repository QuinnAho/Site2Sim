---
updated: 2026-11-28
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-28 night

Written at the end of a long session. Read this, then the tables below.

**Done and on main:** lanes 2c (the light) and 2d (the scatter) at `c0a3ee1`, with the editor loading fix and the merged weights fix (D-037). Proof on main: `PASS gate all (73.1s) - 488 tests, lint clean`. In the owner's project: `PASS s2sue build (97.2s)` and `PASS s2sue check (53.6s)` with `PASS scatter: 16968 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok` and `PASS full weights: 4068289 vertices x 7 layers within 2 of 255 (worst 0)`. Since then: the merge setting in `ue/Config/DefaultEngine.ini` (D-038).

**To fly it in the owner's project:** open `ue/Site2Sim.uproject`, the level `/Game/Sites/hocking_hills/hocking_hills`. Select `S2S_Scatter_Area` in the Outliner and press Load in Details, then right-click `S2S_View_Scatter` and pick Pilot.

**In flight:** nothing. The owner's editor was open at 10:12 PM, so no Unreal run since. Worktrees `.wt/2c` and `.wt/2d` are kept, their branches are fully on main.

**The next steps, each with the owner's go (D-038):**
1. **With the editor closed, prove the setting:** a fresh editor reads `r.RDG.TransientAllocator` as 0, set by the editor ini. A small script through `uekit.py run`.
2. **Lane 2e, the trees** on the real terrain, before the scatter goes site-wide. Lane note first: the tree asset (the oak pack, PVE from x4, D-029), placement from the package's tree points and heights, and peak video memory with the setting on.
3. **Lane 2f, grass on by default and more Fab assets**, after 2e.

**Traps:**
- The data drive shows about 93 GB more free room than it has. Prove room with a real 1 GB write before a long Unreal run. The repair after a full drive is in [[Known]].
- A scratch project that reaches another project's content through a junction: remove the junction with `rmdir` before any recursive delete, and count folders as well as files, because the editor makes empty folders in the source.
- A builder's research note needs its claims traced before it merges. x10's first sampler table was labelled by guess.
- A Fab title does not tell the look. Install and frame before judging. Save twice after an import. The 2K size of a surface has no height map.
- `s2sue frames` wants an absolute `--out`, and can need a second try while the editor is busy.
- The owner wants to be told which folder and files to open. No frames page unless asked. The owner judges a level by flying it in the editor, so a lane hands over the project, the level and how to reach the work. Frames stay as the builder's own evidence.
- The levels are World Partition: a fresh editor loads one landscape actor and nothing else. Force Load on one actor does not load the ground under it, and F on a 256 m volume frames it past most cull distances.
- Left over: branch `pve-wind` with worktree `.wt/x4`, and four remote branches that are fully on main.
- The copy of the oak pack in `.wt/x4` has two foliage meshes rewritten by an export.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

0. **Trees (D-039): go or later, each.** A PVE variety experiment: prove the setter on one grower (seed 7023 against 11), then grow 8 to 12 oaks with different seeds, heights and thicker trunks. Installing free Fab packs that fit the site: Norway maple, European beech and spruce (no hemlock, hickory or tulip poplar on Fab). The picks in [[Nature Rules - Approaches]].
0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
2. **Tree variety from PVE: go or later** (D-029).
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain`, `x10`, `ground` and `rock-b`: delete them, yes or leave.** All four are fully on main.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table and tree density (D-018), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).


Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

- **Lane 2e, the trees** ([[2e trees]]), branch `trees` at `971a1dc`, pushed. Built and checked, waiting on the owner to fly it in `.wt/2e/ue/Site2Sim.uproject` before the merge. Orchestrator's proof on the head: `PASS gate all (79.6s) - 531 tests, lint clean`, and `PASS s2sue check (62.9s) - PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 16968 ...`, heights and weights as in 2d. The editor setting reads 0 in a fresh editor (D-038 proof done). On the merge: rebuild in the owner's project, with the editor closed.
- **The owner's word on trees (D-039):** the scale band is now 0.75 to 1.6, sent to the 2e builder. PVE variety and more species are researched ([[PVE Tree Variety]]): a JSON property setter looks like it reaches the grower's seed, height and girth, read from source and not run. The rules of nature as a layer: picks open in [[Nature Rules - Approaches]], cliffs first.

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 2f | Grass on by default, and more Fab assets for variety (D-038) | yes | 2e, then its lane note. Go given |
| 2 | The rest of milestone 2: the georeference, the level's own checks and frames | yes | a lane note and the owner's go |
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
| | Faster Unreal rounds (D-036). One editor kept warm across build, read-back and frames, in place of a process start per verb. Check first whether launches now keep their shaders (D-025, D-026) | the kit | yes | seconds for one round of build, read-back and frames, before and after, with the same verdict lines and the same frames |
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
