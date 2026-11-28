---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## Handoff, 2026-11-27 evening, second block

**Done and on main:** stage 1 for Hocking Hills, and lane 2a, the real terrain in a level. `terrain` went onto main in order at `e6ecbee`. Gate on that head: `PASS gate all (79.9s) - 384 tests, lint clean`. The level is built in the owner's own project and read back exactly ([[2a terrain level]]). `validate` from main passes the package again, so the trap in the last handoff is gone.

**See the level:** `python tools/ue-kit/uekit.py editor`, open `/Game/Sites/hocking_hills/hocking_hills`, then `python tools/site2sim-ue/s2sue.py view start_view --poses tools/site2sim-ue/poses/hocking_hills.json`. Only while no builder holds the Unreal slot. Six frames from the owner's project are in `.runs/previews/` on the dev PC.

**In flight: experiment x4, PVE trees and wind.** Branch `pve-wind`, worktree `.wt/x4`, a builder started at about 5:45 PM on 2026-11-27 with a 150 minute box. It holds the Unreal slot. Its scope and its result go in [[x4 pve trees and wind]].

**Also in flight:** a read-only research pass on dense PCG in Epic's sample projects (D-024). Its note lands in `docs/03 - Research/`, then goes into the [[Research Index]].

**The next steps:**
1. When x4 reports: run the gate on its head in `.wt/x4`, look at its frames, and put its numbers in front of the owner. It is an experiment, so nothing merges before the owner has seen the frames and picked.
2. The second asset pass (x2b), in the owner's project, once the slot is free: the two scans again with a save (D-020), and a short list of tiling forest floor surfaces from the library for the owner's pick.
3. The ground material, with library surfaces chosen by mask (D-022). It needs the owner's pick of surfaces first.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs.

## Waiting on the owner

1. **The closer layer: six picks** in [[Closer Layer - Approaches]]. What it should give first, a scan's own texture, the capture tool (an install), where to prove it, when, and whether the owner can fly a site. Nothing is built before the pick (D-022).
2. **The Unreal slot.** Taken by the x4 builder until it reports. While the owner's editor is open the slot is taken, so say before opening it. An editor window that opens by itself is a builder's.
3. **A tiling forest floor surface.** The library has 24 materials. Pick one, or add one to the library. The second asset pass brings a short list.
4. **The Android file server plugin stays off in the project file (D-012): yes or revert.**
5. **The public wording.** The README and the one-line pitch still name drones. Reword them to plain environment generation while the flight side is parked, or leave them.
6. **A look at the working targets:** [[Architecture]] and [[Roadmap]] (D-014), [[Validation]] (D-015).
7. **A license for the repo.** The README says the code has none yet.
8. **The ground surfaces and the tree density.** Seven surfaces as a first cut, and filled trees up to 130 per hectare of canopy, a figure with no source behind it (D-018). Both are tuning data, meant to be changed after a look at the report page.
9. **Who labels the points for rung V3:** the owner by eye, or a separate agent that only sees imagery crops.
10. **A leftover:** a builder's scratch copy at the top of the data drive, `s2s-scratch`, 22 MB. Safe to delete. A safety check stopped the orchestrator from removing a top-level folder.
11. **Installs, when wanted.** Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100, for any C++ (D-009). Stages 1 to 3 do not need it.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Note |
|---|---|---|---|
| x4 | PVE trees and wind, from the Megaplants oak pack: place 1,000, 10,000 and all 47,870 trees as skinned instances, show the sway by frames, measure the cost on the 8 GB card, and find out what a script can control. Go given (D-021). On its own branch, `pve-wind`, with two experimental plugins on. A builder is running | yes | [[x4 pve trees and wind]] |
| r | Research: how Epic's shipped samples, the City Sample and Electric Dreams, build a dense world with PCG, and what Site2Sim takes from it (D-024). Read only. An agent is writing [[PCG in Dense Sample Projects]] | no | [[Research Index]] |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |
| x2b | Assets, second pass: install the two scans again with a save step (allowed by D-020), and bring a short list of tiling forest floor surfaces from the library | yes | the Unreal slot, after x4 |
| 2 | The rest of milestone 2: the ground material from library surfaces chosen by mask (D-022), the georeference, the level's own checks and frames | yes | the owner's pick of surfaces, and x2b |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
| | Terrain detail: the level reads as low in resolution up close (D-023). Compare ways to add detail finer than the 1 m data: detail from the ground material (normals, displacement), lidar points gridded finer where they are dense enough, and an erosion-style pass | terrain builder, ground material | yes | frames from the same close poses, and the measured surface must not move: heights at the checkpoints stay within the read-back limit, or the result says where they do not |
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
