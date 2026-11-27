---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]].

Phase: setup is done on the Python side. The direction is landscape first (D-007). Milestone 1 waits on the exact first site.

## Waiting on the owner

1. **The first site.** Three candidates with 1 m lidar terrain, all natural and public ([[Landscape Flights and Sites]]): Hocking Hills, Ohio (sandstone gorges and hardwood forest, 89 m of relief in 2 km). Jackson Demonstration State Forest, California (redwood and fir, logging roads, 180 m). Looking Glass Rock, North Carolina (a granite dome in forest, 356 m). The recommendation is Hocking Hills: gentle enough for a first build, with gorges, forest, trails and streams to test every layer.
2. **A Fab sign-in**, when lane 0b is done: sign in on the editor's Fab tab and accept its license once. Experiment x2 needs it.
3. **Keep the editor closed** while lane 0b runs. The dev PC runs one Unreal process at a time.
4. **Build tools, when C++ is wanted** (D-009): Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100. Nothing in the landscape slice needs it.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## In progress (go given 2026-11-27, D-010)

| Lane | What | Unreal | Note |
|---|---|---|---|
| 0b | The Unreal kit on Epic's agent tools: `info`, `run`, `editor`, the mutex, the run record, proven with deliberate failures | yes | [[0b unreal kit]] |
| x2 | Assets through Fab library search: find, install and inspect a tree, a rock and a ground surface | yes | [[x2 fab assets]]. Starts after 0b |

## Running overnight (loop, D-011)

Seven research passes (terrain tools, land cover mapping, enterprise prior art and standards, PX4 with Unreal, Mesh Terrain, grass and water, the validation loop), then the long-term architecture and one morning report under `05 - Log/Reports`.

## Next, not started (each needs a go)

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1b | Fetch modules in parallel: elevation, land cover, canopy, aerial imagery, vectors | no | the first site |
| 1c | Process, package, validator, golden fixture. Masks are computed from land cover plus terrain rules (slope, height, wetness) | no | 1a, 1b |
| 1d | Report page where the layers line up. Milestone 1 demo | no | 1c |
| 0c | MCP: client, three VerifyKit tools, smoke check | yes | 0b |
| 2 | Milestone 2: the level from the package, with its checks and frames | yes | 0b, 1c |

## Experiments queued

| Idea | Slot | Decided by |
|---|---|---|
| A `px4_ulog` reader on a public PX4 log. A 17 minute forest flight is picked out in [[Landscape Flights and Sites]] | flight log | the same track checks as the GoPro reader |
| A `zurich_mav` reader, with the GPS track drawn against the ground truth | flight log | the same track checks |
| `telemetry-parser` as one reader for GoPro, DJI and Betaflight | flight log | the GoPro sample read both ways, same numbers |
| Which headless form keeps a landscape edit: `-ExecutePythonScript` or the commandlet with rendering allowed | the kit | the saved level's heights read back, lane 0b |
| The engine's `PCG_LandscapeLarge` as the starter ground material, against a material built by a Python recipe | ground material | frames from the same poses |

## Known

- Nothing in the research notes was run. Every Unreal claim comes from reading the 5.9 source.
- The Unreal project is Blueprint-only and committed as a baseline. That the editor opens it after the C++ module was removed has not been checked: it is the first check of lane 0b.
- The gate covers the Python side only. Tests that need downloaded data skip when it is absent, and the verdict line says how many skipped.
- The Fab license text that could be read says nothing on machine learning or synthetic data. Flagged in D-008.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo.
- `preview.py` carries a file-level lint exemption for its long embedded lines.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- Research still open: the grass comparison and the species data in [[Landscape Look]], and all of slice 2.
