---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-27 night

**Done and on main:** stage 1 for Hocking Hills, and lane 2a, the real terrain in a level, built in the owner's own project and read back exactly ([[2a terrain level]]). Gate on main's code: `PASS gate all (79.9s) - 384 tests, lint clean`. Also a research note on Epic's dense sample projects ([[PCG in Dense Sample Projects]], D-024).

**Experiment x4 ran. Its scripts are on main (D-027), and the owner turned its plugins on (D-028).** The terrain build and its check pass with them on. Branch `pve-wind` and worktree `.wt/x4` are left over: main has everything in them except the builder's own commit history. Gate on its code: `PASS gate all (138.3s) - 384 tests, lint clean`. A script places all 47,870 oaks as skinned instances and counts them back, exports a tree that survives a restart, and sets a tree's height. It cannot set the seed. Two answers are missing: the frame cost, and proof that the wind call drives the sway. The result is in [[x4 pve trees and wind]], and it waits for the owner's look and pick.

**The Unreal slot is free** since the owner closed the editor on the evening of 2026-11-27. Check for a running editor before every Unreal command.

**See it, on the dev PC:** the terrain frames in `.runs/previews/`. The trees in `.wt/x4/.runs/x4/clip/clip.gif`, and `on_a.png` and `off_a.png` in `.wt/x4/.runs/x4/wind/`. The level opens as [[2a terrain level]] says under "After the merge".

**The next steps:**
1. When x2d reports: check `git status`, look at its frames, write its note. Then the owner's yes on the surface picks, and a rock test on a real slope.
2. The owner's pick on x4. A second pass has four needs, listed at the end of the x4 note.
3. The ground material, with library surfaces chosen by mask (D-022), after the owner has picked surfaces.
4. The shader cache: the system drive has room again (D-026). Check the next editor log for refused cache writes, and time a second launch. If shaders still compile every time, try option 3 of D-025.
5. Read the Electric Dreams PCG graphs and write down their structure and parameters, as the base for the scatter step (D-032). On the owner's go, once the sample is whole in one place. It needs the Unreal slot and a way to point the kit at a second project.

**Traps:**
- The system drive was nearly full during x4. The engine's shader cache lives there and refused writes, so every start compiled shaders again, and one editor died when the page file could not grow (D-025). It has about 26 GB free since the evening of 2026-11-27 (D-026). Check it before a long Unreal run.
- The copy of the oak pack in `.wt/x4` has two foliage meshes rewritten by an export. Copy the pack again before that worktree is used for anything else.
- The data drive reports more free room than it has. It ran out of real room on 2026-11-27 while Windows showed plenty, and every write over a few megabytes failed. An Unreal run in that state truncated the generated level and two cache files, and the next start crashed in the asset scanner until the level was deleted and rebuilt. Before a long Unreal run, prove room with a real write of about 1 GB, not with the free number.
- The remote branch `terrain` still exists. It is fully on main, and a permission check stopped its delete.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

1. **Experiment x4: a second pass, go or later.** The owner has looked: the trees look good and too alike (D-029), so PVE trees stay the route. Still missing are the frame cost and a clean wind proof. Recommended: the second pass, because the frame cost on the 8 GB card is the number that decides between swaying trees and static ones. The plugins and the Nanite foliage setting are on in the owner's project (D-028).
2. **More room on the system drive (D-026).** The obvious caches are cleared. The larger things are the owner's to pick: the list was given in the session and is kept in private notes.
3. **The Unreal slot.** Free. While the owner's editor is open the slot is taken, and an editor window that opens by itself is a builder's.
4. **Ground surfaces: yes or change, per paint layer.** The pass x2c framed 20 free Megascans surfaces and has a pick for six of the seven layers ([[x2c megascans ground surfaces]]). The contact sheets are in `.runs/x2c/sheets/` on the dev PC. Rock has no pick yet: it needs a test on a slope.
5. **Read the Electric Dreams PCG graphs: go, and finish the sample's move.** The owner wants the scatter built on what that sample does (D-032). The sample is split by a cancelled move: about 26 GB in the launcher's cache and about 29 GB on the data drive. It has to be whole in one place first, and the move is the owner's to finish or to hand over. The City Sample PCG project is not on the PC: a large download and an install ([[PCG in Dense Sample Projects]], D-024).
6. **The closer layer: six picks** in [[Closer Layer - Approaches]]. What it should give first, a scan's own texture, the capture tool (an install), where to prove it, when, and whether the owner can fly a site. Nothing is built before the pick (D-022).
7. **The remote branch `terrain`: delete it, yes or leave.** Merged, and no longer needed.
8. **The Android file server plugin stays off in the project file (D-012): yes or revert.**
9. **The public wording.** The README and the one-line pitch still name drones. Reword them to plain environment generation while the flight side is parked, or leave them.
10. **A look at the working targets:** [[Architecture]] and [[Roadmap]] (D-014), [[Validation]] (D-015).
11. **A license for the repo.** The README says the code has none yet.
12. **The ground surfaces and the tree density.** Seven surfaces as a first cut, and filled trees up to 130 per hectare of canopy, a figure with no source behind it (D-018). Both are tuning data, meant to be changed after a look at the report page.
13. **Who labels the points for rung V3:** the owner by eye, or a separate agent that only sees imagery crops.
14. **A leftover:** a builder's scratch copy at the top of the data drive, `s2s-scratch`, 22 MB. Safe to delete. A safety check stopped the orchestrator from removing a top-level folder.
15. **Installs, when wanted.** Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100, for any C++ (D-009). Stages 1 to 3 do not need it.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Note |
|---|---|---|---|
| x2d | Ground scatter assets from Megascans (D-031): grass, ground plants, forest debris, rubble and rocks, shortlisted per group, installed and framed. A builder started at about 10:25 PM on 2026-11-27 with a 75 minute box, in the owner's project | yes | result in `.runs/x2d/`, note to be written |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]) | yes | the owner's pick |
| 2 | The rest of milestone 2: the ground material from Megascans surfaces chosen by mask (D-022, D-030), the georeference, the level's own checks and frames | yes | the owner's pick of surfaces, after x2c |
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
