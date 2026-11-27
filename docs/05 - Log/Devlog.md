---
updated: 2026-11-27
---
# Devlog

Append-only. Read the tail, never the whole note.

### 5:56 AM, Nov 27  Kickoff and research pass 1

- **What happened:** the vault was made and eleven research agents answered the spec's first open questions from the UE 5.9.0 source and the web. The architecture note was written with ten calls for the owner. Nothing was built and nothing was run in Unreal.
- **Why it matters:** the three questions the spec says "decide how slice 1 is built" now have answers with file and line evidence: Landscape, not Mesh Terrain. Build, not buy. Editor Python for the import, with no C++. Four requirements the owner added the same day are in the design: a generic verification loop, MCP tools as part of it, a language split chosen for agent iteration, and modules that make an idea an MVP and then a decision.
- **Evidence:** the eleven notes in `03 - Research`, indexed in [[Research Index]], each with a "Not verified" list. Checked by the orchestrator against the source: the landscape API (`LandscapeEditorSubsystem.h:36-191`, `.cpp:1084-1196`), the render checks (`LandscapeEditLayers.cpp:7082, 7989`), the missing mutex in DEEP's harness, and the MCP server already running in this project (the editor log of 2026-11-27).
- **Found on the way:** the Unreal project cannot build yet. The game module lost its `IMPLEMENT_PRIMARY_GAME_MODULE` line, and UE 5.9 needs Visual Studio 17.14 where the dev PC has 17.11 (`Engine/Config/Windows/Windows_SDK.json:87`). Both are on the [[Board]].
- **Not verified:** everything Unreal. The agents read source and ran nothing.

### 6:25 AM, Nov 27  Public scrub, the environment, the gate and the first flight example

- **What happened:** the repo turned out to be public, so everything personal or employer-related was taken out and the first commit was rewritten before the first push (D-005). `uv` now runs the Python environment in `pipeline/` with a lock file. The gate, `python tools/gate.py`, was built and proven. Two public example flights were downloaded into `data/`, and the flight log slot got its first reader and a preview page (D-006).
- **Why it matters:** the project has a proven gate before its first feature, and a real flight with sensor data to aim at. The Zurich sample also measures the problem the spec worries about: its GPS sits 3.6 m from the photogrammetry ground truth on average, and up to 24.5 m.
- **Evidence:**
  - Gate, run by the orchestrator on the committed code: `PASS gate all - 17 tests, lint clean`. A deliberately failing test gave `FAIL ... 1 failed`, a 30 s sleep with a 5 s limit gave `FAIL ... test timed out after 5s` with no process left behind, and a lint error inside `tools/` gave `FAIL gate lint`. With the data folder empty the line reads `PASS gate all - 9 tests, 8 skipped, lint clean`. The builder also proved zero tests and a missing report.
  - Environment: rasterio 1.5.2 on GDAL 3.12.2, pyproj 3.8.0 on PROJ 9.8.1, numpy 2.5.5. A site-centred transverse Mercator puts a point 0.0090 degrees north of the centre at 1000.187 m, against 1000.19 m worked by hand.
  - GoPro Karma sample: 47 position rows over 12 s at about 3.6 Hz. The logged yaw of -28 degrees matches the direction of the ground track.
  - See it: `data/flights/gopro_karma/out/preview.html` and `data/flights/zurich_mav/look/contact_sheet.jpg` (both local, not in git).
- **Reuse check:** the GPMF parser was written by hand, 149 lines. Checked afterwards on PyPI: `telemetry-parser` (MIT or Apache-2.0, Windows wheels) reads GoPro, DJI, Sony, Insta360 and Betaflight logs and is queued as an experiment. `rosbags` and `pyulog` are pure Python with permissive licenses. `orangebox` is GPL-3.0.
- **Not verified:** the video playing in a normal browser, the sync between the Karma telemetry and the video beyond one-second payloads, and anything Unreal.

### 6:49 AM, Nov 27  Landscape first, the C++ module parked, assets through Fab

- **What happened:** the owner set the direction to mostly natural landscape and answered the open calls (D-007, D-008, D-009). The C++ module was removed and the Unreal project was committed as a Blueprint-only baseline, without the Android token the editor had written into the engine config. Research on the landscape look came back early.
- **Why it matters:** the first slice now plays to the strongest data (1 m terrain, 1 m canopy heights) and skips the hardest parts (facades, scripted road geometry). Every Unreal lane is unblocked, because nothing has to compile. And the asset workflow the owner asked for exists in the engine: the Fab toolset searches the owner's library and installs listings as MCP tools.
- **Evidence:** `FabToolset.h:282` (`SearchFabMyLibrary`) and `:399` (`InstallFabListing`), and the editor log line that registers the Fab toolset in this project. The gate after the change: `PASS gate all - 17 tests, lint clean`.
- **Not verified:** that the editor opens the project after the module was removed, any Megascans asset on disk, and the Fab license terms on machine learning.
- **Also:** the Unreal project folder was renamed on disk from `Site2Sim/` to `ue/` during this session. The ignore rules, the docs and git were moved to the new name in the same hour. For about 20 minutes the editor's `Saved` folder was not ignored. Nothing from it was staged, committed or pushed, and the pre-push scan would have blocked it.

### 7:20 AM, Nov 27  Lane 1a merged: the frame maths

- **What happened:** the site frame, the landscape layout, the grid transform, the height encoding and the engine coordinates landed as five pure modules in `pipeline/src/site2sim/frames/`, tests first.
- **Why it matters:** every layer, the landscape and every replayed flight go through these formulas. The lane also caught a wrong number in the research: the worked example's northing is 1000.24 m, not 1000.19 m, because a point off the central meridian gains a small transverse Mercator term. The research note and the lane note now say so.
- **Evidence:** `PASS gate all - 67 tests, lint clean` on main, run by the orchestrator on the committed head. 50 of the tests are new, each with its expected value worked by hand in a comment.
- **Not verified:** the Y flip and the yaw sign on a real landscape. That is the Unreal lanes' job.

