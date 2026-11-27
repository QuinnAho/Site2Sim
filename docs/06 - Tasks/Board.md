---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 1, data in hand, on the first site: Hocking Hills, Ohio (D-016). Generation only for now. The flight side is parked.

## Handoff, 2026-11-27 evening

Written at the end of a long session, so the next one starts fresh. Read this, then the tables below.

**Done and on main** (`6b1f7ef` and this note's commit): stage 1 for Hocking Hills. Fetch for seven sources and one reference, the package with every layer, ground masks, a tree table and the engine's files, 35 checks with rungs V1 and V2, the report page, the MCP tools. Gate on main: `PASS gate all - 369 tests, lint clean`.

**In flight: lane 2a, the real terrain in a level.** Branch `terrain` at `ac03b52`, pushed, worktree `.wt/terrain`, no builder running. Rerun by the orchestrator: `PASS gate all (72.4s) - 384 tests, lint clean` and `PASS s2sue check (41.6s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm), trace 100/100 heights within 2 steps (worst 0.082 cm), 140 weights within 2 of 255`. The owner has looked at the frames and said it is fine for now (D-023), so it can merge. Its result is in [[2a terrain level]] on the branch.

**One trap until 2a merges:** the builder ran `process` on `sites/hocking_hills` with the branch's code, so the package on disk has the newer build file. `validate` from main fails it on `unreal.build_matches`. Merging 2a fixes that. So does running `process` from main again.

**The next three steps:**
1. Merge `terrain` in order onto main (the owner's OK is given, D-023), run the gate (384 tests or more), push. Then build the level in the owner's own project from the main checkout, with the editor closed: `python tools/site2sim-ue/s2sue.py build sites/hocking_hills --level /Game/Sites/hocking_hills/hocking_hills`, then the same with `check`. The first build there may sit silent for five minutes on a cold shader cache. Tell the owner how to open it: `python tools/ue-kit/uekit.py editor`, open the level, then `python tools/site2sim-ue/s2sue.py view start_view --poses tools/site2sim-ue/poses/hocking_hills.json`.
2. Experiment x4, PVE trees and wind, has its go (D-021) and its scope ([[x4 pve trees and wind]]). It needs the Unreal slot, its own worktree, and a copy of the oak pack from `ue/Content/Megaplant_Library`.
3. The second asset pass (x2b): the two scans again with a save, allowed by D-020, and a tiling forest floor surface from the library. Then the ground material, with library surfaces chosen by mask (D-022).

**Open calls for the owner:** The six picks in [[Closer Layer - Approaches]]. The ground surfaces and the tree density (D-018). Who labels points for rung V3. The Android file server plugin (D-012). The README's wording. A leftover scratch folder at the top of the data drive, `s2s-scratch`, 22 MB, safe to delete.

**How to work from here:** a fresh session per block of work, a handoff at each milestone, and effort no higher than it needs. The owner's settings now cap effort at xhigh.

## Waiting on the owner

1. **The closer layer: six picks** in [[Closer Layer - Approaches]]. What it should give first, a scan's own texture, the capture tool (an install), where to prove it, when, and whether the owner can fly a site. Nothing is built before the pick (D-022).
1. **The Unreal slot.** Free now. While the owner's editor is open the slot is taken, so say before opening it. An editor window that opens by itself is a builder's.
3. **A tiling forest floor surface.** The library has 24 materials. Pick one, or add one to the library.
2. **Experiment x4, PVE trees and wind: go or later.** PVE is the owner's pick for trees (D-016). The experiment turns on two experimental plugins, on its own branch.
3. **The Android file server plugin stays off in the project file (D-012): yes or revert.**
4. **The public wording.** The README and the one-line pitch still name drones. Reword them to plain environment generation while the flight side is parked, or leave them.
5. **A look at the working targets:** [[Architecture]] and [[Roadmap]] (D-014), [[Validation]] (D-015).
6. **A license for the repo.** The README says the code has none yet.
7. **The ground surfaces and the tree density.** Seven surfaces as a first cut, and filled trees up to 130 per hectare of canopy, a figure with no source behind it (D-018). Both are tuning data, meant to be changed after a look at the report page.
8. **Who labels the points for rung V3:** the owner by eye, or a separate agent that only sees imagery crops.
9. **A leftover:** a builder's scratch copy at the top of the data drive, `s2s-scratch`, 22 MB. Safe to delete. A safety check stopped the orchestrator from removing a top-level folder.
10. **Installs, when wanted.** Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100, for any C++ (D-009). Stages 1 to 3 do not need it.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Note |
|---|---|---|---|
| 2a | The real terrain in a level. Built and proven on its branch, `terrain`: one command builds it, a second process reads it back exactly, and two faults turn the check red. The owner's OK is given (D-023). To merge, then build in the owner's project | yes | [[2a terrain level]] |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |
| x4 | PVE trees and wind, from the Megaplants oak pack: place 1,000, 10,000 and all 47,870 trees as skinned instances, show the sway by frames, measure the cost on the 8 GB card, and find out what a script can control. Go given (D-021). On its own branch with two experimental plugins on | yes | the Unreal slot, after 2a |
| x2b | Assets, second pass: install the two scans again with a save step (allowed by D-020), and pick a tiling forest floor surface from the library | yes | the Unreal slot, after 2a and x4 |
| 2 | The rest of milestone 2: a plain material, the georeference, the level's own checks and frames | yes | 2a |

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

## Known

- Research notes say what was read, not what was run. What has been run in Unreal so far: the kit's probes, a public Fab search over MCP, the landscape recipe on a 127-vertex fixture (x3), and the three VerifyKit tools with their smoke check (0c).
- Assets through Fab work with no click after the owner's sign-in (x2). The oak pack is on disk in the owner's project, ignored by git. The editor rewrites a tracked config file with a default preview profile whenever an asset preview opens: it was restored once, and will need the same again.
- The project file now names the kit's folder as a plugin folder and turns on the VerifyKit plugin, editor only. The owner's project was opened through the kit after the merge and lists the toolset.
- A fresh editor refuses tool calls for about 7 seconds after its port answers. The kit waits for it. A tool call takes about 1 s, of which the engine needs under 0.1 s: the rest is not explained yet.
- A level build runs as the commandlet with `-AllowCommandletRendering`. The plain commandlet saves the data but leaves the terrain flat, and opening the level later does not repair it.
- The first landscape build on a cold shader cache can sit silent for 5 minutes. Give that run `--no-progress-sec 900`.
- Not proven yet on the landscape: a real-size terrain (2017 vertices), a material, Nanite.
- The gate covers the Python side only, and CI runs it on every push. Tests that need downloaded data skip when it is absent, and the verdict line says how many skipped. CI has no data, so it always skips those.
- Nothing Unreal runs in CI. The kit's checks run on the dev PC only.
- Every Python name in the material, grass, water and PVE notes is inferred from its C++ name.
- Each fetch module's terms were read by its builder and are in its record ([[Third Party]]). No terms page was found for LANDFIRE: its product metadata says no constraints. The Fab license text that could be read says nothing on machine learning (D-008).
- Not verified in the fetched data: the canopy map's no-data value and image dates, what the forest type map's value 0 means, and whether the imagery service resampled.
- Lane 1c is merged through step 4: the package, 35 checks, and rungs V1 and V2 of the ladder. On the real site 31 checks pass, one is over its starting value without gating (roads sit 1.6 m west of the imagery), and three say "no result" because their match is too weak to trust.
- Rung V1 is proven by four faults and does not gate. It had 46 open cells to compare here, and a site with no open ground gives it no result.
- No registration check gates yet. Two faults, a layer moved by 3 cells and vectors rotated by 2 degrees, are listed as not caught at gating strength. Tests show the measures move under them.
- Two checks, the ground shares and the tree stand, only print numbers. They compare nothing and still count as passed.
- The masks and the tree table are unmeasured: there are no labelled points and no lidar canopy yet, so the checks prove they are well formed, not that they are right.
- A third of the tree table is trees the canopy map really shows. Two thirds are filled in, marked as such.
- The canopy against the imagery gives no result: its best match, 2 m south, is too weak to trust (0.629 against 0.625 with no shift). So how well the canopy map registers is still unknown.
- All seven source windows for the first site are on disk ([[1b fetch]]). The square holds 107 m of relief, a slot gorge, a valley and a lake. It is a busy park, not empty: 41 buildings, about 33 km of roads and trails, a campground.
- The mapped streams and the lake outline come from the older national hydrography lines and sit tens of metres off the lidar terrain in places.
- The Overture release is pinned at 2026-11-18.0 in the fetch tuning. Its files are public for about 60 days, and the schema breaks on 2026-12-16, so the pin needs a new look before mid January 2027.
- The aerial imagery service refuses exports near its own stated limit, so the imagery comes in 16 chunks and takes a minute.
- The terrain's grid is NAD83 and the site frame is WGS84. The default shift between them is good to about a metre. Lane 1c records what was applied, and rung V2 measures it.
- Acceptance data for [[Validation]] has no protected home yet. A worktree only hides it from a builder.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo.
- `preview.py` carries a file-level lint exemption for its long embedded lines.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- Slice 2, the closer layer, is being researched for the first time (D-022). Before that only the Mesh Terrain seam idea existed.
- The first terrain frames colour the ground by mask in flat colours. That is a debug view. The real ground material uses library surfaces chosen by mask, and the aerial image is never put on the ground (D-022).
