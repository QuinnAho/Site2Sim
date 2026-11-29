---
updated: 2026-11-28
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Now, 2026-11-28 evening

Read this, then the tables below.

**In flight:**
- Lane 2c, the light: both rounds are back on branch `light` at `b4869ed`. The orchestrator re-ran the gate there: `PASS gate all (80.1s) - 433 tests, 8 skipped, lint clean`. It waits for the owner's eyes on the frames, then merges.
- Lane 2d, the scatter: both halves are built on branch `scatter` at `69e88ba`, in `.wt/2d`, cut from `light`. The orchestrator re-ran the gate there: `PASS gate all (74.7s) - 472 tests, 8 skipped, lint clean`. It waits for the owner to fly it. At merge, the lane note is added on both sides: take the branch's copy. Merge `light` first.
- The Unreal slot is free. No Unreal process is running.
- **Found by 2d:** the landscape's merged paint weights differ from the package's masks at 412 of 28.5 million layer vertices, in small patches where two columns swap. The stored edit layer matches exactly. The read-back's 20 weight points miss it. It is the terrain step's merge, not the scatter, and it makes 2d's scatter line fail on the level as left: pebbles 98.9% against 99%. Judged against the engine's own weights, the same dump passes. Needs its own lane and the owner's go.
- The owner judges a level by flying around it in the editor, not by frames. A lane hands over the project and level to open and how to find the work. Frames stay as the builder's own evidence.
- Left over: branch `pve-wind` with worktree `.wt/x4`, and four remote branches that are fully on main.

**The next steps:**
1. **The owner flies 2d's level, which carries 2c's light too, then says merge or fix for each.** Open `.wt/2d/ue/Site2Sim.uproject`, the level `/Game/Sites/hocking_hills/hocking_hills`, select `S2S_Scatter` in the Outliner and press F.
2. **The merged weights: a go or later** on a small lane to find why 412 vertices swap columns, and to read back every weight, not 20.
3. **Waiting on the owner:** whether a tree build step comes before the scatter, and a go or later on three follow-ups for the ground's look (D-034): a material blending pass, displaced geometry tuned, and geometry detail added by hand, which starts with an approaches note.

**Traps:**
- The data drive shows about 93 GB more free room than it has. Prove room with a real 1 GB write before a long Unreal run. The repair after a full drive is in [[Known]].
- A scratch project that reaches another project's content through a junction: remove the junction with `rmdir` before any recursive delete, and count folders as well as files, because the editor makes empty folders in the source.
- A builder's research note needs its claims traced before it merges. x10's first sampler table was labelled by guess.
- A Fab title does not tell the look. Install and frame before judging. Save twice after an import. The 2K size of a surface has no height map.
- `s2sue frames` wants an absolute `--out`, and can need a second try while the editor is busy.
- The owner wants to be told which folder and files to open. No frames page unless asked.
- The copy of the oak pack in `.wt/x4` has two foliage meshes rewritten by an export.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **Trees before the scatter: yes or no** (D-035). A tree build step on the real terrain is a new lane. Without it the scatter's first frames show no trees.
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

| Lane | What | Unreal | State |
|---|---|---|---|
| 2c | The lighting step and a frame capture that can show it ([[2c lighting]], D-035) | done | built on branch `light` at `b4869ed`. Frames now go through the editor's main view, so the shade gets the sky's fill: `eye_grass` went from 20.8% pure black to 0.14%. Four fixture proofs pass with their true FAILs, the check passes with lane 2b's heights and weights, EV100 12.5. `gorge_floor`, a 9 m slot, is still too dark to judge rock. Frames are slower: 223 s for 16 against 170 s. Waits for the owner's eyes |
| 2d | The scatter step, approach B, on a 256 m patch ([[2d scatter]], D-035) | done | built on branch `scatter` at `69e88ba`. Our own PCG graph of 122 nodes, built by script, places 16,965 instances in 11 classes on the 256 m patch by the car parks. Fixture proofs pass with their true FAIL, the knobs and the branch seam hold by the counts, the read-back is unchanged, peak video memory 5.2 GB. A full build takes 95 to 105 s against 68 s, a scatter-only rerun 51 to 54 s. Grass is behind its switch, off, and did not show in a capture. The scatter line fails on the level as left, from the merged weights above. Waits for the owner to fly it |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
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
