---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: stage 1, data in hand, on the first site: Hocking Hills, Ohio (D-016). Generation only for now. The flight side is parked.

## Waiting on the owner

1. **The Fab sign-in, then closing the editor.** Sign in on the editor's Fab tab and accept the license once. While the owner's editor is open the Unreal slot is taken: experiment x2 and the Unreal half of lane 0c start when it closes.
2. **Experiment x4, PVE trees and wind: go or later.** PVE is the owner's pick for trees (D-016). The experiment turns on two experimental plugins, on its own branch.
3. **The Android file server plugin stays off in the project file (D-012): yes or revert.**
4. **The public wording.** The README and the one-line pitch still name drones. Reword them to plain environment generation while the flight side is parked, or leave them.
5. **A look at the working targets:** [[Architecture]] and [[Roadmap]] (D-014), [[Validation]] (D-015).
6. **A license for the repo.** The README says the code has none yet.
7. **Installs, when wanted.** Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100, for any C++ (D-009). Stages 1 to 3 do not need it.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Note |
|---|---|---|---|
| 1b | Fetch, step 2: canopy, imagery with the two biome maps, and vectors with hydrography. Three builders. Step 1 is merged: the contract, and the terrain window for Hocking Hills | no | [[1b fetch]] |
| 1c | Package, step 1: the height layer end to end. Process, the engine's files, the manifest and its schema, the validator on a check registry, a golden fixture, injected faults | no | [[1c package]] |
| 0c | MCP: the client verb, the VerifyKit plugin with three tools, a smoke check. Its offline part runs now, its Unreal part when the slot is free | yes | [[0c mcp tools]] |
| x2 | Assets through Fab library search: find, install and inspect a tree, a rock and a ground surface. Parked on the sign-in and the Unreal slot | yes | [[x2 fab assets]] |

## Next, not started

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1c | Package, steps 2 to 4: the other layers on the grid, ground masks and trees, rungs V1 to V3 of [[Validation]] | no | 1b step 2, 1c step 1 |
| 1d | Report page where the layers line up. Milestone 1 demo | no | 1c |
| 2 | Milestone 2: the level from the package, with its checks and frames. Runs as the commandlet with rendering allowed (x3). Needs its own go | yes | 1c, 0c |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
| x4 | PVE trees and wind: export one tree by script, restart, place 1,000 then 50,000, set the wind. It turns on two experimental plugins on its own branch ([[PVE and Wind]]) | tree assets, wind | yes | the saved tree survives a restart, the trees sway, the frame time on 8 GB, and whether a script can set height or seed |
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

- Research notes say what was read, not what was run. What has been run in Unreal so far: the kit's probes, a public Fab search over MCP, and the landscape recipe on a 127-vertex fixture (x3).
- A level build runs as the commandlet with `-AllowCommandletRendering`. The plain commandlet saves the data but leaves the terrain flat, and opening the level later does not repair it.
- The first landscape build on a cold shader cache can sit silent for 5 minutes. Give that run `--no-progress-sec 900`.
- Not proven yet on the landscape: a real-size terrain (2017 vertices), a material, Nanite.
- The gate covers the Python side only, and CI runs it on every push. Tests that need downloaded data skip when it is absent, and the verdict line says how many skipped. CI has no data, so it always skips those.
- Nothing Unreal runs in CI. The kit's checks run on the dev PC only.
- Every Python name in the material, grass, water and PVE notes is inferred from its C++ name.
- The terms pages of four data sources were not read ([[Third Party]]). Each fetch module reads its own before its layer ships. The Fab license text that could be read says nothing on machine learning (D-008).
- The first site's terrain is on disk: 107 m of relief in the 2 km square, a slot gorge, a valley, a lake, and a road with car parks. What is mapped inside the square comes with the vectors module.
- The terrain's grid is NAD83 and the site frame is WGS84. The default shift between them is good to about a metre. Lane 1c records what was applied, and rung V2 measures it.
- Acceptance data for [[Validation]] has no protected home yet. A worktree only hides it from a builder.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo.
- `preview.py` carries a file-level lint exemption for its long embedded lines.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- All of slice 2 is unresearched, beyond the Mesh Terrain seam idea.
