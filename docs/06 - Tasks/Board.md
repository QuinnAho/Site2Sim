---
updated: 2026-11-29
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-29 early morning

Written at the end of a long session. Read this, then the tables below.

**Done and on main:** lane 2e, the trees, merged at `d02b493` ([[2e trees]]): Python picks each tree's oak variant, yaw, scale and base, and the step places all 47,870 as skinned instances in 256 m tiles. Proof on main: `PASS gate all (78.9s) - 531 tests, lint clean`. In the owner's project: `PASS s2sue build (106.4s)` and `PASS s2sue check (62.5s) - PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 16968 ...`. The merge setting reads 0 in a fresh editor (D-038). Since then: D-039 (variety, nature rules), D-040 (free Quixel only, a plugin in view, research beside builds), and four research notes: [[PVE Tree Variety]], [[Nature Rules - Approaches]], [[Geo Plugin Prior Art]], [[Ground Blending State of the Art]].

**To fly it in the owner's project:** open `ue/Site2Sim.uproject`, the level `/Game/Sites/hocking_hills/hocking_hills`. Select `S2S_Scatter_Area` and press Load in Details (the patch's ground, plants and 2,300 trees), then right-click `S2S_View_Scatter` and pick Pilot. Other regions load from the World Partition window.

**In flight:** nothing. No Unreal process. Worktrees `.wt/2c`, `.wt/2d` and `.wt/2e` are kept, their branches fully on main.

**The next steps: the owner said go on all of it (D-041).** The fresh session dispatches, one lane note each first.

Python lanes, in parallel now, each in its own worktree:
- **A, nature rules N1 and N5** ([[Nature Rules - Approaches]]): trunks on cliffs move up to stable ground and lean so the crown stays on the measured top, and filled trees on faces over about 60 degrees are dropped or made small. Pipeline half first. The lean is a new rotation in `trees.csv`, so its Unreal half queues below.
- **B, the land-use rule file:** the mapping from land-use class to paint layer, and from layer to assets, moved into one JSON file the user edits. Proof: the package comes out byte-identical. Leave the tree asset table to lane A.
- **C, a shared world anchor** in the manifest, so two sites tile side by side ([[Georeferencing and Frames]]).
- **D, OSM trees and footprints as a fallback:** parked (D-043).
- Merge in the order A, B, C, D. Each bumps at most one schema, and the golden fixture is regenerated after each merge.

Unreal lanes, one at a time, in this order, with the owner's editor closed:
1. **Fab installs in one editor session:** the free packs for 2f's variety, plus Norway maple, European beech and spruce. Needs the owner signed in to Fab in the editor.
2. **PVE variety:** the setter proof (seed 7023 against 11 on one grower), then 8 to 12 grown oaks with different seeds, heights and thicker trunks ([[PVE Tree Variety]]).
3. **Lane 2f:** grass on by default and the new assets in the scatter. Prove the grass draws first.
4. **The blending pass, with the displacement tuning (D-043):** macro variation, then the noisy band, then stochastic sampling ([[Ground Blending State of the Art]]). Then displacement: fade on, a slope mask on the walls, gravel only until 4K height maps ([[Nanite Displacement and Tessellation]]).
5. **The Unreal halves of A and D.**

**Traps:**
- The data drive shows about 93 GB more free room than it has. Prove room with a real 1 GB write before a long Unreal run. The repair after a full drive is in [[Known]].
- The check's repeat rules need a dump from an earlier build: `s2sue check ... --trees-repeat <dir>/trees_dump.json --scatter-repeat <dir>/scatter_dump.json`, with `<dir>` a previous `.runs/*-s2sue-check` folder. Without them the line fails on purpose.
- The landscape is drawn as triangles, not a bilinear surface. Anything placed on the ground reads it that way (`tree_place.py`), or it misses by up to 35 cm on cliffs.
- A fresh worktree builds the oak's Nanite data for about 3 minutes on the first load.
- A scratch project that reaches another project's content through a junction: remove the junction with `rmdir` before any recursive delete.
- A research note's claims are traced before they are trusted. The Fab license text came through a summarising fetch, so read the page before any product call.
- A Fab title does not tell the look. Install and frame before judging. Save twice after an import.
- `s2sue frames` wants an absolute `--out`, and can need a second try.
- The owner judges a level by flying it, so a lane hands over the project, the level and how to reach the work. No frames page unless asked.
- World Partition: a fresh editor loads one landscape actor and nothing else.
- Left over: branch `pve-wind` with worktree `.wt/x4` (its oak pack copy has two rewritten foliage meshes), four remote branches fully on main, and the probe level `/Game/Sites/_probe/t2e_fixture` in `.wt/2e`.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

0. **Three small ideas from [[NWIRO Prior Art]]: go or later, each.** A place name as the request, resolved to a box before the pipeline. A user's own heightmap or photo as a terrain module, marked user-supplied in the manifest. A thin chat route that runs the pipeline from a prompt.
0. **For a paid plugin (D-040):** bundling Quixel files is likely not allowed, and each user fetching their own copy fits the license text but is unconfirmed. Asking Epic in writing is the owner's call.
0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
2. **Tree variety from PVE:** go given (D-041), queued above.
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain`, `x10`, `ground` and `rock-b`: delete them, yes or leave.** All four are fully on main.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table and tree density (D-018), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).


Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

Running 2026-11-29. g1, n1 and r1 are merged (main `91dc180`, `PASS gate all (94.8s) - 569 tests, lint clean`).

| Lane | What | Branch, worktree | Agent |
|---|---|---|---|
| v1 | Tree variety grown with PVE, the one Unreal lane ([[v1 pve variety]]) | `pve-variety`, `.wt/v1` | engineer, opus, high |

Lane D (OSM trees and footprints) is parked (D-043). The displacement tuning is part of the blending pass (D-043). The owner moved PVE variety ahead of the Fab installs on 2026-11-29: the installs need a Fab sign-in in the editor, so they run when the owner is at it. The rest of the Unreal queue keeps its order. The owner's site package is still the one built before n1 and g1: re-process it before the Unreal half of n1.

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 2f | Grass on by default, and more Fab assets for variety, free Quixel only (D-038, D-040) | yes | its lane note. Go given |
| 2 | The rest of milestone 2: the georeference, the level's own checks and frames | yes | a lane note and the owner's go |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]). HLOD and distance proxies are the lead for the cost ([[Geo Plugin Prior Art]], last section) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
| | Displaced geometry, tuned (D-034). Recipe in [[Nanite Displacement and Tessellation]]: fade, slope mask, gravel only until 4K height maps. The gravel frame at 4 cm is liked, the rest is not judged yet. Try the relief per surface, the fade with distance, and the walls, where it runs 4 times too large. Behind its switch | ground material | yes | frames from the same close poses with the switch off and on, the read-back unchanged, build seconds and size on disk |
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
