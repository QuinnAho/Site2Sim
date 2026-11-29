---
updated: 2026-11-28
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-28 night, loop mode

Written at the end of a long session. Read this, then the tables below. The owner set loop mode and lets the orchestrator merge 2c and 2d on its own proof (D-037).

**Done, on branches, all pushed:**
- Lane 2c, the light: branch `light` at `b4869ed`. Gate re-run by the orchestrator: `PASS gate all (80.1s) - 433 tests, 8 skipped, lint clean`.
- Lane 2d, the scatter: branch `scatter` at `5833287`, in `.wt/2d`, cut from `light`. Both halves built ([[2d scatter]]), and the level now has `S2S_Scatter_Area` and a pilot camera so the patch opens in the editor. Gate re-run by the orchestrator: `PASS gate all (77.1s) - 475 tests, 8 skipped, lint clean`. Its level check still fails on one line, the merged weights below.
- The owner flew the level in Play: "a little artificial". The orchestrator's read is no trees and no grass, more than the asset count (D-037).

**In flight:** a builder (opus, high) on the merged paint weights, in `.wt/2d` on branch `scatter`, holding the Unreal slot, started about 20:00 with a 150 minute box. The weights differ from the masks at 300 vertices in 11 rectangular blocks, and every wrong value is forest floor, the first layer imported. It finds the cause, fixes the terrain step, and widens the read-back to every vertex. Its result lands in the lane note as "Result: the merged weights", committed on `scatter`, not pushed. Check `tasklist` for Unreal before starting anything.

**The next steps:**
1. **Verify the weights fix yourself:** the gate on the branch head, the full weight line and `s2sue check` with the scatter line passing, then push `scatter`.
2. **Merge, on the orchestrator's own proof (D-037):** `light` into main, the gate on main. Then `scatter` into main: the lane note `2d scatter.md` is added on both sides, so take the branch's copy. The gate on main, push.
3. **Rebuild in the owner's project** (`ue/`, the editor closed): build, check, and tell the owner the two clicks to fly the patch (select `S2S_Scatter_Area`, Load in Details, then right-click `S2S_View_Scatter`, Pilot).

**Parked for the owner (loop is not a go for new lanes):** trees before the scatter goes site-wide (recommended next), grass on by default, more Fab assets, and the older calls below.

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

0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **Trees before the scatter goes site-wide: yes or no** (D-035, D-037). A tree build step on the real terrain is a new lane, recommended next. Without it the forest floor clutter rings tree points with nothing on them.
0. **Grass on by default, and more Fab assets for variety** (D-037). Grass is built behind a switch and did not show in a capture.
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
| 2d | The scatter step, approach B, on a 256 m patch ([[2d scatter]], D-035) | yes, the weights fix holds the slot | built on branch `scatter` at `5833287`, with the editor loading fix. Our own PCG graph of 122 nodes, built by script, places 16,965 instances in 11 classes on the 256 m patch by the car parks. Fixture proofs pass with their true FAIL, the knobs and the branch seam hold by the counts, the read-back is unchanged, peak video memory 5.2 GB. A full build takes 95 to 105 s against 68 s, a scatter-only rerun 51 to 54 s. Grass is behind its switch, off, and did not show in a capture. The scatter line fails on the level as left, from the merged weights, which a builder is fixing on the same branch. Then it merges (D-037) |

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
