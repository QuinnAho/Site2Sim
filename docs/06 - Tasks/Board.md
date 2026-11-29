---
updated: 2026-11-29
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-29 afternoon

Written at the end of a long session. Read this, then the tables below.

**Done and on main** (D-045, pushed, `faf5b7f`). `PASS gate all (170.5s) - 569 tests, lint clean` on main.
- The owner's pick on D-044: diagnose against nature's rules, learn from the packs, install every free Quixel tree (D-045).
- Five research notes: [[PVE Growth Data]], [[Tree Form Rules]], [[Species by Landform]], [[Forest Structure Rules]], [[Gorge Walls and Recess Caves]]. Each has an orchestrator review at its top.
- The lead on the bad oaks, checked: the engine's sample tree files record gravity 2.5 to 4.3, and the Grower's default is 9.8, applied every cycle. The key is `GrowerParams.GravityParams.GravitationalForce` (`PVGrowerParams.h:43`, `:621`).
- 33 of 48 Quixel packs installed in the owner's project, ignored by git. The oak pack is unchanged.

**On branches, pushed, not merged:**
- `tree-form` at `cee7a3a`, worktree `.wt/tf`: lane tf's judge for T1 to T8 and its first bands, from 12 sample trees only ([[tf tree form]]). Rechecked: `PASS gate lint (0.6s) - lint clean`, `PASS gate ue (4.8s) - 101 tests, 3 skipped`.
- `pve-variety` at `ec64356`, worktree `.wt/v1`: part 2's scope, the diagnosis, written and not started ([[v1 pve variety]], part 2).

**In flight:** the editor this session started (pid 18588, recorded in `.runs/editor.pid.json`) is running a skeleton dump inside it: every whole tree of every pack, in alphabetical order, into `.runs/fab-trees/skeletons/`. Each tree's first load builds its Nanite data (60 to 145 s), so it holds the editor for hours. The owner chose to let it finish. No client waits on it. The installer is stopped.

**The next three steps:**
1. When the editor answers again (a `1+1` through `execute_python` passes): rerun `python .runs/fab-trees/install_all.py` for the last 15 installs (it skips what is done, Japanese Medlar timed out and is retried). Then dump only the new folders, and run `inventory` in `.runs/fab-trees/inv_engine.py` for a table of every pack: trees, heights, bones, graphs, presets. File it as a note on the Quixel tree library. Then close the editor with `python tools/ue-kit/uekit.py editor --stop`. In this session the permission check refused that stop, so the owner may need to run it.
2. Lane tf again: rerun the baseline with the tree dumps, add the conifer band, and check bands from bones against bands from sample files before mixing them.
3. Dispatch lane v1 part 2 in `.wt/v1`. Judge its dumps with lane tf's judge, and look at its frames before the owner flies anything.

**Open calls for the owner, from the research:**
- Tree density: the fill targets 130 trees per hectare from an unsourced number. Ohio field data says 378 at 10 cm and up, most of the gap being the sub-canopy layer. Raise it, and pay the frame cost on the 8 GB card, or later.
- What to build first among the new rules: the talus apron under cliffs (S8), standing dead trees (S6), the sub-canopy layer with gaps (S3 and S10), species by the moisture index (N2), and the gorge wall route (wall pieces placed along the walls, then Ash Cave as an experiment).
- Hemlock, hickory, tulip poplar and sycamore have no close Quixel stand-in. Growing them with PVE from the right settings is the likely route once the diagnosis shows a Grower can make a natural tree.

**Traps:**
- Run one gate at a time while Unreal runs. Under load the kit step times out at 300 s and the gate fails.
- The brain's agent hook refuses any dispatch without a model and an effort, the web-fetch agent too.
- A cold shader cache can stall the first warm start for 15 minutes or more with idle workers. A second try passed. A frame capture can block on a shader compile the same way.
- An anchored request has its own site hash, so its raw windows need a fresh fetch.
- The data drive shows about 93 GB more free room than it has. Prove room with a real 1 GB write before a long Unreal run.
- The check's repeat rules need a dump from an earlier build: `s2sue check ... --trees-repeat <dir>/trees_dump.json --scatter-repeat <dir>/scatter_dump.json`.
- The landscape is drawn as triangles, not a bilinear surface. Anything placed on the ground reads it that way (`tree_place.py`).
- A PVE export rebuilds foliage parts beside their sources. Hash the pack before and after, export with save off, and save only the dirty packages under `/Game/Sites/_grown`.
- A research note's claims are traced before they are trusted.
- The first load of a Megaplants tree builds its Nanite data, 60 to 145 s per mesh, and blocks every editor tool meanwhile. Time one load before any loop over many trees. The bones can likely be read from the Skeleton asset alone, without the mesh: not tried.
- Fab installs and long engine scripts cannot share the editor. An install call answers "running a slow task" until the script ends.
- The owner judges a level by flying it: hand over the project, the level and how to reach the work.
- Left over: branch `pve-wind` with `.wt/x4`, and the probe level `/Game/Sites/_probe/t2e_fixture` in `.wt/2e`.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

0. **Three small ideas from [[NWIRO Prior Art]]: go or later, each.** A place name as the request, resolved to a box before the pipeline. A user's own heightmap or photo as a terrain module, marked user-supplied in the manifest. A thin chat route that runs the pipeline from a prompt.
0. **For a paid plugin (D-040):** bundling Quixel files is likely not allowed, and each user fetching their own copy fits the license text but is unconfirmed. Asking Epic in writing is the owner's call.
0. **Three follow-ups from the look at the ground (D-034): go or later, each.** Tuning the displaced geometry, a material blending pass, and geometry detail added by hand. They are in the experiments table below.
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
2. **Tree variety from PVE:** go given (D-041), now the diagnosis of D-045.
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain`, `x10`, `ground`, `rock-b`, `world-anchor`, `nature-cliffs` and `land-use-rules`: delete them, yes or leave.** All seven are fully on main.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table and tree density (D-018), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).


Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

Started 2026-11-29 on the owner's pick (D-045). Lane D is parked (D-043).

- **Every free Quixel tree into the owner's project.** 44 Megaplants listings and 4 older Megascans tree packs, installed one at a time through the Fab tool, by `.runs/fab-trees/install_all.py`, which skips what is done. 33 of 48 are in, with the oak pack unchanged. The other 15 wait for the editor: it is building each tree's Nanite data on first load for a skeleton dump, 2 to 3 hours, and the owner chose to let it finish.
- **Lane tf, the tree form judge and the Quixel baseline** ([[tf tree form]]). Built on `tree-form` at `cee7a3a`, not merged. Its bands come from 12 sample trees only. Rerun the baseline once the tree dumps land, and check bands from bones against bands from sample files before mixing them.
- **Lane v1 part 2, the diagnosis** ([[v1 pve variety]], part 2 on branch `pve-variety`). Unreal, in `.wt/v1`. It starts when the owner's editor is free. The lead: the Grower's gravity default is 9.8, Quixel grew at 2.5 to 4.3.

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
