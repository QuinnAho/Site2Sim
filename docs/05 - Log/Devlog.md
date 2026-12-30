---
updated: 2026-11-28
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

### 7:10 AM, Nov 27  Lane 0b merged: the Unreal kit, a readme and CI

- **What happened:** the generic Unreal kit landed with `info`, `run` and `editor`. The repo got a README, and the gate now runs on every push in GitHub Actions. The Android file server plugin was turned off in the project file, because the engine wrote a token into a tracked config file on every run (D-012).
- **Why it matters:** an Unreal claim can now be run instead of read, and a run tells the truth about how it went: PASS only on exit code 0, an `ok` result file and the script's own sentinel. The project opens headless since the C++ module was removed.
- **Evidence:** run by the orchestrator on main. `PASS uekit run (13.1s) - noop ran (engine 5.9.0)`. Four deliberate failures went red: a script that raises, a clean exit with no sentinel, a sleep past a 20 s limit (exit 124, no process left), and a second run while the first held the lock. The verdict lines are in [[0b unreal kit]]. CI: five runs on a clean machine, all green. A public Fab search over MCP, called from a script, returned real listings.
- **Not verified:** the refusal while an editor is open was shown by the builder and not rerun. Nothing Unreal runs in CI.

### 7:40 AM, Nov 27  The night loop: eleven research notes and the long-term design

- **What happened:** eleven more research notes were filed (24 in all), and four design notes were written from them: [[Architecture]], [[Roadmap]], [[Validation]] and [[Third Party]]. They are working targets until the owner reviews them (D-014, D-015). The owner's note on PCG and wind is logged as D-013.
- **Why it matters:** the project has a target to grow toward. Four things stay stable (the package schema, the slot interfaces, the record formats, the tool names) and everything else is a module that can be swapped. The validation loop has a design: six rungs that each compare the build with something it did not use, and a list of injected faults that every check must catch before it is trusted.
- **What the research changed:** ground masks come from rules on aerial imagery, canopy height and terrain, not from a 10 m land cover map or a trained model. Wind only moves skinned instances, so trees that sway are grown with PVE and placed by PCG. Mesh Terrain is for gaps only. The level build has to write labels from the start. No open data can measure the true accuracy of 1 m lidar terrain, so the terrain check catches gross errors and the accuracy figure is inherited from the source.
- **Evidence:** the notes in `03 - Research`, each with a "Not verified" list. Two things were checked by hand: the worked sun position in [[Sun Sky and Weather]] and its light rotation.
- **Not verified:** everything in those notes that touches Unreal. They were read from source, not run.

### 8:00 AM, Nov 27  Experiment x3 merged: the landscape recipe works on a fixture

- **What happened:** a script made a World Partition level, created a landscape, imported a 16-bit heightmap and two weight masks, and saved. A second process loaded the level and read it back. Three headless forms were compared.
- **Why it matters:** the whole Unreal plan rested on a recipe that had only been read in source. It is now run. The form to use is the commandlet with `-AllowCommandletRendering`. The plain commandlet keeps the data but never merges it into the terrain, so the saved level is flat. A north-up image needs no flip.
- **Evidence:** rerun by the orchestrator on main. `PASS uekit run (22.7s) - heights ok, masks ok, merged ok, collision ok` with rendering, and `FAIL ... merged FAIL, collision FAIL` under the plain commandlet. Stored and merged heights were exact at 9 named vertices, the flipped order was off by 20 m, and traces at 5 points were within 1.6 cm. The table is in [[x3 landscape probe]]. Gate: `PASS gate all - 67 tests, lint clean`.
- **Found on the way:** the first build on a cold shader cache sat inside one engine call for about 5 minutes with no log line, and the kit's watchdog killed it twice. `run` now takes `--no-progress-sec` for that. Generated levels also put their actors under `ue/Content/__ExternalActors__/`, which now has its own ignore line.
- **Seen:** frames of both levels in the collision view are in [[x3 landscape probe]]. The level from the plain commandlet is flat in the editor too, and opening it does not repair it.
- **Not verified:** a real-size landscape (2017 vertices), Nanite and a landscape material.

### 12:20 PM, Nov 27  The owner's answers: Hocking Hills, PVE, generation only

- **What happened:** the owner read the night loop's report and answered (D-016). The first site is Hocking Hills, Ohio. The wind note meant PVE, so PVE is the first choice for trees. The flight side is parked: generation only for now. A go for the tools lane (0c).
- **Why it matters:** stage 1 could start. The orchestrator read the site pick as the go for the data lanes 1b to 1d, and said so.
- **What changed in the notes:** the flight experiments moved to a parked list on the [[Board]], and the [[Roadmap]] marks the flight track as parked. The spec is unchanged.

### 12:50 PM, Nov 27  Lane 1b step 1 merged: the fetch contract and the first real data

- **What happened:** the fetch slot got its contract, and its first module, `usgs_3dep`, brought the 1 m terrain for Hocking Hills onto disk. A request file names the site, and one command fetches it.
- **Why it matters:** this is the first real data in the project, and the pattern every other source follows: the source's own grid and values, untouched, with a hash, a license and a credit line. A failed fetch leaves nothing behind.
- **Evidence:** rerun by the orchestrator. `PASS gate all (2.1s) - 104 tests, lint clean` on main. `ok   elevation: usgs_3dep v1, elevation.tif 13116343 bytes, sha256 89dd35cf7f8f, data 1117bb628dd6, 5.9 s`, the same hashes as the builder's two runs. A site with no 1 m cover: `FAIL elevation: no 3dep 1 m tile covers this site`, exit code 1, no folder left. The numbers are in [[1b fetch]].
- **Seen:** a shaded picture of the window, made by a one-off script. The square holds a slot gorge, a valley along its south edge, a lake, and a road with car parks in the north-west. Relief inside the square is 107 m. The research had guessed 89 m from 25 points.
- **Found on the way:** the window is 2559 pixels wide, not 2516, because the source's grid is turned about 1 degree from north here. The terrain's grid is NAD83 and the site frame is WGS84, about a metre apart by default. That is recorded for lane 1c.
- **Not verified:** the geoid model behind the heights, the stated vertical accuracy, and a real mosaic of two tiles.

### 1:10 PM, Nov 27  Lane 1b step 2 merged: six more sources, and the site turns out to be a busy park

- **What happened:** three builders added six fetch modules on the step 1 contract: canopy height, aerial imagery, two 30 m biome maps, hydrography, and roads, tracks and buildings from a pinned Overture release. One command now fetches all seven windows for Hocking Hills.
- **Why it matters:** stage 1 has its inputs. Each window is the source's own grid and values with a hash, a license and a credit line, and each builder read its source's terms.
- **What the data says:** forest up to 34 m over 90% of the window. Imagery at 0.3 m from 25 May 2023, in leaf. Mesophytic and oak forest, with oak and hickory as the main group. Inside the square: 41 buildings (a visitor centre, a lodge, 17 cabins), about 33 km of roads and trails, a campground, a 7 hectare lake and a creek.
- **Evidence:** every module rerun by the orchestrator, with the builders' hashes each time. `PASS gate all (3.8s) - 153 tests, lint clean` on main after the three merges. Pictures of each layer were made by one-off scripts: the roads sit on the road cuts and the car parks on their terraces.
- **Found on the way:** one hash in a builder's note was mistyped by a character, caught by the rerun and corrected. The imagery service fails near its own stated export limit. The LANDFIRE service carries no code table, so names come from the product's own table. The mapped water is the older, coarser hydrography.
- **Not verified:** the canopy map's no-data value and image dates, the meaning of value 0 in the forest type map, and whether the imagery service resampled. The lists are in [[1b fetch canopy]], [[1b fetch imagery]] and [[1b fetch vectors]].

### 1:15 PM, Nov 27  Lane 1c step 1 merged: the site package exists, for one layer

- **What happened:** `process` turns the raw terrain into the height layer on the site grid, writes the engine's two files and a manifest. `validate` runs ten checks through a generic registry, writes a report and prints one PASS or FAIL line. The package contract is at version 0.1.0, with schemas for the manifest, the build file and the report.
- **Why it matters:** this is the seam between the data work and the engine. The build file leaves the engine nothing to work out: layout, scales, location, encoding, north up, no flip.
- **Evidence:** `PASS gate all (9.4s) - 202 tests, lint clean` on main, run by the orchestrator. A golden site, the gorge at 127 vertices, is rebuilt offline in the gate and compared with stored results. Nine injected faults each turn a named check red, and a test holds that only a check with a fault may call itself proven or gating.
- **Numbers:** 2017 x 2017 cells, 218.70 to 326.06 m, Z scale 25, a height step of 1.95 mm. Process takes 3.6 s and validate 4.9 s. The layer is within 15 cm of the raw window on smooth ground.
- **Found on the way:** GDAL's default warp shortcut moved heights by up to 18 mm, so the exact transform is used. The datum step PROJ applies between the source's NAD83 grid and the site frame is a zero shift stated at 4 m, and the manifest says so. A raw record was tied to the whole request, so adding a slot orphaned the earlier windows: a follow-up ties it to the site's geometry and its own module.
- **Not verified:** the real run on the shared site folder (the follow-up does it), the golden comparison on another machine (CI decides), and the engine reading these files.

### 1:35 PM, Nov 27  The real site passes end to end, and a record is tied to its site

- **What happened:** a raw record now holds a hash of the site's geometry and its own format number, not a hash of the whole request. All seven windows were fetched again under the full request, and `process` then `validate` ran on the shared site folder.
- **Why it matters:** adding a layer to a request no longer orphans the windows fetched before it. The whole chain for one layer, from a request file to a checked package, has now run on the real site from main.
- **Evidence:** run by the orchestrator on main. `PASS gate all (7.0s) - 204 tests, lint clean`. `ok   process: hocking_hills, 2.9 s`. `PASS validate hocking_hills - 10 checks, 10 passed (4.8s)`. The seven window hashes did not change. A true FAIL on the real package: with the height image flipped in a scratch copy, `FAIL validate hocking_hills - failed: files.hashes, unreal.height_roundtrip, unreal.build_matches`, exit code 1. CI was green on the package merge, so the golden site also rebuilds on another machine.
- **Lane 0c:** its offline half is built on its branch, with the kit's own tests as a new gate step. Its editor checks did not run, because the owner's editor held the Unreal slot. It is not merged.
- **Not verified:** the engine reading the package's two files.

### 2:05 PM, Nov 27  Lane 1c step 2 merged: every layer on one grid

- **What happened:** `process` now puts canopy, 4-band imagery, the two class maps and slope on the site grid beside the height, clips the nine vector files to the square in site metres, and writes `ATTRIBUTION.md` from the layers' own source blocks. The manifest is at schema 0.2.0, by optional fields only. `validate` runs 17 checks.
- **Why it matters:** every later step, the ground masks, the trees and the engine build, reads layers that already line up cell for cell. The attribution duty no longer depends on memory.
- **Evidence:** run by the orchestrator on main. `PASS gate all (30.0s) - 238 tests, lint clean`. `ok   process: hocking_hills, 28.2 s`. `PASS validate hocking_hills - 17 checks, 16 passed, not gating: registration.canopy_ndvi (12.7s)`. The height layer's hash did not change. Eight new faults each turn a named check red. The slope picture shows the gorge walls steep and the lake flat.
- **The first registration number:** the canopy layer sits 0.54 m east and 2.02 m south of the imagery. The match is weak: 0.629 at the best shift against 0.625 with none. It is over the 1.5-cell starting value of rung V2, and the check is at the "measured" stage, so it reports and does not gate. It cannot tell the datum step from the canopy model's own placement.
- **Lane 1d:** the report page is built on its branch and shows the terrain. It is being brought up to the new manifest so it draws the class maps and the vectors too. It waits for the owner's eyes before it merges.
- **Not verified:** the golden site with its new layers on another machine (CI decides), and other readers of the GeoParquet files than the one used.

### 2:50 PM, Nov 27  Lane 1c step 3 merged: ground masks and a tree table

- **What happened:** `process` now writes seven ground masks by rules and a tree table, with the engine's files for both: seven 8-bit paint images and a table of trees in engine units. The manifest is at schema 0.3.0 and the build file at 0.2.0, by optional fields only. `validate` runs 28 checks.
- **Why it matters:** the package now holds what a first level needs from the data side: terrain, what the ground is made of, and where the trees stand.
- **A stop that worked:** the builder measured before building and stopped on its own clause. The canopy map supports about 16,000 tree tops, 43 per hectare, because it is a smooth model in whole metres. The decision is D-018: detected trees and filled trees are kept apart, and the fill density is tuning data that starts at 130 canopy trees per hectare, a figure with no source behind it.
- **Evidence:** run by the orchestrator on main. `PASS gate all (46.2s) - 287 tests, lint clean`. `ok   ground: forest_floor 87.8%, grass 4.7%, bare_soil 1.5%, rock 1.5%, gravel 1.0%, asphalt 1.8%, water_bed 1.8%`. `ok   trees: 47870 (15963 detected, 31907 filled), tallest 32.91 m`. `PASS validate hocking_hills - 28 checks, 27 passed, not gating: registration.canopy_ndvi (17.3s)`. Eleven new faults each turn a named check red. CI is green on the merge.
- **Seen:** the surface map beside the imagery, and the trees over the canopy. The lake is water, the car parks and roads are asphalt, the gorge walls are rock, the verges are grass. Detected trees sit on the crown tops and filled trees between them, with none on the road.
- **Not verified:** whether the masks are right. No labelled points exist, so nothing measures them yet. The fill density, the species mixes, and the engine reading these files.

### 4:00 PM, Nov 27  Lane 1c step 4 merged: the first two validation rungs, and "no result"

- **What happened:** `validate` gained rung V1, the terrain against a second elevation source the build never reads, and three more pairs for rung V2, how well layers from different sources line up. The report now has four outcomes for a check: pass, fail, no result, not run. Each rung has a short block that says what it compared, against what, and what it can and cannot claim.
- **Why it matters:** these are the first checks that ask whether the site matches the real place, not whether it was built right. And a check that could not measure now says so. Before this step a weak match printed as a fail, and 21 checks passed when their layer was missing.
- **Rung V1 on the real site:** 46 open cells. The reference is 0.90 m above the package, of which 0.70 m is the gap between the two vertical datums, so 0.19 m is left. RMSE 3.11 m. Four faults turn it red: heights 5 m up, feet read as metres, the geoid offset left out, the terrain moved 30 m. It is proven and does not gate. It catches gross errors only, and says so.
- **Rung V2 on the real site:** the mapped roads sit 1.6 m west of the imagery by a clear match, just over the 1.5-cell starting value. The canopy, the water and the streams give no result: their matches are too weak to trust. The earlier figure, the canopy 2 m south of the imagery, was one of those.
- **Evidence:** run by the orchestrator on main. `PASS gate all (53.0s) - 322 tests, lint clean`. `PASS validate hocking_hills - 35 checks, 31 passed, over their starting value (not gating): registration.roads_imagery, no result: registration.canopy_ndvi, registration.water_terrain, registration.streams_terrain (24.7s)`. A new gating check, `layers.complete`, fails a package with a layer missing, and its fault turns it red.
- **Not verified:** nothing from the ladder gates yet. The two V2 faults are shown to move the measures on synthetic fields, not through a whole package. Two measure-only checks still count as passed.

### 4:10 PM, Nov 27  Lane 0c merged: MCP tools of our own, proven in the engine

- **What happened:** the kit gained two verbs. `mcp` calls any tool in a running editor and gives a verdict line. `smoke` opens an editor if none is up, loads a level, calls the tools, compares with expected values and closes what it opened. The VerifyKit plugin, Python only, adds three read-only tools: a level summary, straight-down traces at a list of points, and a frame from a pose with the spread of its pixels.
- **Why it matters:** stage 2 has to prove a built level matches its package. These three tools are what that proof needs, and they are generic: no project name in them.
- **Evidence:** run by the orchestrator. `PASS gate all (64.8s) - 352 tests, lint clean` on main, with the kit's own 30 offline tests as a gate step. `PASS uekit smoke (32.0s) - resolution 127, 5/5 heights within 5 cm (worst 0.0 cm), frame south_overview 640x360 spread 45.9` on the level built with rendering. The true FAIL on the flat level: `FAIL uekit smoke (30.4s) - heights 1/5 within 5 cm, worst sw off by 1004.4 cm`, exit code 1. No Unreal process left after either. After the merge the owner's own project was opened through the kit: `PASS uekit mcp - list ok` with the VerifyKit toolset expected, then `PASS uekit editor - stopped`.
- **What the engine proved wrong:** all of the Unreal-side code was written without running it, and four things were off. A fresh editor refuses tools for about 7 seconds after its port answers. Killing the editor's process did not close it, so `editor --stop` now asks it to quit. Landscape bounds came back empty. A new probe level has no light, so a lit frame was black. All four are fixed. The plugin registered from the kit's folder on the first try.
- **Measured:** a warm tool call takes 1.0 to 1.4 s. 1,000 traces take 1.34 s in one call, 0.08 s of it in the engine. A smoke from a closed editor takes about 31 s.
- **Fab:** the library search still answers "Not signed in", so experiment x2 waits.
- **Not verified:** a level that is not World Partition, very large trace lists, and why a call takes a second when the engine needs a tenth of it.

### 5:00 PM, Nov 27  The report page merged, and a go for the terrain level

- **What happened:** the owner said to merge the report page and to go on the real terrain in a level (D-019). `report` is now the fourth verb on main.
- **Why it matters:** one page shows a whole site package: every layer over every other, each validation rung in plain words with what it can and cannot claim, the checks with four outcomes, and the sources. It is how a site is judged before anything is built in the engine.
- **Evidence:** run by the orchestrator on main. `PASS gate all (72.0s) - 369 tests, lint clean`. `ok   report: 8.3 s`. The instructions given to the owner were tried first: with one row removed from the tree file, `FAIL validate hocking_hills - failed: files.hashes, unreal.build_matches, unreal.trees_csv`, exit code 1, and after `process` again, `PASS`. From the main checkout, `PASS uekit smoke (34.6s) - 5/5 heights within 5 cm` on the test landscape and `FAIL uekit smoke (34.4s) - heights 1/5 within 5 cm, worst sw off by 1004.4 cm` on the flat one.
- **Not verified:** the page in a live browser by the orchestrator. Zoom, drag and the sliders were only seen in still screenshots.

### 5:30 PM, Nov 27  Experiment x2 ran: assets through Fab, and a ready PVE oak

- **What happened:** the owner signed in to Fab, and an agent searched the owner's library, installed a rock, a ground asset and a tree through the editor's Fab tools, inspected them and closed the editor. No click was needed, and the sign-in held across an editor restart.
- **Why it matters:** the asset workflow the owner chose (D-008) works unattended. And the tree it found is a Megaplants oak: a Procedural Vegetation asset with wind settings and four skeletal trees of about 17 m. That is the owner's first choice for trees (D-016), already grown, so the trees and wind experiment can start from it.
- **The gap:** the two Megascans scans import into the editor's memory and were gone when it closed. The run was told to save nothing in the owner's project. A save step is the owner's call.
- **Also learned:** a scan installs in two calls, the second naming a file size. A Megaplants pack lands outside the Fab folder. The ground pick was a 3D patch of leaves, not a tiling surface, so the landscape still needs its surfaces. The library is small: 24 materials and a few dozen models.
- **Evidence:** the builder's verdict lines and raw replies under `.runs/x2-fab/` on the dev PC. Checked by the orchestrator afterwards: no Unreal process left, 200 MB of oak pack on disk and ignored by git, and one tracked config file the editor had rewritten, restored. The table is in [[x2 fab assets]].
- **Not verified:** how the assets look (no frame taken), the trees' triangle counts, and why the run's first editor exited between two calls.

### 6:20 PM, Nov 27  The owner's direction after the first terrain level

- **What happened:** the owner saw the first level, noticed it opens under the ground, and set three things down (D-020 to D-022). Things stay physically accurate and metric. Map data sets bounds and is never projected onto the geometry. And a closer layer, from low drone and car imagery, is wanted next, because a height map alone may not be good enough. The asset step may save what it imports, and the PVE trees and wind experiment has its go.
- **Why it matters:** two of these are now hard rules. The third moves the scan layer up from "its own decision, later" to the next thing to understand, while the current build carries on.
- **What changed at once:** the build step gets a start above the ground and a saved view over the site. The rules are in the project's instructions and in [[Architecture]]. A research pass on the closer layer started, with an approaches note to follow.
- **Not verified:** nothing in this entry is a result. The terrain lane's own checks and frames are still to be rerun by the orchestrator before it merges.

### 7:40 PM, Nov 27  Lane 2a built on its branch: the real terrain in a level

- **What happened:** one command builds the Hocking Hills terrain from the package in a level: 2017 x 2017 vertices, seven paint layers, a sun, a start above the ground, and a plain material that shows each paint layer in its colour. A second process reads the level back at 100 height checkpoints and 20 weight checkpoints that the package itself carries.
- **Why it matters:** it is the first real-size landscape, and the first level built from a package. The engine step works nothing out: every number comes from the build file.
- **Evidence:** rerun by the orchestrator on the branch. `PASS gate all (72.4s) - 384 tests, lint clean`. `PASS s2sue check (41.6s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`. The builder's true FAILs: a Z scale 10% high gives `FAIL ... worst low 536.78 cm`, and a start left at the origin gives `FAIL ... no ground under the player start`.
- **From the owner on the way:** the level opened with its view under the ground. It keeps real heights, so its origin is far below the terrain. The build file now carries a start, and the build step places it 2 m above the ground. A level's saved editor view cannot be set by script in 5.9, so a helper moves an open editor's view to a named pose.
- **Seen:** four frames and one in the collision view. The lake frame is the clearest. The sunlit slopes are washed out and the sky is black: there is no sky and no exposure work yet.
- **Measured:** 70 s to build warm, 316 s on a cold shader cache, 41 s to check, 37 MB on disk.
- **Not merged:** it waits for the owner's look at the frames. Not verified: a play session, the level in the owner's own project, and the helper on an editor the owner opened.
- **A handoff is on the [[Board]]:** this session ran too long, and the next block starts fresh.

### 5:50 PM, Nov 27  Lane 2a merged, and the level built in the owner's project

- **What happened:** the terrain lane went onto main in order, seven commits, head `e6ecbee`, after the owner's OK (D-023). The level was then built, read back and photographed in the owner's own project. Experiment x4, PVE trees and wind, was started on its own branch (D-021).
- **Why it matters:** the first real level is no longer a branch's copy. One command on main builds it where the owner works, and the package on disk passes main's checks again.
- **Evidence:** run by the orchestrator. `PASS gate all (79.9s) - 384 tests, lint clean` on the merged head. `PASS validate hocking_hills - 36 checks, 32 passed`. `PASS s2sue build (76.1s)`, then `PASS s2sue check (45.1s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`, then `PASS s2sue frames (104.6s) - 6 frames`. The lines are in [[2a terrain level]].
- **Housekeeping:** the Board's list of known things moved to its own note, [[Known]], because the Board had grown past what every session should read.
- **Not verified:** a play session, and the view helper on an editor a person opened.
- **A note on times:** this entry's time is the dev PC's clock. The entry above carries a later time than the clock showed when this one was written.

### 7:41 PM, Nov 27  Experiment x4 ran, a research pass on dense samples, and two notes from the owner

- **What happened:** experiment x4, PVE trees and wind, ran for about 105 minutes on its own branch and stopped with four of its six answers. A read-only research pass looked at how Epic's sample projects build a dense world, on the owner's note (D-024). The owner also noted that shaders compile again on every launch (D-025). The scope of the second asset pass was written.
- **Why it matters:** the route for trees is half proven. A script places all 47,870 oaks as skinned instances, exports a tree that survives a restart, and sets its height. What decides between swaying trees and static ones, the cost on the 8 GB card, is still not measured.
- **Evidence:**
  - x4, gated by the orchestrator on the branch's code: `PASS gate all (138.3s) - 384 tests, lint clean`. The builder's lines: `PASS x4 place - 10000 read back 10000 (0.5 MB), 47870 read back 47870 (2.3 MB)`, `PASS x4 export check` after a restart, and `FAIL x4 wind - 16 px blocks, wind on: mean diff 2.972, changed 25.22%; wind off: mean diff 2.262, changed 18.17%`.
  - The orchestrator looked at the frames: full crowns, leaning with the wind on and upright with it off. On the frames left on disk, wind on against wind off differs by 6.28 to 7.43 per block, against 5.05 inside wind on and 3.15 inside wind off. A hint, not the proof asked for.
  - The frame cost came back flat at every count, with 7 instances in the GPU scene: the kit's detached editor did not draw the level.
  - The cache: 535 writes refused with "Insufficient Storage (507)" in two of x4's logs.
- **Found on the way:** the trees need the Nanite foliage project setting. A saved export rewrote two foliage meshes inside the pack copy. The pre-push hook blocked every push from a worktree and now finds its term list from one. A private term in the x4 note, the video card's model, was taken out before the branch's first push.
- **Research:** [[PCG in Dense Sample Projects]]. The old City Sample is not PCG. The newer City Sample PCG level is, with a forest step and Megaplants trees, and its graphs are unread because the sample is not on the dev PC.
- **Not verified:** everything in Unreal was run by the builder only. The owner's editor was open when it reported, so the orchestrator reran nothing there. The second asset pass has not started for the same reason.

### 7:51 PM, Nov 27  Room on the system drive

- **What happened:** on the owner's pick (D-026), the orchestrator cleared things that rebuild themselves from the system drive: old temporary files, two package download caches, crash dumps and a code index cache.
- **Why it matters:** the engine's shader cache and the page file live on that drive. With it full, every editor start compiled shaders again and one editor died (D-025).
- **Evidence:** free room read before and after: about 8 GB, then about 26 GB.
- **Found on the way:** the Electric Dreams sample is on the dev PC, 54 GB in the launcher's download cache. The research note that said otherwise is corrected.
- **Not verified:** that launches now keep their shaders. Nothing in Unreal was run: the owner's editor was open.

### 7:57 PM, Nov 27  The x4 scripts are on main, with the switch off

- **What happened:** the owner asked for things to be merged into main (D-027). The experiment's scripts went on. The two experimental plugin entries stayed on the branch.
- **Why it matters:** main holds everything that was built, and the owner's project still loads no experimental plugin.
- **Evidence:** the gate on main at `a293bae`, the commit that brought the scripts in: `PASS gate all (103.0s) - 384 tests, lint clean`.
- **Not verified:** the terrain build and its check with the plugins on. That run needs the Unreal slot, which the owner's editor held.

### 8:45 PM, Nov 27  Plugins on, after a full drive

- **What happened:** the owner said "plugins on" (D-028). The two x4 plugins and the Nanite foliage setting went on in the project, and were pushed after the terrain build and its check passed with them on.
- **Why it matters:** the tree scripts on main can run in the owner's project, and the terrain level is proven not to change with the plugins loaded.
- **Evidence:** `PASS uekit run (28.7s) - plugins loaded, r.Nanite.Foliage 1, foliage supported True`. `PASS s2sue build (61.0s)`. `PASS s2sue check (39.5s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`. `PASS gate all (69.4s) - 384 tests, lint clean` on `cf136fd`.
- **What went wrong first:** three Unreal runs failed before those. The data drive had run out of real room while Windows still showed free space, so writes failed: one run lost its result file, one build saved a truncated level, and the next two starts crashed in the asset scanner. The owner freed room, the generated level and the scanner's cache were deleted, and the rebuild passed with no write error in its log.
- **A side effect:** the editor's per-project settings file in `ue/Saved` was emptied by a failed write. The editor makes it again with defaults.
- **Not verified:** frames of the level with the plugins on, and the tree scripts in the owner's project. Only the terrain build and its read-back were rerun.

### 9:24 PM, Nov 27  The second asset pass: saved scans stay, and four ground layers have no surface yet

- **What happened:** experiment x2b ran in the owner's project in about 14 minutes. It read the owner's whole Fab library, installed the two scans again and saved them, restarted the editor, and framed three library surfaces.
- **Why it matters:** the asset workflow is whole: search, install, save, restart, and the asset is there. And the ground material now has a real list to start from, with its gaps named.
- **Evidence:** from the builder's result file, with `git status` clean and no Unreal process left, both checked by the orchestrator. Both scans load after a restart with mesh, material and three textures. The library holds 1,698 listings and 53 materials. Three paint layers have a library surface, and forest floor, grass, asphalt and water bed are gaps with free public candidates listed.
- **Seen:** the orchestrator looked at two of the three frames. The gravel is desert red and the rock reads as sand. None fits an Ohio forest as it is.
- **Also today:** the owner looked at the x4 trees and found them good and too alike, so a tree variety experiment is queued (D-029).
- **Not verified:** any surface on a real landscape, and the free candidates, which are not in the library yet.

### 9:54 PM, Nov 27  Ground surfaces from the whole Megascans catalog

- **What happened:** the owner pushed back on the library-only surface search (D-030), and was right. The pass x2c searched the whole free Megascans catalog, installed 20 surfaces and framed each at its real scan size. The owner also asked for depth in the ground material and for ground scatter (D-031), and the scatter pass x2d was started.
- **Why it matters:** six of the seven paint layers now have a surface that fits an Ohio forest park, where the library-only pass had three poor ones and four gaps.
- **Evidence:** the builder's result file and sheets in `.runs/x2c/`, with `git status` clean and no Unreal process left, both checked by the orchestrator. Over a hundred free candidates per layer. All 20 installs came straight from marketplace search results, with nothing added to the owner's library.
- **Seen:** the orchestrator looked at three of the seven sheets. The oak leaf litter and the grey gravel fit. None of four rock surfaces reads as rock on a flat plane.
- **What went wrong first:** the orchestrator's own brief for x2b limited the search to the library and told the owner to add surfaces by hand. The Fab tool's description says free listings install directly.
- **Not verified:** any surface on the real landscape, and the rock layer at all.

### 10:13 PM, Nov 27  Ground scatter from Megascans, and a handoff

- **What happened:** the pass x2d installed 21 Megascans scatter assets in seven groups and framed them on the picked surfaces. The owner asked for the scatter to be built on what the Electric Dreams sample does, fed from the real site, with a few parameters to turn (D-032). The session ends with a handoff on the [[Board]].
- **Why it matters:** the first site now has its trees, its ground surfaces and its scatter assets on disk, all free and all placed or installed by script. What is left is the part that puts them on the real landscape.
- **Evidence:** the builder's result file and frames in `.runs/x2d/`, with `git status` clean and no Unreal process left, both checked by the orchestrator. Every install was free under both license tiers.
- **Seen:** the orchestrator looked at the two dressed patches. The forest floor patch reads as a woodland floor. The grass patch does not yet: too few tufts, clover that renders black, and a ground surface that repeats.
- **Not verified:** any asset with the engine's foliage or grass systems, on the real landscape, or after a restart.

### 11:40 PM, Nov 27  The Electric Dreams graphs, read in 5.9

- **What happened:** experiment x10 loaded the sample's 163 PCG assets in engine 5.9 through a scratch project and dumped them to JSON: 18 graphs, none failed. A second pass traced the forest, ground and ditch graphs edge by edge and corrected the note. It is merged. The kit takes `--project` for a second project. An approaches note for the scatter step waits for the owner ([[Scatter Step - Approaches]]). Lane 2b, the ground material, is running.
- **Why it matters:** the scatter step now has a real structure to copy. The sample's forest floor is not sampled: clusters are copied onto tree points and thinned by one knob. Its parameters are variables on an actor, its bounds are hand-drawn splines, and its output is stored, not made at runtime.
- **Evidence:** on main after the merge, `PASS gate all (81.7s) - 388 tests, lint clean`. The walker's fixture: a 3 node graph dumped back exactly, and a missing asset failed the run. The dump is in `.runs/x10/` on the dev PC. Two instance counts in the note were read again from the dump by the orchestrator and match.
- **What went wrong:**
  - The first note labelled its samplers by guess. The trace showed the "ground clutter" sampler is the tree sampler, with its density overridden from the actor. A note built on a dump still needs its claims traced.
  - The editor made three empty folders in the sample through the junction. The lane counted files and bytes, so it did not see them. The orchestrator removed them, and the count now includes folders.
  - The builder left two empty files at the top of the main checkout. Removed.
- **Not verified:** a generation. The live forest actor's values, the cluster tables and the insides of the assemblies are not in the dump.

### 1:20 AM, Nov 28  The ground material is on the landscape

- **What happened:** lane 2b put six Megascans surfaces on the real landscape, each at its real scan size, blended by the paint weights and by each surface's height map. The package now names the surface per paint layer, and the build fails with the listing's link when one is not installed. The owner looked at the frames and it is merged (D-034). Rock b is the rock pick.
- **Why it matters:** the level no longer shows debug colours. The ground reads as leaf litter, grass, mud, gravel and asphalt up close, and the measured heights and paint weights did not move.
- **Evidence:** on main after the merge, `PASS gate all (157.1s) - 407 tests, lint clean`. On the branch, run by the orchestrator: `PASS s2sue check (53.0s) - material M_s2s_ground compiled clean, 6/6 surfaces read their 4 textures, 24 textures on 0 own samplers, ... 100/100 heights within 2 steps, 140 weights within 2 of 255`. Two true fails by the builder: a scan id that is not installed, and the preview material in place of the ground material. 47 frames in `.wt/2b/.runs/2b/frames/`.
- **Found on the way:**
  - The 2K size of a surface has no height map. The 4K size does, so the six picks and four rock candidates were installed again at 4K, 1.10 GB.
  - Displaced geometry on a Nanite landscape works behind its switch. Displacement runs in the landscape's own space, so its size has to be divided by the Z scale: the first try gave 1 m spikes. At 4 cm the gravel shows real stones. It costs 393 s to build against 68 s, and 222 MB on disk against 39 MB.
  - The frame capture ignores exposure, so shadows have no fill light. That is a change for the kit.
- **Seen by the owner:** good and solid for now. The edge between grass and leaves is harsh, tiled surfaces repeat, and the gorge's geometry does not look great. Three follow-ups are queued on the [[Board]].
- **In the owner's project, the same night:** rock b went into the table and merged (`PASS gate all (77.7s) - 408 tests, lint clean`). The 4K surfaces were copied in, `process` rewrote the real package's build file only, and the level was rebuilt: `PASS s2sue build (90.3s)` and `PASS s2sue check (47.4s)` with 7 of 7 surfaces and the same heights and weights. 15 frames in `.runs/2b-owner/frames/`.
- **Not verified:** peak video memory, the look under real light, and a play session.

### 3:10 AM, Nov 28  Lane 2c, first round: the capture can show light, the shade is still black

- **What happened:** the two lanes with a go (D-035) got their lane notes, [[2c lighting]] and [[2d scatter]], and lane 2c's builder ran first. The kit now captures frames through named routes, one file each. The new route keeps a view state, so it shows Lumen's bounce and holds a manual exposure. A new build step, `step_light`, lights the level from one named preset: a 110 000 lux sun, a real-time sky light, height fog and a fixed exposure. The plain sun stays as the fallback module.
- **Why it matters:** every later judgement of the look goes through this capture. Before it, a frame went white at any real exposure.
- **Evidence:** run by the orchestrator on the branch's committed head `e21a6f8`: `PASS gate all (139.6s) - 423 tests, 8 skipped, lint clean`, exit 0 (the worktree has no flight data, so 8 skip). By the builder: three fixture proofs, each with a true FAIL (exposure held, 3.14x between EV100 13 and 15. Bounce shown. Settled at 64 renders), and `PASS s2sue check (65.6s)` with the light line and lane 2b's heights and weights. Peak video memory 5.1 GB of 8.
- **Not yet:** shade is near black in the frames. The orchestrator looked at six of them: `rock_wall` and `eye_asphalt` read well in sun, `terrain_gorge` is close to the frame from before, and two thirds of `eye_grass` is pure black. The sky light's real-time capture is skipped for scene captures, and the kit's editor draws no main view, so nothing refreshes it. A fix round is running.
- **Also said by the owner:** everything built stays modular and open to change (both lane notes now name what is swappable), and the speed of the Unreal runs counts (D-036).
- **Speed:** the new capture adds about 1.4 s per pose: a 16-pose frames run took 170 s against 147.5 s.
- **Not verified:** the light in a real view or a play session, clouds in a capture, and anything in the owner's project. Nothing is merged.


### 5:50 PM, Nov 28  Lane 2c, fix round: the shade gets the sky's fill

- **What happened:** the fix round found that a scene capture sees about 1/133 of the sky light a main view sees, and the cause is not found. So the kit gained a new capture route, `main_view`, that pilots a camera in the editor's level viewport and takes the engine's high-res screenshot. It is now the default for frames. The old routes stay by name. A sky fixture proves the fill, and the exposure moved to EV100 12.5.
- **Evidence:** run by the orchestrator on the branch's head `b4869ed`: `PASS gate all (80.1s) - 433 tests, 8 skipped, lint clean`, exit 0. By the builder: four fixture proofs, each with a true FAIL (fill 1/8.6 against 1/106 on the old route), `PASS s2sue check (60.6s)` with lane 2b's heights and weights, and 16 frames. The orchestrator looked at `eye_grass` and `terrain_gorge`: the grass in shade is dark green and the gorge walls sit in blue fill.
- **Not yet:** `gorge_floor`, a 9 m slot with 21 to 25 m walls, is still too dark to judge rock. Frames take 223 s for 16 against 170 s.
- **Not verified:** the route with the editor window hidden, hardware ray tracing through it, a play session, and the settle count for this route. Nothing is merged. It waits for the owner's eyes.
- **Next:** lane 2d's pipeline half went to a builder in `.wt/2d`. Its Unreal half waits for the slot, which an editor opened at 13:28 holds.

### 6:30 PM, Nov 28  Lane 2d, the pipeline half: the package names the scatter

- **What happened:** the half of the scatter lane with no Unreal in it was built on branch `scatter`, while an editor held the Unreal slot. A table of 13 classes (ferns, branches, leaf piles, stones, boulders, rubble, reeds and two grasses), each with its scan, layers, branch and numbers, goes into `build.json` 0.5.0. The manifest records source, date and license per class, which moved `site.json` to 0.6.0. A new check, `unreal.scatter`, holds the table to the paint layers. A script picks the 256 m patch, and a judge outside the engine will hold the engine's instances to the masks on four rules.
- **Evidence:** run by the orchestrator on `80fe43c`: `PASS gate all (73.3s) - 462 tests, 8 skipped, lint clean`, exit 0, and `ok unreal.scatter [gating]: 0 problems 13 scatter classes on 7 paint layers, 4 branches` on the real package. The true FAIL is the fault `scatter_on_wrong_layer`. The judge has a true PASS and a true FAIL per rule.
- **The patch:** 4 m from the car parks pose, 6 of 7 layers at 1% or more, 381 trees, about 18,250 stored instances at the starting densities. The water bed is 0.0% of it.
- **Not verified:** anything in Unreal. The densities, scales and slope limits are starting guesses. The judge samples weights bilinearly, and the engine may differ at layer edges.

### 7:30 PM, Nov 28  Lane 2d, the Unreal half: our scatter graph runs on the patch

- **What happened:** the scatter step builds our own PCG graph by script, 122 nodes for 11 classes, one file per branch and per input, and a separate editor run generates it, because a commandlet does not tick a graph. It places 16,965 instances on the 256 m patch by the car parks: ferns, branches, leaf piles and stones on the forest floor, rubble along the asphalt, a few rocks. The level is left built with the scatter on, for the owner to fly.
- **Evidence:** run by the orchestrator on `69e88ba`: `PASS gate all (74.7s) - 472 tests, 8 skipped, lint clean`, exit 0. The orchestrator looked at `scatter_eye_forest_floor__scatter`: plants on the leaf litter, none on the gravel strip. By the builder: four fixture proofs and a true FAIL, the scatter line with a true PASS and a true FAIL, `ClutterDensity` from 1.0 to 0.1 taking the ferns from 3,213 to 337 with every other class unchanged, and the `rocks` branch dropped with every other count unchanged. The read-back is unchanged. Peak video memory 5.2 GB of 8.
- **Found:** the landscape's merged paint weights differ from the package's masks at 412 vertices, where two columns swap. The stored edit layer matches. The 20-point read-back misses it, and it fails the scatter line on the level as left: pebbles at 98.9% against 99%.
- **Speed:** a full build goes from 68 s to 95 to 105 s. A scatter-only rerun takes 51 to 54 s, of which 30 s is the editor run.
- **Not verified:** a knob turned by hand on the actor, the grass in a frame, the frame cost in a play session, and why the merge swaps columns.

### 8:05 PM, Nov 28  The scatter opens in the editor, and loop mode

- **What happened:** the owner flew the scatter level in Play, found it does not load in the editor without Play, and found it a little artificial. The levels are World Partition: a fresh editor loads one landscape actor and nothing else, and Force Load on the scatter did not bring the ground under it. The level now has a location volume over the patch, `S2S_Scatter_Area`, and a camera at eye height among the trees, `S2S_View_Scatter`, that is always loaded. Load on the area, then Pilot on the camera. The owner then set loop mode and lets the orchestrator merge on its own proof (D-037).
- **Evidence:** run by the orchestrator on `5833287`: `PASS gate all (77.1s) - 475 tests, 8 skipped, lint clean`, exit 0. By the builder, in a fresh editor: 1 landscape actor and no scatter before Load, 5 landscape actors and 16,965 instances after. The orchestrator looked at the frame from the pilot camera: ferns, branches and stones on the ground.
- **Not verified:** the two clicks by hand in the editor's interface. They were done by script.
- **Next:** a builder is fixing the merged paint weights on `scatter`. Then 2c and 2d merge.

### 8:59 PM, Nov 28  The weights fix, and 2c and 2d merged

- **What happened:** the landscape's merged paint weights were wrong at 300 vertices because of the engine's weightmap merge on this PC's GPU, not our import. Every final weightmap is packed in a transient render graph texture, and in tiles holding only two values its texels got shuffled. Turning off the transient allocator (`r.RDG.TransientAllocator 0`) for the build removes it. The read-back now holds every vertex of every layer to the masks. Then lanes 2c and 2d merged to main on the orchestrator's own proof (D-037), and the level was rebuilt in the owner's project.
- **Evidence:** run by the orchestrator. On the branch: `PASS gate all (73.3s) - 480 tests`, and `PASS s2sue check (53.9s)` with the scatter line and `PASS full weights: 4068289 vertices x 7 layers within 2 of 255 (worst 0)`. On main at `c0a3ee1`: `PASS gate all (73.1s) - 488 tests, lint clean`, nothing skipped. In the owner's project, two builds from main: `PASS s2sue build (97.2s)`, then `PASS s2sue check (53.6s)` with `repeat ok` and the full weights line. The builder's true FAIL: the old import gave `FAIL full weights: 300 of 4068289 vertices`.
- **Found on the way:** the gate on main went red after the merge, because a test read main's real package before it was processed with a scatter block. The test now skips an older package, and the package was processed again, so it runs.
- **Not verified:** the cause by a GPU capture, any other GPU, and a paint stroke by hand in the owner's editor, which does not have the setting. That is a call for the owner.

### 10:12 PM, Nov 28  Three yeses, and the merge setting in the project's config

- **What happened:** the owner said yes to trees next, to grass on by default with more Fab assets, and to the merge setting in the project's config (D-038). The setting is in `ue/Config/DefaultEngine.ini` under `[SystemSettingsEditor]`, which only the editor reads, so a paint stroke by hand merges the way the build does and a packaged game is unchanged.
- **Evidence:** run by the orchestrator. The new `test_merge_config` failed before the line went in (`['r.RDG.TransientAllocator=0']` missing) and passed five times after. Gate on the commit below.
- **Not verified:** that a fresh editor reads 0 from the file, a paint stroke by hand, and the video memory cost. The owner's editor was open, so no Unreal run.

### 10:37 PM, Nov 28  Lane 2e: the pipeline half of the trees

- **What happened:** lane 2e's note was written and its pipeline half built on branch `trees`. Python now picks each tree's oak variant, yaw, scale and base height and writes them into `trees.csv` as four new columns. `build.json` is 0.6.0 with the tree assets and bounds, and `site.json` 0.7.0 records the oak pack's source, date and license. A package check `unreal.trees`, a fault and a five-rule judge come with it ([[2e trees]]).
- **Why it matters:** the Unreal step for trees can now only place. What goes where stays in Python (the project's first rule).
- **Evidence:** the orchestrator's gate on `baae443`: `PASS gate all (80.7s) - 523 tests, lint clean`. On the real package: `ok unreal.trees [gating]: 0 problems 47870 trees on 4 variants`. The old eight columns of `trees.csv` are byte-identical, checked by hash. Variants: A 36,819, B 6,366, C 2,853, D 1,832. 25.5% of trees are scaled past 1.25, up to 1.85.
- **Not verified:** anything in Unreal. The owner's editor was open, so the Unreal half and the editor setting proof wait.

### 12:35 AM, Nov 29  Lane 2e: 47,870 oaks on the real terrain

- **What happened:** the tree step places every tree in the package as a skinned instance, in 256 m tiles that load with World Partition. The whole site is the default. The scale band went to 0.75 to 1.6 on the owner's word (D-039), giving oak A 44%, B 33%, C 18%, D 5%. A fresh editor reads the merge setting as 0, so D-038's proof is done. Tree bases now follow the landscape's own triangles, which the engine trace matched to 0.11 cm, after bilinear ground missed by up to 35 cm on cliffs.
- **Evidence:** the orchestrator's runs on `971a1dc`: `PASS gate all (79.6s) - 531 tests, lint clean`, and `PASS s2sue check (62.9s) - PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok`, with the scatter at 16,968 and heights and weights as in 2d. Peak video memory 6,111 MiB in the frames. A full build 99 s before, 102 s after. The check 56 s before, 62 s after. The level 42.6 MB before, 45.5 MB after.
- **Seen in the frames:** the trees follow the canopy and the gorge, none on the car parks. From 300 m the forest reads thin: narrow crowns with ground between them, where the real canopy is near closed. That is evidence for the crown rule (N4 in [[Nature Rules - Approaches]]).
- **Not verified:** the owner's project, the cost in a play session, wind, and the scaled oaks up close.

### 1:10 AM, Nov 29  Lane 2e merged and built in the owner's project

- **What happened:** the owner flew lane 2e's level and said merge. `trees` merged to main at `d02b493`, the package was re-processed at 0.6.0 on main (byte-identical to the lane's), and the level was rebuilt in the owner's project. The owner's direction since (D-040): free Quixel assets only, a paid plugin in view, prior art studied, and research running beside the builds. Two research passes started.
- **Evidence:** `PASS gate all (78.9s) - 531 tests, lint clean` on main. In the owner's project: `PASS s2sue build (106.4s)` and `PASS s2sue check (62.5s) - PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 16968 ...`, heights and weights as before. No file in the oak pack changed.

### Nov 29  Research: Nanite displacement and tessellation (D-042)

- **What happened:** a research pass read the 5.9 source, Epic's page and two forum threads ([[Nanite Displacement and Tessellation]]). Displacement runs in the landscape's local space with no world-space option, which is the measured 4 times on the gorge walls. Recipe: fade on, a slope mask, gravel at 4 cm, every surface with no real height map at 0, `r.Nanite.DicingRate` 3 on the 8 GB card.
- **Evidence:** read only. The orchestrator checked two claims in the engine source: `NANITE_TESSELLATION_NORMALIZE` is hard-set to 0 (`NaniteTessellation.ush:8`), and no C++ file defines `r.Nanite.AllowTessellation`.
- **Not verified:** nothing run. The cost on the 8 GB card, whether the material can read the normal at the displacement stage, and whether a depth capture sees the relief.

### Nov 29  Lanes g1 and n1 merged

- **What happened:** g1, the world anchor: a request may name one, and sites that share it share one frame and vertex lattice ([[g1 world anchor]]). Placing two site frames by offset alone left a 0.36 m seam at the corners. site.json is 0.8.0. n1, nature rules N1 and N5: on the real site 684 trunks moved to stable ground (379 detected ones lean, median 5.2 degrees, largest 11.3), 69 stayed, 373 filled trees were dropped ([[n1 nature cliffs]]). build.json is 0.7.0 with trunk and lean columns.
- **Evidence:** the orchestrator's runs. g1's head `d59ccb1`: `PASS gate all (146.7s) - 538 tests, 8 skipped, lint clean`, plus two held-back checks on the golden fixture: an anchor at its own centre gives the same layers, masks and trees file for file, and an anchor 3.6 km away builds offline, validates, sits on the lattice and reads heights at shared points to a 0.3 cm median. n1 merged with main at `c868bd3`: `PASS gate all (127.3s) - 549 tests, 8 skipped, lint clean`, and against main's real-site table all 15,963 detected crown tops and heights are unchanged, only filled trees dropped, no move past its crown radius, leans match atan(move / height) to 0.0002 degrees. Main after both: `PASS gate all (127.7s) - 557 tests, lint clean`.
- **Not verified:** an anchored real site, the Unreal side of either lane, a frame of a leaning tree.

### Nov 29  Lane r1 merged

- **What happened:** the class to layer and layer to asset tables (surfaces, road classes, car parks, water, the ground material per layer, the scatter rows) live in `pipeline/src/site2sim/rules/land_use.json`, checked by its own schema ([[r1 land use rules]]). A request's optional `rules` key points at a copy, which goes into the package, and validate judges the package by it. site.json is 0.9.0.
- **Evidence:** the orchestrator's runs. r1 merged with main: `PASS gate all (103.9s) - 559 tests, 10 skipped, lint clean`. The real site rebuilt with main's code and with r1's: 39 files, one differs, site.json, and only in the version string. Main after the merge: `PASS gate all (94.8s) - 569 tests, lint clean`. The builder's run of the real site with four road classes doubled validates.
- **Not verified:** the Unreal step on a package built from a custom rule file.

### Nov 29  Research: NWIRO as prior art

- **What happened:** a research pass on NWIRO, an AI agent plugin for the Unreal editor on Fab ([[NWIRO Prior Art]]). Its landscape tool builds a Landscape from "real elevation at true 1:1" but names no source, resolution or accuracy. Its trees are scattered from the user's own meshes by prompt words. It shows no checks. Three small ideas to take are on the [[Board]].
- **Evidence:** read only, from the vendor's site, docs, changelog and Fab listings through a summarising fetch. Every claim is the vendor's.
- **Not verified:** their elevation provider and resolution, how their photo to terrain works, and the Fab license text.

### Nov 29  Lane v1: oaks grown with PVE

- **What happened:** x4's seed did nothing because the oak pack's graph exports stored growth data, and its Grower feeds no export. With the Grower wired in, `unreal.ToolsetLibrary.set_object_properties` sets seed, height and girth ([[v1 pve variety]]). 8 oaks grown, 8.3 to 20.8 m, trunks 3.8 to 88 cm, in `/Game/Sites/_grown/variety` beside 8 pack oaks. Heights stop at 20.8 m at 50 growth cycles.
- **Evidence:** the builder's runs in `.wt/v1`: `PASS v1 grow proof - seed differs True ...`, `PASS v1 grow grow - 8 trees, height 8.25 to 20.82 m, trunk 3.8 to 88.1 cm`, `PASS v1 level check - read back {'grown': 8, 'pack': 8}`, `PASS v1 pack verify - all hashes match`. Peak video memory 6,828 MiB.
- **Not verified:** the silhouette counts and row frames (a capture blocked on a shader compile), a reload after a restart, trees over 21 m, the owner's flight.

### Nov 29  Every free Quixel tree, and a judge for tree form (D-045)

- **What happened:** the Fab catalogue was read through the editor's Fab tool. Quixel Megaplants has 44 free listings, and Megascans has 4 older tree packs built for 5.6. 33 of the 48 are installed, all into ignored folders, with the oak pack unchanged. Two research notes: [[PVE Growth Data]] and [[Tree Form Rules]]. The engine's sample tree files record the settings Quixel grew them with: gravity 2.5 to 4.3, against the Grower's default of 9.8. Lane tf built an offline judge for rules T1 to T8 and its first bands from 12 sample trees ([[tf tree form]]).
- **Evidence:** run by the orchestrator: `Fab workflow completed` log lines for each install, 515 pack files hashed before and matched after the first three. The gravity values were read from each sample file's `globalAttributes`. On `tree-form` at `cee7a3a`: `PASS gate lint (0.6s) - lint clean` and `PASS gate ue (4.8s) - 101 tests, 3 skipped`. The builder's full gate: `PASS gate all (187.3s) - 574 tests, 11 skipped, lint clean`.
- **Learned:** loading a Megaplants tree the first time builds its Nanite data, 60 to 145 s per mesh. A dump that loads every tree holds the editor for hours. The owner chose to let it finish, which also warms the cache for every tree.
- **Not verified:** the 15 installs still to run, the conifer band, bands from the tree dumps, and any grown oak judged.

### 6:53 AM, Nov 29  Research: PVE craft, and a cleanup pass

- **What happened:** two research passes on getting natural trees from PVE, one on published sources and one on the 5.9 source and the engine's sample files, written up as [[PVE Craft]]. Sag in the Grower goes with gravity cubed, so the default 9.8 bends about 20 times more than Quixel's 3.6. Quixel's settings per species are mapped to Grower fields, and Rotate Branches varies an authored tree without regrowing it. Lane v1 part 2 got two cases from it (D-046). The cleanup pass halved the Board: its traps moved into [[Known]] and [[How We Work]], the experiments table into [[Experiments]], and the Unreal queue after D-045 (2f, the blending pass, n1's Unreal half) is back on it. Five Unreal lessons went to the brain's inbox.
- **Evidence:** read only, nothing run in Unreal. The orchestrator checked four claims in the source and corrected one (the leaf cache is also built on load). The settings table comes from a read-only script over the 17 sample files.
- **Not verified:** any grown tree with these settings, Quixel's foliage weight scale, the shipped presets' values.

### 6:54 AM, Nov 29  Lane tf, part 2

- **What happened:** the species groups are an ordered list where the first match wins, with cypress and cedar as conifers and bamboo, dead trees and saplings in groups of their own. A source check compares each measure from bones and from growth files for the four species that have both. The baseline reran on 95 trees: broadleaf 18, conifer 8 (the two pines), sapling 4, shrub 23, plants 42 left out ([[tf tree form]]).
- **Evidence:** the builder's run on `tree-form` at `ecc5d39`: `PASS gate all (495.2s) - 580 tests, 11 skipped, lint clean`, the new test file 5 of 5.
- **Not verified:** whether bones and growth files can share a band. No hazel, aspen, beech or maple dump had landed yet.

### 7:51 AM, Nov 29  Lane n2 merged: species follow the landform

- **What happened:** a moisture index layer from the height map (Iverson's index, no soil term) and a second species picker that moves species inside each forest group by it, hemlock by gorge and off ridges, sycamore by streams ([[n2 nature species]]). Off by default (D-047). The builder's `lambda` 0.7 sorted oak almost entirely onto dry ground (71 / 13 / 1 percent by class). The orchestrator swept it on the real site and set 0.3, where the curve has the field's shape (1.30 / 0.96 / 0.74 of its mean, field 1.25 / 1.02 / 0.73).
- **Evidence:** run by the orchestrator. Branch head `9aa8c15`: `PASS gate all (238.2s) - 572 tests, 8 skipped, lint clean`. Real site with the rule on: `ok trees.species [measured]: 0.2638 rho`, counts per group equal, hemlock on ridges 0, `PASS validate hocking_hills - 42 checks, 38 passed`. Main after the merge at `01b55a1`: `PASS gate all (233.8s) - 580 tests, lint clean`. With the rule off the real site's tree files are byte-identical to main's (the builder's run).
- **Not verified:** stems against basal area, and the species optima, which are placeholders. Nothing shows on screen yet, since every species draws as the oak.

### 10:25 AM, Nov 29  Every Quixel tree in, and lane tf merged

- **What happened:** the skeleton dump ended at 09:01, after about 5 hours in one editor call. The last 15 installs ran, so all 48 listings are in: 216 skeletal trees in 39 Megaplants folders and 162 static meshes in the 4 older packs ([[Quixel Tree Library]]). The 71 trees the dump never reached were read from their `_Skeleton` assets alone in about 5 minutes, with no Nanite build. Lane tf's baseline reran on all of them. Spruce, cypress and cedar carry their limbs below horizontal, so conifers are split by habit, and lane tf merged.
- **Evidence:** run by the orchestrator. Fab's completed line for every install (two older packs past the script's 15 minute wait, then completed in the log). The skeleton route against the mesh route on four trees: two exact, two off only at shared points, largest measure change 0.04 degrees. Baseline: 233 trees read, 0 failed. `tree-form` at `815bce1`: `PASS gate all (89.0s) - 583 tests, 11 skipped, lint clean`. Main after the merge at `04866cd`: `PASS gate all (95.1s) - 604 tests, 1 skipped, lint clean`.
- **Learned:** the dump's single call grew the editor to 61 GB private memory, and a garbage collect freed none of it ([[Known]]). The kit's editor stop was refused by the permission check again, so the owner closes the editor.
- **Not verified:** heights with foliage, the presets' values, and any grown tree judged.

### 2:34 PM, Nov 29  Lane v1 part 2 stops at step 3

- **What happened:** main was merged into `pve-variety` so lane tf's judge sits in the worktree, and a builder ran part 2 (opus, high). It stopped by its stop clause before any export: two twig parts of the oak pack copy had changed. An editor start after part 1 restored them from autosave ([[Known]]). Its field read ran first. The oak's Grower runs at gravity 1.0, not 9.8, and all 312 of its fields equal the pack's preset, so the gravity lead is gone ([[PVE Craft]] corrected). The editor was warm in 32.8 s, so the shader cache holds now.
- **Evidence:** run by the orchestrator. Merge `a118f0d`: `PASS gate all (99.1s) - 607 tests, 11 skipped, lint clean`. Builder's `02ffe03`: `PASS gate all (86.4s) - 611 tests, 11 skipped, lint clean`. Main's pack copies of both twig files match the baseline hashes, the worktree's do not. Case P's dump: `PASS ... Tree_English_Oak_Forest_01_A: 14 measures inside their bands`, the same 1,154 points as the main checkout's dump.
- **Not verified:** cases G0 to GR, the diag level, and any frame. No frame route is proven in `.wt/v1` yet.

### 3:15 PM, Nov 29  Lane v1 part 2: the droop came from the radius

- **What happened:** with the pack restored (D-048), a fresh builder ran all 16 cases: P, part 1's eight oaks O1 to O8, and seven exports G0, Gz, GI, GH and GR1 to GR3, each dumped and the exports framed in `/Game/Sites/_grown/diag`. Lane tf's judge passes P, G0, Gz, the three GR trees and O4. O2 and O3 carry the upside-down limbs the owner saw. Part 1's oaks fail in step with the `IncrementalRadius` part 1 set from the trunk curve: thin limbs sag, thick ones go stubby, and the preset's 0.0033 sits in the passing gap ([[v1 pve variety]], part 2 review). The Grower at its preset is fine.
- **Evidence:** run by the orchestrator. `85649cb`: `PASS gate all (86.6s) - 615 tests, 11 skipped, lint clean`. `PASS v1 pack verify - all hashes match` after the run. Judge: `FAIL ... O2: T1 t1_down_o1=0.825 outside 0..0.205`, `PASS ... G0: 14 measures inside their bands`. 16 frames, every one past the blank check on the first try, looked at by the orchestrator.
- **Not verified:** that radius and not seed is the cause (one case at seed 7023 and radius 0.00138 would show it), O1 to O8 framed in this run, and the diag trees after a restart.

### 4:40 PM, Nov 29  Lane v1 part 3a: the radius proven, the crown too narrow

- **What happened:** the owner flew part 2's diag level: much better, and one tree (read as GI) a little strange. They asked for a look and a real-tree comparison beside the judge, then a merge (D-049). Research put stand-grown oaks at 0.32 to 0.40 crown width over height ([[Oak Crown Reference]]). Our oaks sit at 0.24 to 0.30 with foliage. Part 3a proved the radius cause: R1, seed 7023 at radius 0.00138, droops (0.834 of order 1 length down). R2, O2's seed at the preset radius, passes. Axil angles 50 and 65 do not widen the crown. The run stopped on video memory, which climbs with every export in one session.
- **Evidence:** run by the orchestrator. `272be14`: `PASS gate all (93.3s) - 622 tests, 11 skipped, lint clean`. Builder: `PASS v1 pack verify - all hashes match` after every export. One Bechtold row checked by hand (white oak at 25 cm: 6.4 m wide, 19.1 m tall, 0.33).
- **Not verified:** the phototropism cases and age probes, which run in the second sweep now.

### 5:30 PM, Nov 29  Lane v1 merged: wider crowns and a variety set

- **What happened:** the second sweep of part 3a found the knob: `Phototropism.Apical` 0.25 (the oak runs 0.45) gives a leafy crown width over height of 0.34, inside the real 0.32 to 0.40, and passes the judge. Shadow avoidance (`ApicalBias` 0.9) widens more but lays the limbs flat in tiers, and fails T1. Part 3b grew eight oaks at that setting (the four tallest at 0.15, from two probes) and the level `variety2` beside the pack oaks. All eight pass the judge. By eye against the reference photos, four read as young forest oaks and the two tallest are thin columns. Lane v1 merged.
- **Evidence:** run by the orchestrator. `ce012ba`: `PASS gate all (90.1s) - 623 tests, 11 skipped, lint clean`. Main after the merge at `fa78589`: `PASS gate all (97.0s) - 631 tests, 3 skipped, lint clean`. `PASS v1 pack verify - all hashes match`. Judge reruns match the builders'. Restarting the editor every three exports kept video memory under 6,100 MiB.
- **Not verified:** the owner's flight of `variety2`, the Scale step for the tall trees, and any grown tree in the site build.

### 6:05 PM, Nov 29  Lumen's cached lighting no longer clips the real sun

- **What happened:** the owner saw the editor warn that cached lighting in Lumen and the real-time sky capture would be clipped. The engine source says `r.EyeAdaptation.CachedLightingPreExposure` defaults to 4, which covers exposure up to 12, and lane 2c's sun runs at EV100 12.5. The owner said yes to 8 in the project config (D-050).
- **Evidence:** a probe in a fresh editor read 8, `LastSetBy: ProjectSetting`, on main (`PASS uekit run (26.3s)`), and 4 on `.wt/v1` before it took the line (`FAIL uekit run (22.1s)`). `PASS gate all (90.2s) - 631 tests, 3 skipped, lint clean`. `.wt/v1` was fast-forwarded to main.
- **Not verified:** that the warning is gone on screen. The probe was a scratch script and is not in the repo.

### 12:30 AM, Nov 30  Lane v1 part 4: the tall oaks through the Scale node

- **What happened:** the owner flew `variety2` and said it looks good. Part 4 regrew the four weak oaks. The export path's Scale node keeps the form, thickens the trunk and keeps the leaves at real size, so S3 and S4 (times 1.27 and 1.43 on V1's young form) got full crowns. At times 2 the crown went see-through, since the leaf count stays the same, so S7b and S8b grew from V5's 70-cycle form at times 1.21 and 1.36. A first run stopped on video memory while a game held 4.5 GB of the card ([[Known]]).
- **Evidence:** run by builders on sonnet, medium, and checked by the orchestrator. `327f825`: `PASS gate all (84.0s) - 633 tests, 11 skipped, lint clean`, pack verify PASS. Main after the merge at `9bf2682`: `PASS gate all (93.1s) - 641 tests, 3 skipped, lint clean`. Frames in `.wt/v1/.runs/v1/set3/`.
- **Not verified:** the owner's flight of `variety3`, a leaf size in metres (the leaf check reads part scales), and bands for leaf density and the limbs under 45 degrees.

### 12:30 AM, Nov 30  The site package re-processed with n1, g1 and r1

- **What happened:** step 1 of D-052. The owner's package predated the cliff rules, the world anchor and the rule file, so it was processed again from the raw windows on disk. Only the tree table changed: 373 trees dropped by the cliff rules (47,870 to 47,497), 684 moved, and six new trunk and lean columns. Height, masks and paint layers hash the same as before. The site level build waits: an editor for another project held the Unreal slot.
- **Evidence:** run by the orchestrator. `process` 35.3 s, `validate`: `PASS validate hocking_hills - 42 checks, 37 passed` (roads 1.6 m off the imagery over its starting value, four with no result, as before). Old hashes and files in `.runs/reprocess-2026-11-30/before/`.
- **Not verified:** the site level built from it.

### 1:30 AM, Nov 30  The base site level, and the tree mix's pipeline half

- **What happened:** with the Unreal slot free, the whole site level was built in the owner's project from the re-processed package, every default step on, then rebuilt and checked with the first build's dumps for the repeat rule. The frames show the gap the owner named: the floor holds ferns, branches and leaf piles, and the grass areas are flat paint with no plants. Lane tm's pipeline half is on its branch: pack and grown oaks draw by row weight inside a 0.8 to 1.25 scale band, and pack only gives main's build byte for byte. The owner then said no more Unreal for now, so the mix level was not built.
- **Evidence:** run by the orchestrator. `PASS s2sue build (118.4s)`, then `PASS s2sue build (113.6s)` and `PASS s2sue check (73.0s)` with 47,497 trees, 16,728 scatter instances, repeat ok on both, every height and weight within 2 steps. Build peak 4,751 MiB. `PASS s2sue frames (148.2s)`, 7 frames on the second try (the first hit the editor's slow task, as in [[Known]]). Lane tm: `c23782c` `PASS gate all (100.6s) - 654 tests, 11 skipped, lint clean`.
- **Not verified:** the grown oaks in any level, and the owner's flight of the base level.

### 2:00 AM, Nov 30  Research on the most realistic ground

- **What happened:** the owner asked for research on the most realistic ground for the site, dynamic grass included, and for rock and mud by terrain too, with no more Unreal for now. Three research agents on sonnet, medium, read in parallel: ground cover and wind, the surface, and placement from site data. The orchestrator merged them into [[Realistic Ground - Approaches]]: three layers (surface, things lying on it, things growing on it) placed by light, wet, steep and open-ground scores, with five picks for the owner.
- **Evidence:** three notes in `docs/03 - Research/`. Two Fab listings and the ground material's surface names were checked by the orchestrator. Frames of the base level in `.runs/reprocess-2026-11-30/frames/` back the "what today's frames show" list.
- **Not verified:** any cost on the 8 GB card, Hocking Hills cover numbers (none found), and the gated talks (Far Cry 5, Horizon, Red Dead Redemption 2).

### 2:20 AM, Nov 30  Lane tm merged

- **What happened:** the owner said one lane for the whole ground layer (D-053) and to merge the trees (D-054). Lane tm is on main, and the owner's package was processed again with the mix. The owner wants the mix inferred from the location, an open call on the Board.
- **Evidence:** run by the orchestrator. `bbe6ca2`: `PASS gate all (91.7s) - 662 tests, 3 skipped, lint clean`. `PASS validate hocking_hills - 42 checks, 37 passed`, 47,521 trees on 12 variants, `trees.csv` equal to the branch's.
- **Not verified:** a grown oak in any site level. Unreal is paused.

### 3:20 AM, Nov 30  Lane tl: the tree mix follows the location

- **What happened:** the owner said Unreal is back, do A and B and note C (D-055). Each species now draws its own stand-in first (beech, maple, pine) and falls back to the oaks for sizes no stand-in reaches, and a form term picks variants whose width over height fits the tree's crown. 24 variants were measured in the owner's project, which also proved the grown oaks load there. The trees level was built in its own folder beside main's and framed. Beech draws as itself for 84% of its trees, pine 65%, maple 38%, since the Norway maple tops out near 15 m.
- **Evidence:** builder on opus, high, checked by the orchestrator. `f393f04`: `PASS gate all (88.7s) - 666 tests, 11 skipped, lint clean`. `PASS s2sue check (78.7s)`, 47,520 trees on 24 variants, repeat ok. Video memory peaks 5,088 MiB in the build and 6,208 in frames. The orchestrator looked at the frames: pale beech trunks among the oaks at eye level, fuller crowns from above.
- **Not verified:** the owner's look. Crown widths are still the rule's estimate, capped at 0.40 of height.

### 3:45 AM, Nov 30  Night run: three research notes before lane tc

- **What happened:** loop mode. The owner asked for research wherever the build would otherwise assume. Three researchers on sonnet, medium, read in parallel: [[Crown Delineation from Canopy Height]], [[Tree Crown Detectors]] and [[Understory from Inventory]]. Lane tc's builder started from the first two.
- **Findings:** scikit-image's watershed, not scipy's `watershed_ift`, which prices steps by neighbour differences. The Ohio statewide lidar (2021, QL1, about 17 points per m2, leaf-off, public domain) covers the site and sits in the public EPT bucket, so a real lidar canopy is a swap in the canopy slot. NAIP here is 2023 at 0.3 m, but the site layer averages it to 1 m, so a detector must read the raw file. DeepForest is the only crown detector with open code and weights that installs on Windows, and it was trained at 10 cm. FIA plots for 12 southeast Ohio counties give about 1,300 stems per ha under the canopy, about 405,000 on the site.
- **Not verified:** every number in the three notes that is marked as read from an abstract only.

### 4:05 AM, Nov 30  Lane gp step 1 merged: the four ground score layers

- **What happened:** four score layers in the package, one module each: light (gap, edge, closed), wet (0 to 1 from the moisture index with a stream buffer), steep (flat, slope, talus, cliff) and open ground (grass, bare, rock, water on gap cells, from NAIP NDVI). Moisture now builds by default, and rule n2's species follow their own switch, so the tree table is unchanged. The orchestrator's look at the layers found the lake read as rock, which the builder fixed with a water code from the ground step's water.
- **Evidence:** builder on sonnet, medium. Re-run by the orchestrator on the committed heads: `PASS gate all (103.9s) - 683 tests, 11 skipped, lint clean` on `8e5a683`, and on main after the merge `b8336ca`: `PASS gate all (106.2s) - 691 tests, 3 skipped, lint clean`. Real site: light gap 9.5%, edge 9.2%, closed 81.3%. Steep flat 36.0%, slope 55.4%, talus 6.4%, cliff 2.3%. Open ground on gaps: grass 4.1%, bare 1.6%, rock 2.0%, water 1.8% of the site. `PASS validate hocking_hills - 47 checks, 42 passed`.
- **Not verified:** any threshold against Hocking Hills ground truth. Roads and car parks read as rock or bare, which is right for plants but not named as paving. Nothing reads the scores yet.

### 6:00 AM, Nov 30  Lane tc merged: one tree per crown

- **What happened:** the tree table now comes from the canopy's crowns: a marker watershed with scikit-image on the canopy map, tops from the old finder, segments capped at a radius of 0.25 of height, and new trees at the high points of leftover canopy. 92,020 trees, 250 per ha of canopy, where the old table had 129. That matches the FIA overstory for these forest types. A held-back verifier found the leftover trees escaping the cliff rule, and the first level build found the forest floor scatter doubling with the trees. Both were fixed on the branch. The Unreal slot came free at 5:17 AM, so the orchestrator built, checked and framed the level from an integration branch and merged.
- **Taken in loop:** scikit-image over scipy's watershed (the research and the builder's reuse check: 96.5% of cells right against 66.3%). DeepForest installed in its own `crowns` group, out of the gate, and found 5 to 14 times fewer crowns than the segments at 0.3 m, so it is no count here. The leftover trees are `filled`. The level step ran from an integration branch because the fix touches plugin code.
- **Evidence:** [[tc tree crowns]], results sections. `PASS s2sue check (84.5s)` with both repeats ok, video memory peak 7,263 MiB in frames. `c5bb212`: `PASS gate all (112.5s) - 718 tests, 3 skipped, lint clean`. Main's package was processed again and equals the branch's (`PASS validate hocking_hills - 48 checks, 43 passed`).
- **Not verified:** the owner's look. Frame cost in a real viewport. A calibrated crown count (no hand count exists).

### 6:40 AM, Nov 30  Lane n1u built for the owner's look, and the tree memory research

- **What happened:** lane n1u places a tree the cliff rule moved at its trunk and leans it toward its measured crown top. A probe level proved the tilt's direction in 5.9 first (20 degrees east came back as up axis 0.342, 0, 0.940). The judge checks the lean and the crown over its top, and every other tree keeps its exact transform. The orchestrator built and framed the level from an integration branch. Not merged: the merge on the orchestrator's look covered only the night's first batch. Research on what holds video memory: per instance the engine keeps little, so the step from 47,520 to 92,020 trees (about 24 KiB a tree) is not explained by the structs and needs a measurement.
- **Evidence:** builder on opus, high. `114d7be` on `nature-lean`: `PASS gate all (113.3s) - 727 tests, 11 skipped, lint clean`. `PASS s2sue check (88.7s)` with `lean ok, crown ok, repeat ok` on 92,020 trees, 337 leaning. `PASS s2sue frames (112.7s)`, video memory peak 7,331 MiB. [[n1u nature lean]], [[Tree Memory Budget]].
- **Not verified:** the owner's look. Two of the three lean poses show little, so better poses are needed. Any memory measurement.

### Nov 30, after the night run  Lane n1u merged

- **What happened:** the owner looked at the night's result and said to merge it. Lane n1u is on main (D-058).
- **Evidence:** `7d61436`: `PASS gate all (168.0s) - 735 tests, 3 skipped, lint clean`.

### 11:20 PM, Nov 30  The tree memory script, and the wet texture for the ground

- **What happened:** desk mode. The owner picked four calls (D-059): measure the tree memory now, S1 then S2 for the surface, G1 plus P for the plants, labels later. A builder wrote x4 step 8, which runs the stat and RHI memory dumps on the 47,520 and 92,020 tree levels and reads Unreal's own share beside the whole card. It is merged. Its Unreal run waits: a game held the card first, then another project's editor took MCP port 8000, the kit's own port. A writer drafted gp step 2's plan, and a builder wrote the wet score as `unreal/wet.png`, kept on branch `ground-surface`.
- **Evidence:** builders and writer on sonnet, medium. Main after the merge `c610e51`: `PASS gate all (230.4s) - 742 tests, 3 skipped, lint clean`. `e919307` on `ground-surface`: `PASS gate all (272.8s) - 734 tests, 11 skipped, lint clean`, and on a copy of the real site `PASS validate hocking_hills - 49 checks, 44 passed`, wet.png 2017 x 2017, mean 95 of 255.
- **Not verified:** any memory number, since nothing ran in Unreal. The stat dump fixtures follow the engine's format strings, not real output. The wet map's 10 m blocks and streaks in a frame.

### 3:30 PM, Dec 5  The day run starts, and the asset pull's core is merged

- **What happened:** the owner asked for a day on fidelity: the ground, and how assets are pulled from Quixel (D-060). Five lanes started. A researcher read the Fab toolset's source and the old run folders and wrote [[Fab Asset Pull]]: the scan id, the tiers and the scan size are known before any download, and picks can be ranked by numbers. From it, lane ap got a note ([[ap asset pull]]) and its offline core: a kit `tools/fab-kit/` with `pull` (one command installs what a build names and the project lacks) and `scout` (search, rank with reasons, install the top few, measure), a 20 row catalogue with source, date and license per asset, and 13 needs for the ground. It is merged. The ground lane note got its cover maps step: the pipeline writes one density map per plant group, so the engine only multiplies.
- **Found on the way:** the first try at the memory measurement failed twice at the editor start. `x4_start.py` points the editor at its own shader cache in `ue/DerivedDataCache`, which is cold, so the port did not answer in 300 s. The project no longer needs that script's extras, so the retry starts through the plain kit.
- **Evidence:** research and builders on sonnet, medium. The ground surface builder is on opus, high. Main after the merge `e5d13aa`, run by the orchestrator on the lane's head `76adf44`: `PASS gate all (132.6s) - 833 tests, 15 skipped, lint clean`. `PASS fabkit pull (0.0s) - dry, 0 installs planned, 0 done` against the owner's content folder (the builder's run).
- **Not verified:** every editor call of the kit. The real run is lane ap part 2, started the same afternoon.

### 4:30 PM, Dec 5  The ground's placement data: cover maps, a cleaner wet score, and talus, stones and litter

- **What happened:** three pipeline pieces on branch `ground-cover`, each gated by the orchestrator on its committed head. No Unreal. (1) The cover maps: for each plant group the pipeline multiplies the group's paint layers by factors of the light, wet, steep and open ground scores, and writes one density map per group, four to an image. The engine will only multiply. Seven groups: lawn, rough grass, floor fern, floor forb, ridge heath, wet edge, moss. (2) The wet score lost its stripes. On the first maps the flow streaks and 10 m blocks of the moisture index printed straight into the fern and moss maps. Moisture version 2 spreads flow over several neighbours, smooths and comes back to 1 m by a cubic spline. (3) Talus, stream stones and litter are four more groups, placed by two new fields from the measured terrain: `cliff_foot` (under a cliff, never above it) and `channel` (where water really runs, kept near the mapped lines).
- **Why it matters:** where things grow and lie now follows the land: ferns on mesic slopes, heath on dry ridges, moss and sedge in wet shade, talus at the foot of the walls. The mapped streams sit 43 m from the terrain's own channel on average, so stones placed by the mapped line would have lain on hillsides.
- **Evidence:** builders on sonnet, medium. Head `3ed161c`: `PASS gate all (162.0s) - 899 tests, 12 skipped, lint clean`, run by the orchestrator. Earlier heads the same way: `bbce7c5` 765 tests, `ddaf467` 773 tests. Real site (the builders' runs): `PASS validate hocking_hills - 56 checks, 51 passed`. The streak measure fell from 1.301 to 0.471. Stored plants and pieces on the 256 m patch: 19,870 plus 5,067. Seen by the orchestrator: the group maps, the wet score before and after, and the talus crop (`.wt/gc/.runs/moisture/`, `.wt/gc/.runs/lying/`).
- **Also done:** the memory script was fixed and merged (`eddfaf6`, 838 tests): it now loads every tree tile and draws the scene before it measures, and fails plainly on an empty scene. Research for the grass step was written from the engine source: [[Grass and Plants by Cover Map]].
- **Not verified:** anything in Unreal. Every factor and density is a starting value. A verifier with its own code is checking the branch now. The branch stays unmerged with the ground lane, since the wet texture under it waits for the owner's look at step 2 (D-059).

### 5:00 PM, Dec 5  The asset pull ran for real: 30 free Quixel picks installed, measured and catalogued

- **What happened:** lane ap part 2. The Fab kit ran against the real editor in short sessions. For 13 needs of the ground layer it searched 2,351 listings, read 40 details per need, ranked them with reasons, and installed 30 (1.26 GB): two ferns, wood sorrel, a sedge stand-in, moss clusters, three wild grasses, dead leaves, six sandstone pieces, cobbles, three mossy forest floors, two muds and three dirt trail surfaces. Every installed surface had its base colour exported and measured. The catalogue now holds 50 rows with source, license and dates. No sign-in was asked for and no request limit was hit.
- **Found on the way:** the published albedo band for forest (0.15 to 0.18) is the wrong yardstick for a scan: the surface already in use measures 0.019. All 44 Megaplants listings install only as an engine pack, so the kit's install route rejects them and none came in. A higher tier does not land when the scan is already on disk at a lower one. A verifier with its own code checked the pipeline branch `ground-cover`: 7 of 8 checks passed, and its two finds are fixed (the lake now reads wet 1.0, and a stale cap in the package).
- **The memory measurement, half done:** with the fixed script the trees load and draw. On the 47,520 tree level Unreal's tracked total is 2,815 MiB from above and 4,547 MiB at eye height. Nanite page data (528 MiB) and the virtual shadow page pool (512 MiB) lead, and the skinning bone transforms are 48 MiB. Setting `r.InstancedSkinnedMeshes.ForceRefPose 1` in the live editor then crashed 5.9.0 on an assertion in the skinning scene extension, so the script no longer toggles it. The 92,020 tree level is being measured now.
- **Evidence:** builder on sonnet, medium. Main after the merge `72c70ad`, gated by the orchestrator: `PASS gate all (150.3s) - 868 tests, 4 skipped, lint clean`. `ground-cover` at `3fdf4f9`: `PASS gate all (163.2s) - 901 tests, 12 skipped, lint clean`. Seen by the orchestrator: two of the five stage frames (`.wt/ap/.runs/ap/frames/`). The two pale sandstone boulders fit, the orange ones do not, and the new fern shows loose leaf pieces, so its material needs a look before it is scattered.
- **Not verified:** any new pick in the site level or under the project's light. The small stones and cobbles by eye. The rank's weights beyond this one run.

### 6:45 PM, Dec 5  The ground surface is handed over, the owner steers to landscape-level cover, and the grass lane stops on its fixture

- **What happened:** three things. (1) Lane gp step 2, the surface, is handed over on `ground-surface`: macro variation at three scales, a distance blend, height contrast with a noisy band, anti-tiling on grass and leaves, UV parallax, wet from the site's wet score, and a weight check from a debug colour frame. The trail now takes a dirt scan from the day's pull instead of pale gravel. Its plumbing lets a lane's worktree build in the owner's project with the lane's own plugin code. (2) The owner looked in during the run and steered twice (D-061, D-062): the ground still reads flat, random spread of meshes is not wanted, each region should be covered by a landscape-level technique, and research comes first. Two research notes and an approaches note with five picks followed: [[Ground Cover Technique - Approaches]]. The scattered plant groups were parked. (3) The grass lane's first builder stopped on its fixture clause: four runs, none proved the cover map drives the grass. It found why: the kit's scripted editor runs off screen where grass never grows, Python cannot count grass instances, and `create_landscape` takes the centre. A second builder is proving it by frames.
- **Evidence:** builders on opus, high. `ground-surface` at `b4455bd`, gated by the orchestrator: `PASS gate all (119.3s) - 903 tests, 12 skipped, lint clean`. The builder's runs: `PASS s2sue check (92.5s)` with heights worst 0.42 steps and full weights worst 0, the weight frame at 0 pixels on weight 0 with a swapped pair as its true FAIL, and `FAIL s2sue frames` on one pose, `gorge_floor`, 51.5% black under the trees. `ground-plants` at `434dfcc`: `PASS gate all (187.6s) - 973 tests, 12 skipped, lint clean`.
- **Seen by the orchestrator:** the sheets in `.wt/gp2/.runs/gp2/sheets/`. Works: leaves come through the grass by their own height at 2 m and 10 m, and the trail is no longer a white ribbon. Not yet: from the air the grass is still flat paint, the edges of the car parks are still soft bands, lit bare soil is still pale, and moss does not show. The before frames have no trees and the after frames do, so the air sheet is not like for like.
- **Open from the lane:** holding each scan to a published albedo with the exposure back at the sunny 16 value is built and off. With trees in, the canopy shade went pure black, so it needs the light lane's sky fill and the owner's pick.
- **Not verified:** the material's cost on the card (64 texture reads where all layers meet), the leaf and sandstone albedo targets (starting values), and anything of the grass in Unreal.

### 8:20 PM, Dec 5  Geometry first: the research, the grass measure, and the first lawn made of geometry

- **What happened:** the owner corrected the approach (D-063): real ground is mostly geometry, not a flat material, and that research should have come first. Two notes followed. [[What Makes Ground Look Real]] gives the real thing in numbers: a mown lawn has 6,000 to 15,000 blades per m2, a closed hardwood floor 100 to 250 leaves and about 35 small twigs per m2 with 2 cm of relief, and in a wide view a blade is two pixels at 1.4 m and a leaf at 48 m. [[Geometry Ground in UE 5.9]] gives the route: the landscape's grass system drawing patch meshes, 1.5 to 3 instances per m2 for a 1 m patch, 48 bytes an instance, with the limits in component size, creation rate and visible clusters. The approaches note was rewritten geometry first, with five picks. The owner also said the grass has too much contrast and allowed the aerial image as the reference (D-064).
- **The grass measure:** the grass scan is near the published value. The fault is around it: leaf litter and asphalt measure 4 to 5 times too dark, the frame's lawn is 3.7 times brighter than asphalt where the aerial image has asphalt brighter than the lawn, and the frame's grass saturation is 0.50 against 0.14 in the aerial image. A calibration is built behind a switch, off, on `ground-surface`. Its Unreal build hung the graphics device three times while another lane's editor was up, so it has no frames.
- **The lawn:** on `ground-plants` the fixture proof passed, 6 of 6: a density map drives the grass, a flipped or shifted map fails, and a changed map needs `grass.FlushCache`. On the site the lawn is covered in grass meshes near the camera at 15 clumps per m2.
- **Evidence:** `ground-plants` at `0a7727f`, gated by the orchestrator: `PASS gate all (139.2s) - 984 tests, 12 skipped, lint clean`. `ground-surface` at `4de7a46`: `PASS gate all (118.5s) - 914 tests, 12 skipped, lint clean`. The builder's runs: four `PASS s2sue build`, video memory peak 6,105 MiB. Builders on opus, high and sonnet, medium.
- **Seen by the orchestrator:** `.wt/gp3/.runs/gp3/sheets/r2/`. At eye height the lawn now reads as geometry, a clear gain over the flat carpet. Not yet: it reads as a rough meadow with seed heads a metre tall, not a mown lawn, and it is more yellow than the ground under it (the builder measured 1.41 to 1.53 times the ground's brightness). From 60 m the grass shows only as dark flecks in a small radius.
- **Went wrong:** a fix agent wrote into a test file in the main checkout through a relative path. It is uncommitted and waits for the owner to revert. A new switch was committed on before its code had run in Unreal, and was set off the same evening. Polling for the one Unreal slot is not a lock ([[Known]]).
- **Not verified:** the cause of near grass drawing as black cards through one capture route, wind, the leaf litter layer, and every number in the two research notes.

### 9:40 PM, Dec 5  The owner's pick, two research notes, and the patch fixture

- **What happened:** the owner took every recommended ground cover pick, with the engine's own features first, experimental ones included, and everything on Nanite (D-065). Lane [[gg geometry ground]] started on `geometry-ground`. Two research notes came in while its first block ran: [[Engine Features for the Ground, 5.8 and 5.9]] and [[Parallax for the Far Field]].
- **The research:** the foliage switch the project already sets also turns on Nanite assemblies and voxels. Epic ships a PCG recipe for grass on the GPU that reads the landscape's own grass maps. Plugins and ini values can go on the editor's command line, so a trial leaves the project file alone. Parallax pays only inside about 50 m: 2 to 5 cm of relief is under one pixel past that, and at every drone height from 30 m. So the approaches note's far field parallax was wrong, and parallax serves bare ground near the camera.
- **Block 1, the patch fixture:** a Nanite copy of a dead leaves scan through the landscape's grass system on a 126 m landscape, 32,041 instances at 2 per m2. A new judge tells geometry from a flat material by two frames: the share of Nanite pixels, and a plane fitted to each tile of a depth frame. The flat ground reads 0.0002 cm, mossy stones 4.72 cm. The leaves fail both at 2 per m2 (8 percent cover, 0.29 cm) and pass cover only at the cap of 10 per m2 (60 percent, 0.48 cm). The cost is small: 0.9 to 1.2 ms of GPU time, GPU Scene flat at 16.81 MiB, card peak 6,430 MiB.
- **Evidence:** `geometry-ground` at `40fc2ef`, gated by the orchestrator: `PASS gate all (131.4s) - 988 tests, 15 skipped, lint clean`. The orchestrator's own second reading of the saved depth and mask frames, with different maths, gave the same order and the same verdicts. 14 claims of the two research notes were traced in the 5.9 source, all hold.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/sheets/`. At 2 per m2 the leaves are single leaves on bare soil, not a floor. At 10 per m2 it starts to read as litter near the camera, with soil still showing and no depth. The stones read as real geometry with shadows.
- **What it means:** the scans are thin scatters of leaves, not dense mats, so one patch per square metre was the wrong picture. Block 2 tries the engine's own answers: a Nanite assembly tile of many leaves with tilt and lift, nine varieties at the cap, and then Epic's PCG recipe on the GPU.
- **Not verified:** visible Nanite clusters, the 48 bytes per instance, the 5.9 release notes, and everything in the two research notes that was not traced.

### 12:45 AM, Dec 6  A Nanite assembly tile closes the leaf floor and passes both checks

- **What happened:** block 2 part A of lane [[gg geometry ground]] tried the engine's own answers to block 1's two faults. The winner is an experimental feature: a 2 m litter tile of 130 leaf parts, built by the engine's Nanite assembly builder from Python, placed by the landscape's grass system at one tile per 2 m2. With the mesh setting Preserve Area it reads 0.999 cover and 1.26 cm of relief, with 99 percent of depth tiles over 1 cm. It is the first ground here that the judge calls geometry.
- **What else was learned:** a masked leaf mesh thins out under Nanite as it simplifies, so with the default setting the floor opens with distance (cover 0.50 near, 0.14 from 60 m up, 0 from 120 m). Preserve Area holds it at 0.998 out to 120 m. Voxelize also holds it but shifts the colour. This is why block 1's leaves read so thin. Nine plain varieties at the cap close the floor too, flat, with 1.4 million instances and the highest GPU time. Occlusion queries gave nothing. The plugin went on the editor's command line, so the project file is untouched.
- **Evidence:** `geometry-ground` at `99237e3`, gated by the orchestrator: `PASS gate all (130.7s) - 994 tests, 15 skipped, lint clean`. The orchestrator's second reading of the saved frames, with other maths, agrees: 0.998 green for the Preserve Area tile, 0.29 and 0.14 for the default.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/block2/s2/sheets/`. The tile near the camera is layered leaves with their own shadows, the best ground so far. From 60 m up it is a closed, even floor. Not yet: the colour is yellow green where an autumn floor is brown, and no eye height frame of the Preserve Area tile exists.
- **Not verified:** what the tile costs (the GPU time measure did not see the grass in the second session), visible Nanite clusters, a tile with a twig on it, Lumen on the tile.
- **Next:** part C on the fixture: a cost measure that works, the final leaf recipe, and a lawn tile by the same route. Epic's PCG recipe on the GPU waits, since a tile needs under one instance per m2.

### 3:20 AM, Dec 6  The leaf floor looks right and costs too much, and the lawn needs another source

- **What happened:** part C of lane [[gg geometry ground]] measured the assembly tile and tried the same route for a lawn. The leaf tile's final recipe (130 parts, tilt up to 12 degrees, lift 0 to 8 cm, Preserve Area, a branch on one tile in three placed thinly) reads 0.982 cover and 3.26 cm of relief. It costs 5.45, 8.71 and 9.82 ms of GPU time over the floor at an end cull of 30, 60 and 100 m. 65 parts keeps the floor closed at 5.10 ms. Shadows are only 0.5 ms of it.
- **The measure:** the CSV profiler's GPU time over 6 s, with each session's own floor measured three times. Proven on the nine plain varieties: 15.2 ms on against 5.5 off, repeats within 1 percent, and the engine's GPU profiler agrees.
- **The lawn:** not yet after four rounds. The wild clump scans squashed to 6 to 10 cm read as rough pasture with clover and bare spots. The best round closes the ground with Voxelize at 0.911 cover and 10.2 ms, with a visible band at 12 m. It needs a turf source.
- **Evidence:** `geometry-ground` at `ad65f4f`, gated by the orchestrator: `PASS gate all (130.6s) - 1005 tests, 15 skipped, lint clean`.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/block2c/sheets/leaf_final/` works at eye height, from 10 m and from 60 m up, with too many fresh green leaves for autumn. `sheets/lawn_r4_vox/` is not a lawn.
- **Not verified:** where the cost goes inside the scene render (masked leaves on Nanite's slower raster path is the builder's reading, not measured), the cost with trees on, Lumen on the tiles, the tile on a slope.
- **Next:** the pass breakdown and one opaque tile on the fixture, then the site step behind a switch. The cost budget for the ground and a turf source for the lawn are the owner's calls.

### 4:30 AM, Dec 6  The ground work is on main

- **What happened:** the owner looked at the leaf floor, said it looks far better, and said to merge (D-066). Four branches went to main through an integration branch: `geometry-ground`, with `ground-plants` and `ground-cover` under it, then `ground-surface`. The owner also set the ground's budget at 3 ms and gave the go for a turf pull for the lawn. Earlier the owner reverted the stray test edit, and main's gate passed again at 868 tests.
- **The one conflict:** the golden fixture's `build.json`, whole file, since both sides had remade it. It was rebuilt from the merged code and compared field by field with both sides: 1,621 fields, 558 the same on both, 1,059 from the geometry side, 4 from the surface side, none from neither, no key lost.
- **Evidence:** the gate on the integration branch after each merge: `PASS gate all (156.4s) - 1005 tests, 15 skipped, lint clean` at `9b2c223`, then `PASS gate all (132.2s) - 1021 tests, 15 skipped, lint clean` at `0a56099`. Main was fast-forwarded to each and pushed.
- **Not verified:** nothing was built in Unreal from the merged main. The default site build with the surface on has not run since the merge.
- **Next:** the turf pull and the lawn tile, the leaf tile's cost against 3 ms, then the site step.

### Dec 6, later  The turf pull: three turf scans, and still not a lawn inside 3 ms

- **What happened:** part D of lane [[gg geometry ground]]. The asset kit scouted a new need, `lawn_turf`, and installed three free Quixel scans, 55 MB: kikuyu grass (a warm-season lawn grass, a stand-in by form for Ohio) and two short clump scans with no species stated. All are masked cards or blades, 20 to 52 cm tall, scaled in height only to 6 to 9 cm. Three rounds of the 2 m assembly tile on the fixture.
- **The numbers:** the best round (96 parts, tile Voxelize, one seed on a 1.96 m grid) hides 0.459 of the soil against a bar of 0.9, with 0.99 of the depth tiles over 1 cm. It costs 3.98, 5.70 and 6.54 ms over the floor at an end cull of 15, 30 and 60 m. The grass shadow is a third of that: 3.71 ms at 30 m without it.
- **Why:** blades this thin are under a pixel at 10 m, so closing the soil with geometry needs about four times the parts, over 10 ms.
- **Evidence:** `geometry-ground` at `e8889e3`, gated by the orchestrator: `PASS gate all (132.4s) - 1022 tests, 15 skipped, lint clean`. Builder: opus, high, 59 minutes.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/block2d/r3/sheets/`. Short green plants with brown soil between them at eye height, bare patches in a repeat from 10 m, a pale floor with soil specks from 60 m up. Not a lawn.
- **The bar was wrong for a lawn:** it asked the geometry to hide a soil colour. Under a real lawn the ground is green, and common practice is a grass surface for the colour with blades only near the camera.
- **Not verified:** the two clump scans' species, the tile over the grass surface, shadows off at 15 and 60 m, Lumen.
- **Next:** part E on the fixture, over the surfaces the build uses: where the GPU time goes, an opaque tile, the leaf tile's part count and end cull inside 3 ms, and the lawn's fourth round at a short end cull with no grass shadow.

### Dec 6, later still  Both ground tiles fit 3 ms, and both stop in a hard line

- **What happened:** part E of lane [[gg geometry ground]], on the fixture, now over the surfaces the build uses in place of a flat soil colour.
- **Where the time goes:** three quarters of the leaf tile's cost is the Nanite raster (`Nanite::VisBuffer`, 0.29 to 4.46 ms), then lighting the extra pixels (0.6 ms) and the base pass (0.3 ms). Shadows add little for leaves. The leaf mask is about 40 percent of the cost: an opaque tile reads 3.45 ms against 5.62 at 30 m, and looks close to the masked one, since the scans are cut out in their geometry.
- **The picks:** leaf litter at 65 parts, a 20 m end cull and shadows on, 2.6 ms over the floor (2.66, 2.61, 2.60). The lawn at 15 m with no grass shadow, 1.9 ms (1.87, 1.89). The grass shadow alone costs the lawn 2 ms.
- **The measure:** the floor moved between sessions because the post processing pass switches between 1.6 and 0.5 ms on its own. Every row is now read against a floor in the same state, and repeats agree within 0.12 ms.
- **Evidence:** `geometry-ground` at `65b65cc`, gated by the orchestrator: `PASS gate all (133.3s) - 1029 tests, 15 skipped, lint clean`. Builder: opus, high, 91 minutes.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/block2e/`. The leaf floor works at eye height. From 10 m back it is a bright yellow green disc that stops dead on the brown surface. The lawn shows no soil over the grass surface, with pale tops and a hard edge at 15 m. A start cull does not soften the edge: Nanite keeps only the end cull.
- **Not verified:** why the post pass switches, most rows read once, the opaque tile's cost read three times, Lumen's async cost against the frame.
- **Next:** part F on the fixture: a tint toward the surface under each tile, staggered end culls so the cover thins, then the site step.

### Dec 6, evening  The tiles end in patches for 2 ms, and their colour does not move

- **What happened:** part F of lane [[gg geometry ground]], leaves only. The lawn was not reached.
- **The end of the tiles:** the same three leaf tiles as six varieties ending at 12, 14, 16, 18 and 20 m, the total density kept. The hard circle is gone and the cover breaks into patches. It costs less than one end at 20 m: 2.00, 1.95, 1.94 ms over the floor for 130 opaque parts, 2.18, 2.31, 2.15 for 65 masked parts.
- **The colour:** measured from the base colour buffer. The leaf scans read 0.13 to 0.17 and the forest floor surface 0.02, a colour distance of 23 to 25 against a target of 5. The scans' own tint switch does not reach the base colour, set live or baked into the copies. No working control was found.
- **Taken (D-067):** 130 opaque parts is the default leaf tile, with the masked tile kept as a variant in the recipe. The tint rule and its source sit in the recipe, not applied.
- **The orchestrator's reading:** the surface is the side that is off. The contrast measure of lane gp found it 4 to 5 times too dark, and its cure is built and off. Tinting the leaves down would move the side that is nearer right. Not checked against the albedo table yet.
- **Also today:** D-067, tuning picks are taken and kept as data. D-068, a mistake becomes a check, with three guards on the cost measure queued.
- **Evidence:** `geometry-ground` at `72aca07`, gated by the orchestrator: `PASS gate all (163.1s) - 1051 tests, 15 skipped, lint clean`. Builder: opus, high, 42 minutes.
- **Seen by the orchestrator:** `.wt/gg/.runs/gg/block2f/l2/sheets/leaf_opqt_spread/`, exposure held. A ragged end that works as a shape, and a pale bright carpet on a dark brown surface. Not yet.
- **Not verified:** any colour control that works, the material copy, the whole lawn, check A with the spread ends.
- **Next:** the guards, then part G: the surface with the albedo calibration on the fixture, a tint for the gap that is left, and the lawn.

### Dec 6, late evening  Three guards on the cost measure, and a measured leaf litter value

- **What happened:** the first use of D-068 on lane [[gg geometry ground]], with no Unreal, and a look-up for part G.
- **The guards:** one place derives every cost tag, so two rows cannot share one and a route cannot pose as a floor. A row is read against the floor rows in its own post processing state, and is void when there is none. The routes file is checked before the editor starts. The post pass reads 1.6 or 0.5 ms, and the tolerance is 0.3 ms.
- **On real data:** the three lawn rows of part E that were found void by hand come out void, and no row of three other sessions does. All 16 saved routes files pass.
- **The leaf litter value:** no published number was found by reading, so one was worked out from open spectra ([[Leaf Litter Albedo]]). Dried oak litter reads 0.154, from 0.078 to 0.321 over 137 samples. The forest floor scan reads 0.019 and the leaf tiles 0.135. The surface is the side that is off, by about 8 times. The value is an upper bound for a floor, and which of the export's two sets is the intact leaf is not labelled.
- **Evidence:** main at `b8da1fd`, gated by the orchestrator: `PASS gate all (338.4s) - 1068 tests, 15 skipped, lint clean`. Two checks the builder did not see: a routes file with four planted faults fails on all four, and the void rule over four real results files gives 3, 0, 0 and 0. Builder: sonnet, medium, 7 minutes. Two look-up agents: sonnet, medium.
- **Not verified:** the tag refusal and the rewired off and on rows in a live editor. The intact and ground label, and a litter layer's own value.
- **Next:** part G, on the owner's go: the fixture's surface lifted to 0.09 and to 0.154, the gap measured at each, a tint only if a gap is left, then the lawn.

### Dec 6, night  Part G stops on a full drive, the lift is proven, and the leaf layer is too thick

- **What happened:** part G's prep merged (the lift as a switch on the fixture, its targets in a data file with sources), gated by the orchestrator at `469605c`: `PASS gate all (142.2s) - 1071 tests, 15 skipped, lint clean`. The first Unreal session then failed while writing a capture.
- **The cause:** the data drive is a thin virtual disk of 1024 GB on a pool of 931 GB. The pool had 140 MB left while the volume showed 94.5 GB free. Checked by the orchestrator, read only. The builder's guess that a re-trim would return 69 GB was a mix of units: the volume held 929 GB against a footprint of 930.
- **The cure (D-070):** the owner picked removing the worktrees of 14 merged lanes. The volume's free space went from 94.5 to 129.6 GB, the pool's to about 5 GB, and a flushed 512 MB write passed. Paths under those worktrees in older lane notes no longer open. The crown overlays moved to `.runs/tc-level/crowns/`.
- **What the session did prove:** the lift does what the build does. The bare surface read 0.1196, 0.0891, 0.0538 against an expected 0.121, 0.090, 0.054, on 133,796 of 424,356 pixels.
- **The owner's look (D-069):** the leaf layer is good and too thick, and its thickness should follow conditions. Part G now frames one thinner tile beside the default.
- **A mistake that gets a check (D-068):** nobody read the pool's free space before the run, and the volume's figure would have misled anyway. Part G adds a write probe to the fixture: it writes and flushes a test file before the editor starts, and fails in one line if it cannot.
- **Not verified:** any tile gap at either lift, the guards in a live session, the lawn, every frame.
- **Next:** part G again from its first session.
### Dec 6, late night  Part G is run: the lift works, a mean tint does not hide the line, and the check finds three faults

- **What happened:** part G ran five editor sessions and three commandlet runs, and merged. Gated by the orchestrator at `ac3fa1b`: `PASS gate all (146.4s) - 1076 tests, 15 skipped, lint clean`.
- **The lift:** read within 1 percent of the build's gain at both targets. At the measured 0.154 the surface's lightness sits beside the leaves' (L 47.1 against 44.7) and the gap is 6.6, all hue. At the table's 0.09 it is 10.1.
- **The tint:** a multiply of 1.18, 1.08, 1.61 on a copy of the foliage parent takes the mean gap to 0.55 at 1.98 ms. On the frame the brown leaves turn mauve and the green ones stay green, so the tile still draws a line. Not taken.
- **A trap in the measure, found by the builder:** a capture right after the grass grows can catch Nanite's coarse clusters and read 2 off. The colour read now repeats until two reads agree, and it caught a coarse read live on the lawn.
- **The thin tile (D-069):** half the parts and half the pile. Cover 98.4 against 99.2 percent, so it is a lower pile and no more open. About 1.5 ms.
- **The lawn:** the turf is 10 from the surface, by lightness. Its base colour is 1.7 times the surface's and its scan tint does not reach it. The lawn stays the grass surface alone (D-067).
- **Three faults from the orchestrator's check, each to become a check (D-068):**
  - The exposure was not held in four of five sessions. Zero meant "the level's own", and the matcher landed on exactly zero. Measured on the sky: after frames 4 to 18 percent brighter on the leaves, 13 to 18 percent darker on the lawn. Base colour numbers are untouched.
  - One hitched floor row lowered every cost row of a session by about 0.25 ms, since the floor was a mean.
  - The colour measure compares two means, and passed a frame the eye fails.
- **Evidence:** frames in `.wt/gg/.runs/gg/block2g/` (`e_tint`, `d_thin`, `c_lawn`), logs beside them. Builder: opus, high, about 95 minutes across the drive stop, 275k tokens.
- **Not verified:** every lit pair of sessions b to e at one exposure. The masked and thin tiles on a settled read at the check pose. The black holes under the pile, seen and not measured.
- **Next:** part H. Prep with no Unreal (the three checks, and a measure of the colour mix), then a hue pull in place of the multiply, an open tile beside the default and the low one, and the lawn's turf once more.

### Dec 6, late night  Part H: the checks hold, the hue pull lands the mean and flattens the leaves

- **What happened:** part H's prep and its first Unreal run merged, both gated by the orchestrator: `a02bf3e` (`PASS gate all (173.1s) - 1087 tests`) and `c449575` (`PASS gate all (174.7s) - 1098 tests, 15 skipped, lint clean`). The run stopped itself after one session on two of its stop lines.
- **The prep:** an exposure hold check on the sky rows, the cost floor as a median, a colour mix measure (the overlap of two regions' colour histograms, hue and lightness apart) and a dark share. On part G's files the mix measure fails the tinted tile the mean passed (hue 0.28 against a target of 0.77), and the hold check fails the four sessions that drifted and passes the one that held.
- **The hue pull:** each leaf keeps its light and dark and its colour moves toward the surface's by a share k. At k 1.0 the mean gap is 0.08 at 1.99 ms. The mix gets worse as k rises (hue 0.56, 0.46, 0.39), since every leaf lands on one hue. No k is picked.
- **The exposure, again:** the hold check caught it live. The capture kit takes 0 as "the level's own", so the fixture's fix was not enough. Next: a held 0.0 goes out as a tiny offset.
- **The open tile, first try:** 19 parts cover 88 percent, more than the 60 to 80 asked. Its mix is the closest yet (0.63, 0.85), since bare surface shows.
- **Read by the orchestrator on the frames:** from 10 m back the pulled tile's far end is the softest yet, so the pull helps where the line is and hurts up close. The measure's band is the near ground, and the line is at the field's end.
- **Evidence:** `.wt/gg/.runs/gg/block2h/a_pull/`. Builders: sonnet, medium, 6 minutes, 103k tokens (prep). Opus, high, 28 minutes, 209k tokens (run).
- **Not verified:** a held exposure in a live session, the thickness sheet, the lawn on a parent copy, the far slot under the pull.
- **Next:** part H's second run: the exposure offset, a far band read, two open tiles, the pull rising with distance. Scope in the lane note.

### Dec 6, late night  The owner's look: the leaf frames are good, and the sticks repeat

- **What happened (D-071):** the owner looked at the tinted and the pulled leaf frames and finds them good. The orchestrator had both at "Not yet". Colour stops being the gate for the leaf layer.
- **Both mixes:** fresh leaves and old litter are both wanted, by situation. The hue pull's share k is that dial today. Dead leaf scans wait.
- **A note to act on:** one stick scan repeats across the field and it shows. The next run varies the sticks.
- **Next:** part H's second run, in a fresh session: the held exposure, the thickness sheet, the sticks. The far band and the pull by distance are dropped first.

### Dec 6, late night  Part H's second run: the exposure holds, thickness is the part count, and the far line is gone

- **What happened:** a prep builder with no Unreal (a held exposure of 0 goes as 0.001 stops, and every colour read has a far band, 12 to 20 m), then one Unreal builder: three editor sessions and six commandlet runs in 51 minutes. Two read-only scouts ran beside them, one for the sticks and one for the site step's facts.
- **The exposure is held:** 14 lit pairs over three sessions, every sky ratio 1.0. The four panels of each sheet share one exposure, the first sheets that do.
- **Thickness:** 130, 11 and 6 parts cover 99, 73 and 51 percent at eye height. The low tile (half the pile and half the parts) looks the same as the default. Open 70 reads as fresh leaves on an old floor and costs about 0.9 ms against the default's 2.0. Open 55 meets the colour mix with no tint, the first tile to do so, and reads as a patchwork.
- **The sticks:** out of the baked tile and into the grass system as their own variety, size 0.6 to 1.3 with a random turn. No two look like copies, and the same fork still shows, since the project holds one stick scan.
- **The pull by distance:** no pull to 8 m, a full pull at 16 m. The far band's colour gap halves (5.91 to 2.77) and the green band at the field's end is gone, with the near leaves untouched.
- **Evidence:** gates on the committed heads, `7887cc5` (`PASS gate all (149.4s) - 1112 tests, 15 skipped, lint clean`) and `d3b68fb` (`PASS gate all (135.7s) - 1118 tests, 15 skipped, lint clean`). The orchestrator read the numbers from the results files and looked at all four sheets. Frames: `.wt/gg/.runs/gg/block2h2/sheets/`.
- **Not verified:** any cost by the ab proof, the stick count by a tool, the cause of the pale patches under the open tiles (a guess: the lift's gain clips the surface's light pixels), and anything on the site.
- **Next:** the owner's look at the thickness sheets and the default pick, then the site step's scope from the facts under "Block 3: the site" in [[gg geometry ground]].

### Dec 7, early morning  The site step: the leaf floor is on a site level, and the grass step cannot rerun alone

- **What happened (D-072):** the owner picked open 70 with the pull by distance and gave the go for the site step, with its settings left to the orchestrator and every value kept easy to change. A prep builder with no Unreal, then one Unreal builder from the main checkout.
- **Built:** the leaf tile is the grass step's leaf litter source, one swappable file beside the scans. It is placed by the package's own leaf litter cover map, so the layer reads light, wet and slope from its first build. The tile recipe moved into the build plugin, its one home. Ten tuning names set the variant, densities, cull, sticks and pull for one build by `--tuning`. The table's forest floor takes the measured 0.154.
- **The level:** `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`, 92,020 trees, built in 407.5 s. At eye height the near 15 m is real leaves and the shade is dark, not black. From 10 m up little shows, since the tiles end at 12 to 20 m.
- **The fault:** a rerun of the grass step alone is refused, because its old grass types stay on disk while the level's material points at them. So the tweak proof failed three times and the builder stopped. The level is left at half the tile density by one of those tries.
- **The package:** fetched and processed again in the lane worktree. The image server timed out five times, so the same site's image of 2026-11-27 was reused, its site hash equal to the fresh slots'.
- **Evidence:** gates on the committed heads, `f6ccb90` (`PASS gate all (156.9s) - 1128 tests, 15 skipped, lint clean`) and `0ccef70` (`PASS gate all (177.0s) - 1140 tests, 4 skipped, lint clean`). `PASS validate hocking_hills - 56 checks, 51 passed`. Frames: `.wt/gg/.runs/gg/block3/frames/`. The card peaked at 7,265 MiB, 535 under the stop.
- **Not verified:** the cost with trees on, any tweak read back from the engine, the pull overrides, the view from above.
- **Next:** the grass step loads its old type before it makes one, then the tweak proof and the cost read.

### Dec 7 to 8  The grass step reruns alone, and a read back that passed on a broken level

- **Built:** the grass step loads its grass types and its per level pull copies when they are already there, and makes them only when not (`asset_reuse.load_or_create`, five tests). At its end it drops the landscape's stored grass maps (`step_grass.flush_grass`). The maker command in the build's "make it" message now carries the rendering switch.
- **The fault found on the way:** the first rerun read back exactly right and drew wrong, tall tufts at eye height where the cover map says no grass. The landscape was still drawing from the earlier run's grass maps. A flush in the editor cured it, so the step now does it itself.
- **Proof:** three reruns in a row, each with a frame that passes the frames verb's black check and matches the whole build's frame: the defaults (110 s), half the tile density (109 s, a thinner floor by eye), the defaults again (110 s, read back 53.5 per 100 m2). The pull copies ran for the first time, twice (203 s and 206 s), by read back only.
- **Cost, trees on, eye height:** grass on 15.65 ms on the card against 15.69 off, so no gap above the noise, and 1.6 ms more on the render thread. Inside the 3 ms. One pair.
- **Evidence:** gate on the committed head `332821d`, `PASS gate all (171.1s) - 1145 tests, 4 skipped, lint clean`. Frames: `.wt/gg/.runs/gg/block3b/frames/`. The card peaked at 6,972 MiB.
- **Not verified:** which mesh the tufts were, a whole build with the flush in it, the pull copies by a frame, the check's repeat rules, the cost read's noise.
- **Next:** the owner's look at the level, then tuning.

### Dec 8  A realism look at the leaf level: the light first, then the ground's colour, then the understory

- **Asked:** the owner flew the leaf level, found it still lacking realism and asked what it is (D-073). A night run, with no Unreal: an editor the lanes did not start held the slot throughout.
- **Measured:** a new judge, the realism read (`tools/site2sim-ue/probes/rl_read.py`), sets a frame beside real photos of the same view and ranks the gaps. Against the site's own July photos the eye frame reads pure black 0.41 against 0.01, the ground's saturation 0.52 against 0.24, the stops from dark to bright 12.0 against 6.7, green at trunk height 0.057 against 0.36. A first reading from May photos of moist coves put the understory first. The second set corrected the order: the light, the ground's colour, then the understory ([[rl realism look]], [[Forest Realism Reference]]).
- **Causes found in the build:** one manual exposure set for open ground, and a trap that gave this level brightened ground without its exposure. Leaves that stay yellow green until 8 m. A tree table with canopy trees only. Ferns, forbs and moss in the package and not drawn.
- **Built, all behind names with the defaults unchanged, none run in Unreal:** the trap closed and an auto exposure mode with local exposure, bloom and a settable sun. Any cover group through the whole-site grass route. `--tuning` on `check` and `--ev100` on `frames`. The understory in the pipeline from the forest inventory's own Ohio tables ([[us understory]]): 318,608 stems of 2.5 to 12.4 cm at the inventory's count, 876 per hectare, in clumps around gaps, with packages at three densities.
- **Stopped with a finding:** the filled trees' even spacing (R 1.58 against 1.30 for detected trees) is set by the crown cap, not the gap window. A jitter moved R by 0.015.
- **Evidence:** gates run by the orchestrator: the read `PASS gate all (252.5s) - 1156 tests, 12 skipped, lint clean`, the light `(255.1s) - 1149 tests, 15 skipped`, the herb layer `(282.0s) - 1181 tests, 15 skipped`, the understory `(316.5s) - 1176 tests, 12 skipped`, and main after the last merge `PASS gate all (307.7s) - 1212 tests, 4 skipped, lint clean` (`23ae624`). Sheets: `.runs/realism/read0/contact_interior_eye.png` and `read1_summer/contact_interior_eye.png`.
- **What went wrong in the work:** the first diagnosis leaned on photos from one forest in one month and was stated too firmly. The check: the reference now holds the site's own summer photos and its own aerial image, and the read prints how many photos stand behind a band. A wrapped hue band was found the same way and fixed on a branch. The machine ran critically short of memory with an editor open and five heavy jobs at once, and two background jobs were stopped ([[Known]]).
- **Not verified:** everything in Unreal. No frame of any fix exists. The read's own fixes (`geometry-ground`, `4dcee4e`) have the builder's gate only and are not merged.
- **Next:** the Unreal queue in [[rl realism look]], once the slot is free.

### Dec 8  The trunk offset, and a verifier's four faults in the understory

- **Found by counting:** all 92,020 canopy trunks stand on the exact centre of a 1 m cell, and 228 detected trunks stand on a road or trail, where a crown hangs over it.
- **Read:** in two measured deciduous stands the crown sits 1.18 and 0.93 m from the trunk's base, downslope ([[Tree Lean and Trunk Offset]]). No lean distribution was found in print.
- **Built, off by default ([[tp trunk place]]):** each crown stays where the canopy shows it and its base moves by a drawn offset, mean 1.02 m, so the tree leans 2.9 degrees at the median. R goes from 1.58 to 1.42, trunks on a blocked cell from 228 to 10, on a whole metre from 92,020 to 1,015. No crown column differs on any row.
- **What went wrong:** the understory merged on the gate and a map, and the fresh verifier sent afterwards found 6,420 stems on ground over 45 degrees, 33 inside building outlines, and a height cap read from a square. The check: the fix's own verifier ran before its merge, and [[Known]] says so. Fixed, with the forest ground 3.5 percent smaller and 307,240 stems at the full count.
- **Evidence:** the verifier's script on the fixed package (`.runs/realism/understory_verify_fix.md`), steep stems 6,420 to 2. Gates by the orchestrator: trunk offset `PASS gate all (433.4s) - 1223 tests, 12 skipped`, the fix `(293.0s) - 1228 tests, 12 skipped`, main `PASS gate all (276.4s) - 1236 tests, 4 skipped, lint clean` (`4edc9a0`).
- **Not verified:** anything in Unreal. Whether a lean on every tree and a clump share of a quarter look right.
- **Next:** the Unreal queue, with its 13 poses made.

### Dec 29  The realism read's fixes merged, on a second dev PC

- **Merged:** hue on a circle, a ranking per view and the sun patch measure `fleck_share` ([[rl realism look]]). One unused table went out first.
- **Evidence:** main before it `PASS gate all (152.5s) - 1225 tests, 15 skipped, lint clean` (`ae0b411`), then `PASS gate all (152.3s) - 1233 tests, 15 skipped, lint clean` on `f59ad43`, exit 0, bare. Main was moved to that commit.
- **Found:** a fresh clone has no asset packs, no generated trees or tiles, no level and no reference photos, so the Unreal queue did not run ([[Known]]).
- **Not verified:** anything in Unreal. The 15 skips include the tests that need the downloaded site data.
- **Next:** the owner's pick of where the Unreal queue runs ([[Board]]).

### Dec 29  A second source for the aerial image, and the five packages made again

- **Built:** `naip_mirror`, the original NAIP tiles from a public mirror (D-074, [[1b fetch imagery]]). `naip_usgs` stays the default and now asks for smaller pieces, which has not brought a whole window through yet.
- **Evidence:** the gate on `15496f8`, its steps run side by side as ten filtered parts that add up to the whole: 1,244 tests passed, 15 skipped, lint clean, every part exit 0. The first site's image came through the mirror in 126 s.
- **The packages, on the second dev PC:** the base, the understory at 10, 30 and 100 percent and the trunk offset, in `sites/_packages/<base, u01, u03, u10, tp>/hocking_hills`. Each is `PASS validate hocking_hills - 58 checks`. Four at once took about 5.5 minutes and left 4 GB free.
- **Against the night run of 2026-12-08:** the same 92,020 canopy trees, and the same 91,005 moved trunks with a mean offset of 1.02 m. Understory stems: 30,538 (was 30,544), 91,891 (91,913) and 307,247 (307,240). The image's slightly different values are the likely cause, not proven.
- **What went wrong:** three guesses about the image's odd differences and the mirror's speed were wrong before the measure settled each.
- **Not verified:** anything in Unreal.

### Dec 29  The code is MIT licensed, and a cleanup lane starts

- **Decided:** MIT for the code (D-075).
- **Started:** lane [[cl cleanup]] on branch `cleanup` (D-076). Nothing merged.
