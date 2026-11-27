---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]].

Phase: foundations are built. Stage 1, data in hand, waits on the exact first site.

## Waiting on the owner

1. **The first site.** Three candidates with 1 m lidar terrain, all natural and public ([[Landscape Flights and Sites]]): Hocking Hills, Ohio (sandstone gorges and hardwood forest, 89 m of relief in 2 km). Jackson Demonstration State Forest, California (redwood and fir, logging roads, 180 m). Looking Glass Rock, North Carolina (a granite dome in forest, 356 m). The recommendation is Hocking Hills: gentle enough for a first build, with gorges, forest, trails and streams to test every layer.
2. **A Fab sign-in.** `python tools/ue-kit/uekit.py editor` opens the editor. Sign in on its Fab tab and accept the license once. Experiment x2 is ready apart from that: the library search answered "Not signed in".
3. **A look at what was taken as a working target overnight:** [[Architecture]] and [[Roadmap]] (D-014), [[Validation]] (D-015), and one line changed in the project file (D-012).
4. **The reading of the wind note** (D-013): the PCG framework, or the Procedural Vegetation Editor. The research covers both.
5. **Installs, when wanted.** Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100, for any C++ (D-009). Linux or WSL2 for PX4. Stages 1 to 3 need neither.
6. **A license for the repo.** The README says the code has none yet.
7. **A go** for lanes 1b to 1d, 0c and 2, and for the experiments below that are marked as needing one.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress

| Lane | What | Unreal | Note |
|---|---|---|---|
| x2 | Assets through Fab library search: find, install and inspect a tree, a rock and a ground surface. Parked on the sign-in | yes | [[x2 fab assets]] |

## Next, not started (each needs a go)

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1b | Fetch modules in parallel: elevation, aerial imagery, canopy, biome, vectors | no | the first site |
| 1c | Process, package, validator, golden fixture. The report format and the check registry of [[Validation]] start here | no | 1b |
| 1d | Report page where the layers line up. Milestone 1 demo | no | 1c |
| 0c | MCP: client, three VerifyKit tools, smoke check | yes | nothing |
| 2 | Milestone 2: the level from the package, with its checks and frames. Runs as the commandlet with rendering allowed (x3) | yes | 1c |

## Experiments queued

Each needs a go. "Decided by" is fixed before the run.

| # | Idea | Slot | Unreal | Decided by |
|---|---|---|---|---|
| x4 | PVE trees and wind: export one tree by script, restart, place 1,000 then 50,000, set the wind. It turns on two experimental plugins on its own branch ([[PVE and Wind]]) | tree assets, wind | yes | the saved tree survives a restart, the trees sway, the frame time on 8 GB, and whether a script can set height or seed |
| x5 | Mesh Terrain on a 256 m patch with a stamped texture and a carved sphere ([[Mesh Terrain Deep Dive]]) | terrain builder | yes | it builds, saves, reloads and traces at the right heights |
| x6 | Wetness at 1 m against 3 m, checked against mapped streams ([[Terrain Tools]]) | terrain derivatives | no | over 70% of stream length inside the wettest 10% of cells, no false ponds at roads, under 2 minutes |
| x7 | Lidar points to ground and canopy with no PDAL | elevation, canopy | no | median difference to the 1 m terrain under 0.2 m, under 5 minutes |
| x8 | Rules against a small model for ground masks ([[Land Cover Mapping]]) | ground masks | no | 900 hand-labelled points. The model must win by 5 points overall |
| x9 | PX4 on its own physics with Unreal drawing the pose ([[PX4 with Unreal]]). Needs the installs above | fly | yes | the drawn drone sits on the georeferenced ground at the home point |
| | A material built by recipe against the engine's `PCG_LandscapeLarge` | ground material | yes | frames from the same poses |
| | Landscape grass types against PCG runtime grass | grass | yes | frames and frame time from the same poses |
| | A water plane against a Water plugin lake | water | yes | the baked heights are unchanged after the lake is added |
| | Depth and labels from one pose: a landscape, three labelled cubes and a hill, captured as 32-bit depth and as class ids ([[Sensors and Labels]]) | labels, sensors | yes | depth at a cube's centre within 1 cm, class ids exact, a cube behind the hill reads as ground |
| | The sun from a date and place: set the light by script, read it back, and measure the shadow of a 2 m post ([[Sun Sky and Weather]]). The pure sun function and its test need no Unreal | sky | partly | the shadow's bearing within 3 degrees and its length within 15%, and two renders that match with exposure fixed |
| | A `px4_ulog` reader on a public PX4 log. A 17 minute forest flight is picked out in [[Landscape Flights and Sites]] | flight log | no | the same track checks as the GoPro reader |
| | A `zurich_mav` reader, with the GPS track drawn against the ground truth | flight log | no | the same track checks |
| | `telemetry-parser` as one reader for GoPro, DJI and Betaflight | flight log | no | the GoPro sample read both ways, same numbers |

## Known

- Research notes say what was read, not what was run. What has been run in Unreal so far: the kit's probes, a public Fab search over MCP, and the landscape recipe on a 127-vertex fixture (x3).
- A level build runs as the commandlet with `-AllowCommandletRendering`. The plain commandlet saves the data but leaves the terrain flat, and opening the level later does not repair it.
- The first landscape build on a cold shader cache can sit silent for 5 minutes. Give that run `--no-progress-sec 900`.
- Not proven yet on the landscape: a real-size terrain (2017 vertices), a material, Nanite.
- The gate covers the Python side only, and CI runs it on every push. Tests that need downloaded data skip when it is absent, and the verdict line says how many skipped. CI has no data, so it always skips those.
- Nothing Unreal runs in CI. The kit's checks run on the dev PC only.
- Every Python name in the material, grass, water and PVE notes is inferred from its C++ name.
- The terms pages of four data sources were not read ([[Third Party]]). The Fab license text that could be read says nothing on machine learning (D-008).
- Acceptance data for [[Validation]] has no protected home yet. A worktree only hides it from a builder.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo.
- `preview.py` carries a file-level lint exemption for its long embedded lines.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- All of slice 2 is unresearched, beyond the Mesh Terrain seam idea.
