---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]].

Phase: setup is done on the Python side. The direction is landscape first (D-007). Milestone 1 waits on the exact first site.

## Waiting on the owner

1. **The first site.** A natural US landscape with 1 m lidar terrain. Candidates are being researched. The owner picks one.
2. **The frame-rate target** with collision on. The spec leaves it blank and the perf check needs a limit.
3. **Build tools, when C++ is wanted** (D-009): update Visual Studio 2022 to 17.14 with the C++ game workload and the Windows 11 SDK 26100. Nothing in the landscape slice needs it.
4. **Fab sign-in.** The Fab toolset needs the owner signed in, with the license accepted once in the editor's Fab tab, before an agent can search the library.
5. **A go** for the next lanes: 1a (grid maths), 0b (the Unreal kit MVP) and the asset experiment below.

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## Next, not started (each needs a go)

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1a | Grid and frame maths as pure, tested functions | no | nothing |
| 1b | Fetch modules in parallel: elevation, land cover, canopy, aerial imagery, vectors | no | the first site |
| 1c | Process, package, validator, golden fixture. Masks are computed from land cover plus terrain rules (slope, height, wetness) | no | 1a, 1b |
| 1d | Report page where the layers line up. Milestone 1 demo | no | 1c |
| 0b | Kit MVP on Epic's agent tools: one headless run under agent mode with the mutex and run record, then 5 deliberate failures. Its first check: the project opens | yes | nothing |
| 0c | MCP: client, three VerifyKit tools, smoke check | yes | 0b |
| 2 | Milestone 2: the level from the package, with its checks and frames | yes | 0b, 1c |

## Experiments queued

| Idea | Slot | Decided by |
|---|---|---|
| Fab library search over MCP: find one tree, one rock and one ground surface, install them, then read what landed (format, Nanite, size) | assets | the listed files and their mesh settings |
| A `px4_ulog` reader on a public PX4 log | flight log | the same track checks as the GoPro reader |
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
