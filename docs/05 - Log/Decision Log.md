---
updated: 2026-11-27
---
# Decision Log

Newest last. A changed decision gets a new entry, and the old one is marked superseded, never deleted. Decisions are written in plain words. The owner's exact words are kept in private notes.

## D-001 Kickoff choices

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** build mode, with two session modes. On loop, agents build autonomously for rapid iteration. At the desk, the owner wants to understand how it is being built ([[How We Work]]). Commits are lowercase and casual with no co-author line. Push is allowed after a secrets scan. The vault is `docs/`, and the spec and research docs live in `docs/01 - Spec/`.
- **Challenged:** nothing.
- **Left out on purpose:** teach mode.
- **Fallback:** none needed.

## D-002 A generic verification loop, with MCP tools

- **Status:** required by the owner, 2026-11-27. The design is in [[Architecture - Approaches]].
- **What was decided:** the project gets a solid verification loop, and it is built generic enough to reuse in other Unreal projects. An extensive set of MCP tools is part of the loop, not an extra.
- **What it changes:** the gate is built before any feature, as a kit with no Site2Sim names in it. The project's own checks plug into it.
- **Challenged:** nothing.
- **Left out on purpose:** where the kit lives outside this repo.
- **Fallback:** lift the harness script from the owner's earlier Unreal project, DEEP.

## D-003 The language split is chosen for agent iteration

- **Status:** asked by the owner, 2026-11-27. A recommendation is written and the pick is open ([[Architecture - Approaches]], call 1).
- **What was decided:** Blueprint, C++ and Python are each given a job by how fast an agent can change, run and prove something in them, not by habit.
- **Challenged:** nothing yet.
- **Left out on purpose:** nothing.
- **Fallback:** none needed.

## D-004 Modular, so an idea is an MVP and then a decision

- **Status:** required by the owner, 2026-11-27.
- **What was decided:** the codebase stays modular enough that an idea can be built as a small MVP, verified, and then kept or dropped without tearing anything apart. Trying several implementations quickly is a deliberate use of agents.
- **What it changes:** every pipeline stage and every Unreal build step is a slot with swappable modules, one file each. A variant run changes one slot, the gate runs the same checks on both, and the owner picks on numbers and frames ([[Architecture - Approaches]], "Modules: slots and providers"). The [[Board]] keeps an experiments table.
- **Challenged:** nothing. One stated limit: the site package schema does not change casually, because it is the seam every module relies on.
- **Left out on purpose:** a plugin framework or automatic module discovery. A plain registry with one line per module is enough.
- **Fallback:** none needed.

## D-005 The repo is public and stays generic

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** nothing personal and no employer reference goes in the repo. The content stays generic.
- **What it changes:** the docs say "the owner". Decisions are paraphrased here and the exact words stay in private notes. Machine details, account names and local user paths are left out. Commits use a GitHub no-reply address. The first commit was rewritten before the first push, so the remote history never held the removed text. A local pre-push hook scans outgoing commits against a private term list.
- **Challenged:** nothing.
- **Left out on purpose:** making the repo private. That stays the owner's option.
- **Fallback:** make the repo private.

## D-006 Set up dependencies, and keep a real flight as example data

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** set up the project's dependencies, and add a data folder holding real drone footage with sensor data to use as an example.
- **What it changes:** `uv` manages the Python environment (call 3 of [[Architecture - Approaches]]). `data/` holds downloaded example flights and is ignored by git. Each example has a small manifest with its source and license.
- **Challenged:** nothing.
- **Left out on purpose:** updating Visual Studio. It is a large install on a nearly full system drive and was not named.
- **Fallback:** a plain venv with pip.

## D-007 Landscape first, and the second round of answers

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:**
  1. Start with mostly natural landscape. Houses and urban scenes are harder and come later.
  2. The C++ module is removed from the project for now.
  3. The verification kit is built on Epic's own agent tools.
  4. No flight stack yet. PX4 is the likely one.
  5. The desk and loop modes are confirmed as a standing rule.
  6. The full Zurich dataset is not downloaded. It is one flight through the same city streets, so it adds no new environment.
- **What it changes:** the first site is a natural US landscape with 1 m lidar terrain. Buildings and roads drop to simple stand-ins for a later slice. The Unreal project is Blueprint-only again and was committed as a baseline. Lane 0b is unblocked. The next flight log reader is PX4's log format.
- **Challenged:** nothing. The research points the same way ([[Architecture - Approaches]], "Landscape first").
- **Left out on purpose:** an urban first site, and the Zurich replay demo.
- **Fallback:** the Zurich sample stays in `data/` as an urban example for later.

## D-008 Assets come from Megascans, found through the Fab library

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** Megascans is the starting asset source, since the library is free to the owner, and Fab library search is the workflow for finding and adding assets.
- **What it changes:** assets are searched and installed through the engine's Fab toolset, which exposes library search and install as MCP tools on a running editor ([[Landscape Look]]). They land under `ue/Content/Fab`, which stays outside git like every third-party pack. Ground textures that must live in this public repo come from CC0 sources.
- **Challenged:** one point is flagged, not blocked. The Fab license text the research could read has no clause on machine learning or synthetic data. The claim that Megascans may be used to train AI models rests on a press quote of a vendor announcement. It matters only if rendered images are later used as training data.
- **Left out on purpose:** buying assets.
- **Fallback:** the engine's own sample trees from the Procedural Vegetation Editor, and CC0 assets.

## D-009 Where C++ comes back, and build tools

- **Status:** recommendation given on the owner's request, 2026-11-27. The owner is fine with setting up build tools.
- **What was decided:** C++ is worth it in three places only: runtime sim code (the drone, its sensors, the flight stack bridge), single engine gaps that Python cannot reach, and build-time hot loops that measuring shows are too slow. Everything else stays in Python ([[Architecture - Approaches]], call 1).
- **What it changes:** when the first of those arrives, C++ comes back as a plugin with a runtime module and a small editor module, not as a project game module. Visual Studio 2022 needs to be at 17.14 with the C++ game workload and the Windows 11 SDK 26100 before that.
- **Challenged:** nothing.
- **Left out on purpose:** doing the Visual Studio update now. Nothing in the landscape slice needs it.
- **Fallback:** none needed.

## D-010 Go on three lanes, and no frame-rate limit yet

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** a go for lane 1a (grid maths), lane 0b (the Unreal kit) and experiment x2 (assets through Fab). The owner asked why collision matters when the work is only an environment.
- **What it changes:** the frame-rate target is dropped as an open question. Frame time is measured and recorded with no pass or fail limit until the sim slice sets one. Collision stays as it comes: free on the landscape, a per-asset switch on scatter.
- **Challenged:** nothing.
- **Left out on purpose:** a perf gate.
- **Fallback:** none needed.

## D-011 A night on loop

- **Status:** decided by the owner, 2026-11-27, before going offline.
- **What was decided:** keep going unattended. Set the architecture up for the long term with good enterprise practice, think about how the project evolves, research what exists and what works for each stage (Mesh Terrain as a way to fill gaps, third-party software, the validation loop), use agents at fitting effort, and leave a note on what to look at.
- **What it changes:** loop mode for the night ([[How We Work]]). Inside the go: lanes 1a and 0b, the landscape probe that belongs to 0b, experiment x2 if the Fab toolset is already signed in, research, the long-term architecture, and repo setup that is documentation or checking (a README, continuous integration for the gate).
- **Challenged:** nothing.
- **Left out on purpose:** lanes 1b to 1d, 0c and 2, which wait for the first site and a go. Any install, the Visual Studio update, a license for the repo, anything that costs money.
- **Fallback:** none needed.

## D-012 The Android file server plugin is off in the project

- **Status:** taken on the night loop by the orchestrator, 2026-11-27. Open to the owner's review, because it edits the owner's project file.
- **What was decided:** the `AndroidFileServer` plugin is turned off in `ue/Site2Sim.uproject`.
- **Why:** every engine run rewrote a tracked engine config file with a security token for that plugin. The file was dirty after each run, and one careless commit would have published the token in a public repo. With the plugin off the engine stops writing it. That was proven in a worktree before it was applied.
- **Challenged:** nothing was asked first. It was taken because it removes a standing risk and is one line to revert.
- **Left out on purpose:** Android support. The project is a desktop simulation.
- **Fallback:** turn the plugin back on and keep the token out of git some other way.

## D-013 The owner's note on PCG and wind

- **Status:** noted by the owner during the night loop, 2026-11-27. The reading below was the orchestrator's and was wrong: the owner meant PVE, see D-016.
- **What was decided:** the owner likes the control the PCG framework gives, and likes newer engine features that act on what it places, such as wind simulation.
- **The reading:** the note was short. It is read as the PCG framework. The Procedural Vegetation Editor (PVE) is itself built as a PCG graph, so the research covers that reading too ([[PVE and Wind]]).
- **What it changes:** PCG stays the one placement framework. Wind becomes a designed part of the level: one wind vector with one owner, feeding the foliage now and the drone's physics later. Wind in 5.9 only moves skinned instances, so trees that sway have to be skeletal meshes placed by PCG's Skinned Mesh Spawner. That points to trees grown with PVE. Experiment x4 is queued on the [[Board]].
- **Challenged:** PVE and the wind plugin are both experimental, and the wind plugin describes itself as extremely experimental. Wind needs DirectX 12. A script probably cannot set a tree's height or seed, so height bands may have to be made by hand once, or through a small C++ helper.
- **Left out on purpose:** enabling the two plugins in the project now.
- **Fallback:** static library trees, with no wind from this system.

## D-014 The long-term architecture

- **Status:** proposed by the orchestrator on the night loop, 2026-11-27, as asked in D-011. It is the working target until the owner changes it.
- **What was decided:** [[Architecture]] is the target design. Four things stay stable: the site package schema, the slot interfaces, the record formats, and the names of commands and tools. The manifest gains a provenance block, a hash for every input and output, and a source, license and credit line per layer. Rasters are cloud-optimised GeoTIFF, vectors are GeoParquet or GeoJSON. [[Roadmap]] orders the work along the spec's milestones. [[Third Party]] lists what to lean on and what to leave.
- **What it changes from the first design:** ground masks come from rules on aerial imagery, canopy height and terrain, with a 30 m vegetation map as the prior, and the 10 m land cover map drops to a fallback. Water, grass, wind and tree assets become slots of their own. The flight stack becomes a side track.
- **Challenged:** the side track splits the spec's milestone 2 demo ("fly it in SITL") into a camera path first and the flight stack later, because the bridge needs compiled code and PX4 needs Linux or WSL2. The spec is the owner's, so this stays a proposal.
- **Left out on purpose:** the full OGC CDB layout, any hosted service, automatic module discovery, an AirSim fork.
- **Fallback:** [[Architecture - Approaches]] as it stood.

## D-015 The validation design

- **Status:** proposed by the orchestrator on the night loop, 2026-11-27, after the owner named the validation loop as a big deal. It is the working design until the owner changes it.
- **What was decided:** [[Validation]]. Verification, validation and acceptance are three separate things. Validation is a ladder of six rungs, and each rung compares the build with something the build did not use. A check goes through four stages and gates a build only after it has gone green on the true site and red on an injected fault. Thresholds come from measurements, and only the owner loosens one.
- **What it changes:** the report format and the check registry are built with stage 1, before the first real site package. Acceptance data is kept where a builder cannot read it.
- **Challenged:** one honest limit. No open data can measure the true accuracy of 1 m lidar terrain. The checks catch gross errors, and the accuracy figure is inherited from the source.
- **Left out on purpose:** image-similarity scores as gates. They are logged as information.
- **Fallback:** the L0 to L6 checks alone.

## D-016 The first site, PVE, and generation only

- **Status:** decided by the owner, 2026-11-27, after the night loop's report.
- **What was decided:**
  1. The first site is Hocking Hills, Ohio.
  2. The wind note (D-013) meant the Procedural Vegetation Editor, the PCG for vegetation. The owner likes the control it gives, and that new engine features such as wind can act on what it grows.
  3. No flight stack for now. The work is pure generation of the environment, and drones stay out of the project for the time being.
  4. The owner will sign in to Fab.
  5. A go for the tools lane (0c).
- **The reading:** picking the site and saying to continue is read by the orchestrator as the go for the data lanes 1b to 1d, which waited on the site only. Experiment x4 and D-012 were not answered, so both still wait.
- **What it changes:** stage 1 starts on Hocking Hills ([[1b fetch]]). PVE is the first choice for tree assets, with library meshes as the fallback, and experiment x4 still has to prove it. The flight side of the [[Roadmap]] is parked with its experiments: the PX4 spike, the other flight log readers, the replay rung of [[Validation]]. Stage 2 ends with a camera path, not a flight. The spec still says "fly it in SITL", and the spec is the owner's to change.
- **Challenged:** nothing.
- **Left out on purpose:** removing what is already built for flights. The flight log slot and its first reader stay, unused. The public wording of the README is an open question on the [[Board]].
- **Fallback:** none needed.

## D-017 The contract calls of stage 1

- **Status:** taken by the orchestrator at the desk on 2026-11-27, while lanes 1b and 1c were built. Each is small on its own, and together they fix names other code now relies on, so they are logged. Open to the owner's review.
- **What was decided:**
  1. **One fetch module is one source and one record.** Two sources are two slots. The slots are `elevation`, `imagery`, `canopy`, `biome`, `forest_type`, `hydrography` and `vectors`.
  2. **A raw record is tied to the site, not to the request.** It holds a hash of the site's geometry (id, centre, radius, pitch, margin) and the module that made it. Adding a layer to a request leaves the earlier windows valid.
  3. **The package contract is at version 0.1.0.** Its folders are `raw/`, `layers/`, `unreal/` and `validation/`, with `site.json` beside them. The field names are in [[1c package]]. A new optional field is a minor bump. A rename or a removal is a major bump with a Decision Log entry.
  4. **The verbs** are `fetch`, `process` and `validate`, with `report` being built.
  5. **Heights stay in the source's vertical datum,** NAVD88, with no geoid step until something brings ellipsoid heights.
  6. **The step between the sources' NAD83 grids and the site frame is PROJ's default,** a zero shift stated at 4 m. The manifest says so. How far off the layers really are is measured, not assumed (rung V2 of [[Validation]]).
  7. **A request for a public example site lives in `examples/`,** and a small golden site lives in `fixtures/sites/`. The ignore rules for `sites/` and `cache/` cover the repo root only.
  8. **Requests to outside services carry a generic client name,** with no project name and no contact details.
- **Why now:** each of these was the first of its kind, and the second builder had to follow the first.
- **Challenged:** point 2 replaced the first design within the day. A record tied to the whole request orphaned every window as soon as one layer was added, and the package builder's own check caught it.
- **Left out on purpose:** a precise datum shift with grid files, a finer imagery grid, and any choice between two sources of the same thing, such as the two sets of water outlines.
- **Fallback:** none needed. Every name can still change through a version bump while nothing outside this repo reads a package.

## D-018 Trees: found where the data shows them, filled where it cannot

- **Status:** taken by the orchestrator at the desk on 2026-11-27, when lane 1c step 3 stopped on its own stop clause. Open to the owner's review, because it decides how dense the forest reads.
- **What was measured first:** the canopy map supports about 16,000 tree tops on the first site, 43 per hectare of canopy, with a median spacing near 10 m. It is a smooth model in whole metres, and a third of its canopy cells sit on flats, so neighbouring crowns merge. Dropping the smoothing gives 35,000 tops, many of them made from noise.
- **What was decided:** the tree table holds two kinds of tree, marked apart. Detected trees are the tops the canopy map really shows. Filled trees are added inside canopy until the stand reaches a target density, placed with a seeded minimum spacing, never on a road, a building or water, and never taller than the canopy map says. The target is tuning data per forest type group. It starts at 130 canopy trees per hectare.
- **Why:** a forest that reads as forest needs more stems than a 1 m canopy model can resolve, and invented trees should say they are invented. Any later check against measured canopy can then judge the two kinds separately.
- **Challenged:** the 130 per hectare is the orchestrator's figure from general knowledge of eastern hardwood stands. No source was opened for it. It is a starting value to be changed by looking and, later, by lidar (rung V4 of [[Validation]]).
- **Left out on purpose:** small trees and the understory. They belong to the engine's scatter step, driven by the ground masks.
- **Fallback:** detected trees only, with the count floor lowered.

## D-019 Merge the report page, and go on the terrain level

- **Status:** decided by the owner, 2026-11-27, after the stage 1 report.
- **What was decided:** the report page is merged. A go for lane 2a, the real terrain in a level.
- **What it changes:** `report` is the fourth verb on main. Stage 2 of the [[Roadmap]] starts with its first step: one command builds the Hocking Hills terrain and its paint layers in a level, and a second process reads it back ([[2a terrain level]]). It is the first real-size landscape.
- **Still open from the same list:** the ground surfaces and the tree density (D-018), who labels points for rung V3, the PVE and wind experiment (x4), the Android file server plugin (D-012), the README's wording, and the Fab sign-in.
- **Challenged:** nothing.
- **Left out on purpose:** a material, trees and sky in the level. They are later steps.
- **Fallback:** none needed.

## D-020 The asset step may save what it imports

- **Status:** decided by the owner, 2026-11-27, after experiment x2.
- **What was decided:** an asset step may save the assets it imports from the owner's library into the owner's project, under `ue/Content/Fab`.
- **The reading:** the owner answered yes to two questions asked together: this one, and whether to start the PVE trees and wind experiment. The yes is read as the answer to this one, the plain yes or no question. The experiment's go is asked again.
- **What it changes:** Megascans scans, which import into the editor's memory only, can be kept ([[x2 fab assets]]). The folder is ignored by git, so nothing third-party is published. A second pass of the experiment installs the two scans again with a save, and picks a tiling forest floor surface. It waits for the Unreal slot.
- **Challenged:** nothing.
- **Left out on purpose:** saving anything else in the owner's project. Maps and assets the owner made stay untouched.
- **Fallback:** none needed.

## D-021 Go on the PVE trees and wind experiment

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** a go for experiment x4.
- **What it changes:** the experiment starts from the Megaplants oak pack that experiment x2 installed, a ready PVE asset with wind settings and four skeletal trees, instead of growing a tree by script. Its scope and what decides it are in [[x4 pve trees and wind]]. It turns on two experimental plugins on its own branch only. It runs after lane 2a, since both need the one Unreal slot.
- **Challenged:** nothing. The plugins are experimental, and one of them calls itself extremely experimental (D-013).
- **Left out on purpose:** turning the plugins on in the owner's project. That is decided after the numbers.
- **Fallback:** static library trees with no wind from this system (D-013).

## D-022 Physically accurate, maps as bounds, and a closer layer next

- **Status:** decided by the owner, 2026-11-27, after seeing the first terrain level.
- **What was decided:**
  1. **Physically accurate, and metric.** A level keeps real heights and real sizes. The first level opened with its view under the ground, because its origin is at height zero and the terrain is 218 to 326 m above it. The answer is a proper start above the ground, not a shifted level.
  2. **Map data sets bounds. It is never projected onto the geometry.** The aerial image and the map layers decide where things go. The ground's materials come from real assets, placed inside those bounds.
  3. **A closer layer is wanted next.** A recreation from a height map alone may not be good enough. The owner wants to go a layer further and use imagery from closer to the ground, from low drone flights and from cars, to make better recreations.
  4. The current implementation carries on meanwhile.
- **What it changes:** two hard rules go into the project's instructions and into [[Architecture]]. The flat colours in the first terrain frames are a debug view of the masks, and are labelled so. The ground material lane uses library surfaces chosen by mask, as planned. The scan layer, stage 5 of the [[Roadmap]] and unresearched until now, gets its research pass at once, and then an approaches note for the owner's pick.
- **Challenged:** one point is raised, not decided. A patch reconstructed from photographs carries a texture made from those photographs. Whether that counts as projecting imagery onto geometry, or is the point of a scan, is a question for the approaches note.
- **Left out on purpose:** starting any build of the closer layer. It is research first.
- **Fallback:** none needed.

## D-023 The terrain level is fine for now, with a detail pass noted for later

- **Status:** decided by the owner, 2026-11-27, after looking at the terrain frames.
- **What was decided:** the terrain level is fine for now, so lane 2a may merge. The owner finds the terrain low in resolution, and wants a geometry pass noted for later, with erosion as the example.
- **What it changes:** the look at the frames that lane 2a waited for is given. A terrain detail experiment goes on the [[Board]].
- **Challenged:** one tension is written into the experiment, not decided here. The terrain is one measured height per square metre, and the owner's own rule is that things stay physically accurate (D-022). An erosion simulation moves the ground to where it never was. So the experiment has to add detail finer than the data without moving the measured surface, or say plainly where it does.
- **Left out on purpose:** doing it now.
- **Fallback:** none needed.

## D-024 Learn dense PCG from Epic's shipped sample projects

- **Status:** noted by the owner, 2026-11-27, while experiment x4 was running.
- **What was decided:** the project should learn from real shipped sample projects, with the City Sample and the Electric Dreams Environment named, for how PCG works in a real dense environment. The current work carries on.
- **The reading:** a new research source, not a change of plan. A read-only research pass on those samples was started at once, in parallel with x4, since it needs no Unreal.
- **What it changes:** the PCG research so far came from the engine source and small examples ([[UE 5.9 PCG Scatter]]). A new note, [[PCG in Dense Sample Projects]], says how the samples build and run a dense world and what each of the plan's claims looks like against them. It feeds the tree placement after x4 and the scatter step.
- **Challenged:** nothing. One point is left for the research to settle: which of the named samples is built with the PCG framework itself, and which with other tools.
- **Left out on purpose:** downloading either sample. They are large, and an install is the owner's call. Building anything from the note before the owner has seen it.
- **Fallback:** none needed.

## D-025 The shader cache should hold between launches

- **Status:** noted by the owner, 2026-11-27. Not urgent, to be noted. Nothing is changed yet.
- **What was noted:** the project seems to compile its shaders again on every launch. They should be cached.
- **What was found the same evening:** the engine keeps its local cache in the user profile on the system drive, and that drive is nearly full. The x4 builder saw 0.25 to 1.1 GB free during its run, and the orchestrator read about 7 GB free after it. Two of x4's editor logs hold 535 cache writes refused with "Insufficient Storage (507)", and the cache folder was down to 434 MB. With the cache pointed at a folder inside the worktree, x4's starts fell from a compile of 15 to 25 minutes to 33 to 101 s ([[x4 pve trees and wind]]). The owner's own launch that evening had no refused write in its log when it was read, so for that launch the cause is likely, not proven.
- **The options, for the owner's pick:**
  1. Free room on the system drive. It removes the cause, and the page file needs the room too: one x4 editor died because it could not grow.
  2. Point the engine's local cache at the data drive for this user, with the engine's own environment setting. One cache for every Unreal project on the PC.
  3. Keep the cache inside this repo, in `ue/DerivedDataCache`, which git already ignores, for the kit's runs and the owner's launches alike. It fits the rule that caches stay inside the repo folder. It needs a project setting whose exact form has not been looked up, so it starts as a small experiment.
- **Recommended:** 1 now, and 3 as the lasting fix.
- **Challenged:** nothing.
- **Left out on purpose:** changing any setting on the PC or in the owner's project before the pick.
- **Fallback:** the kit sets the cache folder for its own runs only, as x4 did.

## D-026 Room on the system drive, and a sample that was on the PC all along

- **Status:** decided by the owner, 2026-11-27, as the pick on D-025.
- **What was decided:** option 1 of D-025. The orchestrator frees room on the system drive by clearing the obvious things. The owner would rather keep that drive clear.
- **What was done:** only things that rebuild themselves were deleted: temporary files older than a day, two package download caches, old crash dumps and a year-old code index cache. Free room went from about 8 GB to about 26 GB. Nothing of the owner's own was touched, and no program was stopped.
- **Found on the way:** the Electric Dreams sample is on the dev PC after all, 54 GB in the launcher's download cache, in its version for engine 5.5. The research note of D-024 said neither sample was on the PC. That is corrected in [[PCG in Dense Sample Projects]].
- **What it changes:** the shader cache has room to write again. Whether launches now keep their shaders is not checked yet: it needs two launches by the owner, or a look at the next editor log. The larger things on that drive are the owner's to pick, and the list stays in private notes, not in this repo.
- **Challenged:** nothing.
- **Left out on purpose:** deleting or moving anything a person downloaded or installed, turning off hibernation, and moving the page file. Each is a pick for the owner.
- **Fallback:** options 2 and 3 of D-025 still stand if the drive fills again.

## D-027 The x4 scripts go onto main, with the switch off

- **Status:** decided by the owner, 2026-11-27, who asked for things to be merged into main.
- **What was decided:** what is left on a branch goes onto main.
- **The reading:** the only work not on main was experiment x4's branch. Its scripts went onto main. Its two plugin entries in the project file did not. They are the switch for an experimental feature, and three things say it stays off until the owner says "plugins on": the project's rule that experimental features are off by default, D-021, which left that call for after the numbers, and the fact that the terrain build and its check have not been run with the plugins on. The owner's editor was open, so that run could not be made.
- **What it changes:** `tools/site2sim-ue/x4/` is on main. The scripts need the two plugins and the Nanite foliage setting, so they run only on a branch that turns those on. The branch `pve-wind` keeps the switch and the builder's own commits.
- **Challenged:** merging the switch as well. Said to the owner with the reasons above, and offered as a one-word yes.
- **Left out on purpose:** the plugin entries, and the Nanite foliage project setting.
- **Fallback:** dropping the experiment is deleting the folder.

## D-028 The PVE and wind plugins are on in the owner's project

- **Status:** decided by the owner, 2026-11-27, with the words "plugins on", after D-027.
- **What was decided:** the two experimental plugins of experiment x4, the Procedural Vegetation Editor and DynamicWind, go on in the project file on main, with the Nanite foliage project setting the trees need.
- **What it changes:** `ue/Site2Sim.uproject` gains two plugin entries and `ue/Config/DefaultEngine.ini` gains `r.Nanite.Foliage=1`. The x4 scripts on main can now run in the owner's project. The project's rule says experimental features are off by default: this switch is on by the owner's own decision.
- **Proven before the push,** with the plugins on, in the owner's project:
  - `PASS uekit run (28.7s) - plugins loaded, r.Nanite.Foliage 1, foliage supported True`
  - `PASS s2sue build (61.0s) - built /Game/Sites/hocking_hills/hocking_hills (step_terrain, step_sun, step_start, step_preview_material)`
  - `PASS s2sue check (39.5s) - player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`
  - `PASS gate all (69.4s) - 384 tests, lint clean`
- **Challenged:** the orchestrator held the switch back until the terrain build and its check passed with it on.
- **Left out on purpose:** placing trees in the site's level. That is a build step still to be designed, after the owner's pick on x4.
- **Fallback:** take out the two entries and the one setting line.

## D-029 The trees look good, and too alike

- **Status:** said by the owner, 2026-11-27, after opening the x4 test levels with Nanite foliage on.
- **What was said:** the trees and their assets look good. The trees look a bit too similar, so the project may need to play with growing vegetation in PVE. The next tasks carry on.
- **The reading:** PVE trees stay the route for trees. Variety is a new experiment, queued, not started. The second asset pass is next, as planned.
- **What it changes:** an experiment on tree variety goes on the [[Board]]. What x4 already found bears on it: the pack has four whole trees, a script can change a tree's height through the graph's Scale nodes, and setting the grower node's seed from a script gave an identical tree ([[x4 pve trees and wind]]). So variety has to come from somewhere a script can reach, and finding where is the experiment's first job.
- **Challenged:** nothing.
- **Left out on purpose:** starting it now, and other species.
- **Fallback:** the four pack trees with yaw, scale and height bands, as placed in x4.

## D-030 Ground surfaces come from the whole free Megascans catalog

- **Status:** decided by the owner, 2026-11-27, as a pushback on the result of the second asset pass.
- **What was said:** the Megascans catalog on Fab has plenty of dirt and ground surfaces.
- **What had gone wrong:** the orchestrator had scoped the pass to the owner's own library, reported four paint layers as having no surface, and told the owner that adding surfaces to the library was the owner's step. Both were wrong. The Fab tool's own description says a free listing installs straight from a marketplace search and does not need to be in the library. Checked the same evening on one surface: free under both license tiers, and not a limited-time offer. The public searches had also returned a full page of free surfaces for every query, with more pages behind.
- **What it changes:** a new pass, x2c, searches the whole free catalog for all seven paint layers, installs two candidates per layer and frames each at its real scan size, which the listing's description gives. The Board's ask to add four surfaces by hand is withdrawn. Each surface's record keeps its link, its free licenses and whether it forbids AI training, which bears on D-008.
- **Challenged:** nothing. The pushback was right.
- **Left out on purpose:** anything not free, limited-time offers, packs and plugins.
- **Fallback:** the library's own surfaces, framed in x2b.

## D-031 Depth in the ground material, and ground scatter from Megascans

- **Status:** said by the owner, 2026-11-27, while the surface pass x2c was running.
- **What was said:** Unreal has features that give a material depth, and the project may want to use them. Grass, rubble and the like will be extremely important, and Megascans should have a lot of them.
- **The reading:** two directions for the ground, not a change of plan. The ground material should use the height map each Megascans surface ships with, not only colour and normals. And the ground needs scattered 3D assets on top of it, picked from Megascans the same way the surfaces are.
- **What it changes:**
  1. The ground material lane gets a depth step. The routes to compare, cheapest first: blending layers by their height maps, a parallax effect in the shader, and real displaced geometry on a Nanite landscape. None is run yet, and what 5.9 offers for each has not been checked in the engine. The terrain detail experiment on the [[Board]] already names the material as one of its routes (D-023), so the two are joined there.
  2. An asset pass for ground scatter is queued behind x2c: grass, ground plants, forest debris, rubble and small rocks from the free Megascans catalog, shortlisted per paint layer and framed.
- **Challenged:** one rule holds for the depth step. A level stays physically accurate (D-022): displaced geometry may add detail finer than the 1 m data, but the measured surface and the collision that a check reads must not move.
- **Left out on purpose:** building the ground material or the scatter graph now. Both wait for the owner's pick of surfaces.
- **Fallback:** a flat-shaded material with normals only, and no scatter.

## D-032 Build the scatter on what Electric Dreams already does

- **Status:** said by the owner, 2026-11-27, while the ground scatter pass was running. The current work carries on.
- **What was said:** this is where an advanced PCG project like Electric Dreams is useful: to make a realistic, dynamic environment, change it so it represents the real place, and expose the right parameters to tweak.
- **The reading:** a direction for the scatter step, on top of D-024. Do not design the ground scatter from nothing. Read how the Electric Dreams graphs place a dense forest floor, take that structure, feed it from the site package (the paint layers and the tree table) in place of its hand-made inputs, and keep a small set of named parameters a person can turn.
- **What it changes:** reading the Electric Dreams PCG graphs moves from "go or later" to the next lane after the asset passes. The sample is on the dev PC, split by a cancelled move: about 26 GB still in the launcher's cache and about 29 GB on the data drive, with its project file on the data drive. It has to be whole in one place before an editor can open it. The reading itself is a new experiment: the kit only knows this repo's project, and the sample is made for engine 5.5.
- **Challenged:** one rule holds. Map data sets bounds (D-022): the sample's graphs decide how things are placed inside an area, and the site package decides where the areas are. The first research pass also found that the samples bake in the editor, so "dynamic" here means driven by parameters and rebuilt, until a runtime route is shown to work.
- **Left out on purpose:** moving the owner's half-moved sample, and starting the reading, before the owner says go.
- **Fallback:** a plain graph of our own that reads the paint layers ([[UE 5.9 PCG Scatter]]).

## D-033 Three gos: the Electric Dreams graphs, the six surfaces, the ground material

- **Status:** decided by the owner, 2026-11-27, at the end of the session, as answers to three asks.
- **What was decided:**
  1. A go to read the Electric Dreams PCG graphs (D-032), and the orchestrator finishes the sample's move to the data drive.
  2. Yes to the six picked ground surfaces ([[x2c megascans ground surfaces]]).
  3. A go for the ground material lane, with depth from the surfaces' height maps (D-031).
- **What it changes:** two lanes can start: x10, reading the sample's graphs, and lane 2, the ground material on the real landscape. Both need the one Unreal slot, so they run one after the other. The rock layer still has no surface: the ground material lane tests rock candidates on a real slope.
- **Challenged:** nothing.
- **Left out on purpose:** the second pass of x4, tree variety and the lidar canopy check. Each still waits for its own go.
- **Fallback:** none needed.
- **Done the same evening:** the move is finished. 21,808 files and 25.6 GB went across with none failed, the copy in the launcher's cache is gone, and the sample is whole on the data drive at 54.2 GB.

## D-034 The ground material merges, rock b, and three notes on the look

- **Status:** decided by the owner, 2026-11-28, after looking at lane 2b's frames.
- **What was said:** the ground material looks good in the frames and is solid for now, so it merges. Rock candidate b looks better. Most of the displaced frames do not look good, the gravel one looks pretty good and is worth playing with. Unreal has many material blending features for realism and the project should use them, for example against the repeat of tiled surfaces. The edge between the grass and the leaves is harsh. The geometry does not look great: the owner wants to go into the World Partition level and enhance its detail, perhaps with something from Landscape mode, and is not sure how. It may all look better once the layers on top are there.
- **The reading:**
  1. Lane 2b merges ([[2b ground material]]).
  2. Rock b, the Rock Cliff scan, is the rock layer's surface.
  3. Displaced geometry stays behind its switch, off. Tuning it is a queued experiment. Four of the displaced frames came from a first try at the wrong scale, which is why they look bad.
  4. A material blending pass is queued: hiding the tile repeat, softer edges where layers meet (grass against leaves is the named case), and what else the engine's blending offers.
  5. Geometry detail added by hand is a new direction, not started.
- **Challenged:** two things on the geometry. A generated level is a build output and a rebuild clears it, so hand work needs a home that a rebuild keeps. And the measured surface must not move (D-022): hand detail belongs on its own landscape layer or in meshes on top, so the measured layer underneath can still be read back. The level is already a World Partition level with 64 landscape parts, so working on one area at a time is possible today.
- **Left out on purpose:** starting any of the three follow-ups. Each waits for a go. The scatter picks are still open ([[Scatter Step - Approaches]]).
- **Fallback:** the material as merged.

## D-035 The scatter graph is our own, the light uses the engine's best, and the data still decides

- **Status:** said by the owner, 2026-11-28, as an answer to the scatter picks and the light. Told to continue if there are no questions.
- **What was said:** for the scatter, leaning to approach B. For the light, use the engine's flagship features, Lumen and the like. MegaLights is probably not needed. It should still be based on the canopy map, the aerial imagery, and other video imagery where there is some.
- **The reading:**
  1. **Scatter, pick 1: B.** Our own small graph in the Electric Dreams shape, built by script ([[Scatter Step - Approaches]]).
  2. **The data still decides.** Read as a rule for the scatter and for the look in general: the engine's features add realism, and what goes where still comes from the site's data, the canopy map and the aerial imagery now, video imagery from the closer layer later (D-022). The owner's sentence could also be read as being about the light alone. This reading is the orchestrator's.
  3. **Light: a go for a lighting step** that uses Lumen for bounce light and reflections, with the sky, shadows and fog the engine offers, and an exposure the frame capture respects. MegaLights is for many local lights, and an outdoor site has one sun, so it is left out.
- **Taken as recommended, not confirmed:** grass through grass types from the ground material (G1), and the eight named parameters as listed. The owner answered pick 1 only and said to continue. Either can change with a word.
- **Still open:** whether a tree build step comes before the scatter (T1). It is a new lane, so it needs its own yes. Without one, the scatter's first cut uses the tree points alone and its frames show no trees.
- **Challenged:** nothing. One cost to watch: the project has ray tracing on, and Lumen with ray tracing takes video memory on the 8 GB card. The lighting step measures it.
- **Left out on purpose:** starting either lane in the session that logged this. A handoff was already written, so the next session starts them fresh, each with its lane note first.
- **Fallback:** the plain sun and sky from lane 2b, and a graph of our own without the sample's shape ([[UE 5.9 PCG Scatter]]).

## D-036 The speed of the Unreal runs counts

- **Status:** said by the owner, 2026-11-28, while lane 2c's builder was running. Not urgent: something to keep in mind.
- **What was said:** for the editor runs, speed is also important and should be considered. It is not the biggest deal now.
- **The reading:** how long a round of Unreal runs takes is a design input from here on, beside modular and proven. A round today is three process starts: a build of about 90 s, a read-back of about 47 s, and 15 frames in about 115 s ([[2b ground material]]). The sentence could also mean how fast the built level draws in the editor. That is the frame cost, which the kit cannot read yet ([[Known]]). The first reading is the orchestrator's.
- **What it changes:**
  1. Every lane reports the seconds of its runs before and after its change, and says so when a change makes a round slower.
  2. Lanes iterate on the smallest thing that proves the point: a fixture, then a patch, then the site. A step reruns alone by name.
  3. One experiment is queued on the [[Board]], with no go: one editor kept warm across build, read-back and frames, in place of a process start per verb.
- **Challenged:** one thing holds. Speed never buys a false green. A faster run still needs its exit code, its result file and its sentinel, and a frame still waits until the light has settled.
- **Left out on purpose:** any speed work now. No lane is re-scoped for it.
- **Fallback:** the runs as they are.

## D-037 Two fixes, then merge on the orchestrator's own proof

- **Status:** said by the owner, 2026-11-28 evening, after flying lane 2d's level in Play.
- **What was said:** the scatter level does not load in the editor without Play. It still looks a little artificial, which the owner puts down to using few assets. Make the fixes. Then: run on loop, verify it yourself, and merging to main is allowed.
- **The reading:** two fixes have a go. The scatter patch opens in the editor at eye height with at most one click. And the landscape's merged paint weights must match the package's masks, with a read-back of every weight, not 20. Lanes 2c and 2d may merge to main once the orchestrator has re-run the gate and the checks and looked at the level itself. The owner's look in Play stands in for the eyes before merge on these two lanes.
- **Challenged:** the orchestrator's read is that the scatter looks artificial mostly because there are no trees and no grass, more than because of the asset count. The forest floor clutter rings tree points with nothing on them, and the grass layer is bare.
- **Left out on purpose:** a tree build step. It is a new lane and the owner has not said yes to it. It waits on the [[Board]], recommended next. The same goes for grass on by default and more Fab assets.
- **Fallback:** the two lanes stay on their branches.

## D-038 Trees next, then grass and more assets, and the merge setting in the project

- **Status:** said by the owner, 2026-11-28 night, as the answer to the three calls in the loop's report.
- **What was said:** yes on everything, and continue.
- **The reading:** the three calls in that report. A go for a tree build step on the real terrain before the scatter goes site-wide. A go for grass on by default and more Fab assets for variety. A yes to the landscape merge setting in the project's config. "Everything" is read as those three, not the older calls on the [[Board]] (D-034's follow-ups, x4, tree variety, x7, the remote branches). That reading is the orchestrator's.
- **Done in the session that logged this:** `r.RDG.TransientAllocator=0` is in `ue/Config/DefaultEngine.ini` under `[SystemSettingsEditor]`. Only the editor reads that section (`SystemSettings.cpp`, `GetSectionName`), so a packaged game keeps the engine's default and the video memory it saves. The engine reads the value per render graph (`RenderGraphBuilder.cpp`), so a value set at startup holds. A gate test keeps it equal to the value the terrain step sets.
- **The order:** lane 2e, the trees, first, with its lane note before any build. Lane 2f, grass on by default and more assets, after it. One Unreal process at a time, so the two do not run side by side.
- **Challenged:** one cost to watch. With the allocator off in the editor, video memory goes up by an amount nobody has measured, and trees add more on the 8 GB card. Lane 2e reports peak video memory with the setting on.
- **Left out on purpose:** starting lane 2e in this session. A handoff was already written, so a fresh session starts it. The proof that a fresh editor reads the setting also waits: the owner's editor was open.
- **Fallback:** take the config line out. The build sets the variable itself either way.

## D-039 More tree variety, thicker trunks are fine, and the rules of nature as a layer

- **Status:** said by the owner, 2026-11-28 night, while lane 2e's Unreal half was running, after the two picks on the trees. Told to continue.
- **What was said:** the trees need more variety, from more assets or grown with PVE, which may be the way. Thicker trunks are fine, since the trees read thin and that may be wrong. On cliff edges: think about how nature does it. As a key part of generating, take the data, make deductions from it, then apply the rules of real nature as a layer on top.
- **The reading:**
  1. **The scale band widens to 0.75 to 1.6,** taken now. Thick trunks are fine and variety is wanted. Measured with a stand-in draw: oak A falls from 77% to about 43%, B 33%, C 18%, D 5%, median scale 1.29. 0.9 to 1.8 mixes more but puts leaves at up to 1.8 times their size. Sent to lane 2e's builder before its site build.
  2. **Variety from PVE is the direction for trees.** What a script can reach in PVE is researched first ([[PVE Tree Variety]]), then a lane note with its own go. More species from Fab are in the same research.
  3. **Nature's rules are a layer of the generation.** Data first, deductions from it second, nature's rules third. A rule is a module with its source named, it never moves measured data, and what it changed is recorded per item. The first rules are in [[Nature Rules - Approaches]], with cliff edges first.
- **Measured for the cliff case:** 899 trees (1.9%) stand on ground over 45 degrees, 408 over 60. 11 of them would sink over 3 m into the uphill ground, and are held at 2.9 m for now.
- **Challenged:** nothing. One cost to watch: upscaled oaks also have bigger leaves, which may read wrong up close. The owner judges it by flying the level.
- **Left out on purpose:** starting a PVE lane or any nature rule before the owner's pick on the approaches note.
- **Fallback:** the band back to 1.25 is one number.

## D-040 Lane 2e merges, free Quixel only, a product in view, and research that never stops

- **Status:** said by the owner, 2026-11-29, after flying lane 2e's level. Told to merge and continue.
- **What was said:** the trees look good for now. Every asset should come from free Quixel, so the project could one day become a plugin people pay for, one that generates trees and the rest. Study how the other geo plugins do things. Keep researching all the time: the ground blending looks bland, so look at the state of the art in Unreal.
- **The reading:**
  1. **Lane 2e merges.** The owner's flight stands in for eyes before merge.
  2. **Free Quixel only.** Every asset in the default path comes from free Quixel listings on Fab (Megascans and Megaplants). The product is the generator, not the assets: a user's own Fab account would fetch them. Whether Fab's license allows a paid plugin to work this way is not checked, so it is researched first.
  3. **Prior art as a habit.** How Landscaping System, Cesium, TopoFetch and similar tools turn map data into a level is studied for what to learn, beyond the buy-or-build question of [[Buy vs Build]].
  4. **Research runs beside the builds.** When a part of the look reads weak, a research pass on the state of the art comes first. First up: blending in the ground material.
- **Done in the session that logged this:** `trees` merged to main at `d02b493`. The gate on main: `PASS gate all (78.9s) - 531 tests, lint clean`. In the owner's project, with the package re-processed at 0.6.0: `PASS s2sue build (106.4s)` and `PASS s2sue check (62.5s) - PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 16968 ...`, heights and weights as before. No file in the oak pack changed.
- **Challenged:** one flag on free Quixel only. The installed oak pack is a free Megaplants listing, so it fits. Other species are not all on Fab for free (no hemlock, hickory or tulip poplar, [[PVE Tree Variety]]). Growing them with PVE from free parts is the likely way, which fits the owner's "generating trees".
- **Left out on purpose:** any plugin packaging or store work. It is a direction, not a lane.
- **Fallback:** none needed.

## D-041 Go on all of the open tree, research and blending calls, run by parallel agents

- **Status:** said by the owner, 2026-11-29, as the answer to the five calls in the handoff report.
- **What was said:** have subagents run all of these.
- **The reading:** a go on each of the five: the PVE variety experiment, installing the free Fab packs that fit the site (Norway maple, European beech, spruce), the nature rules as recommended (the three layers, N1 and N5 for cliffs, then N2, then N3 and N4 with PVE), the three ideas from [[Geo Plugin Prior Art]], and the blending pass from [[Ground Blending State of the Art]]. Lane 2f already had its go. The open picks inside them are taken as recommended. The Fab license question for a paid plugin was not among the five and stays open.
- **How they run:** Python lanes in parallel, each in its own worktree. Unreal lanes one at a time, because the PC runs one Unreal process. The order is on the [[Board]]. A fresh session starts them, since the session that logged this had already handed off.
- **Challenged:** two limits, said to the owner. Unreal work cannot run side by side, and the owner's editor being open blocks all of it. The Fab installs need the owner signed in to Fab in the editor. And the spend: about nine agents, likely 1.5 to 2.5 million tokens in all, by this session's measured runs of 85k to 300k per agent.
- **Left out on purpose:** packaging a plugin, and asking Epic about the license.
- **Fallback:** any lane can stop on its own stop clause and wait.

## D-042 Look into Nanite displacement and tessellation, and PVE variety ahead of the Fab installs

- **Status:** said by the owner, 2026-11-29, while the four D-041 lanes were running. Told to continue.
- **What was said:** look into Nanite displacement and tessellation for this too. Earlier the same morning, as a pick: PVE variety first, since the Fab installs need a sign-in.
- **The reading:**
  1. A research pass on Nanite displacement and tessellation in 5.9, for the ground and the gorge walls, beside the builds (D-040). It builds on lane 2b's route C, which sits behind `GROUND_DISPLACEMENT`, off ([[2b ground material]]). The note is [[Nanite Displacement and Tessellation]].
  2. Its recipe feeds two queued items: the tuned displaced geometry experiment (D-034) and the blending pass. Building either still waits its turn in the Unreal queue.
  3. The Unreal queue now starts with lane v1, PVE variety. The Fab installs run when the owner is at the editor.
- **Challenged:** nothing. The rule from D-022 and D-031 holds for any displacement: the measured surface and the collision a check reads do not move.
- **Left out on purpose:** any Unreal run for this research, since lane v1 holds the one Unreal slot.
- **Fallback:** none needed.

## D-043 Lane D parked, and the displacement tuning folds into the blending pass

- **Status:** said by the owner, 2026-11-29, as picks on two calls after lanes g1 and n1 merged.
- **What was said:** skip lane D for now. Fold the displacement tuning into the blending pass.
- **The reading:**
  1. Lane D, OSM trees and building footprints as a fallback, is parked. The canopy model it falls back from is global, OSM's tree points are mostly street trees, and footprints are buildings, ahead of D-007's order. It comes back when a town, or a site the canopy model misses, needs it.
  2. The tuned displaced geometry (D-034) and the blending pass (D-041) are one Unreal lane: both change the ground material, so the owner flies and judges one set of changes. Its recipe for displacement is [[Nanite Displacement and Tessellation]], its recipe for blending [[Ground Blending State of the Art]].
- **Challenged:** the orchestrator recommended both picks.
- **Left out on purpose:** nothing.
- **Fallback:** either can be split out again with a word.

## D-044 Lane v1's grown oaks look bad and do not merge

- **Status:** said by the owner, 2026-11-29, after flying lane v1's variety level.
- **What was said:** the grown trees look pretty bad. They do not look natural or follow a natural order, and branches are upside down.
- **The reading:**
  1. Lane v1 does not merge as it is. Its one proof stands: a script can set a PVE grower's seed, height and girth.
  2. The likely cause, read from v1's log and not run: the pack's oak is exported from stored growth data, which is the authored oak. The graph's Grower had no inputs and fed no export. v1 rewired the export to the Grower, so the export now draws what that Grower grows from its own settings, not the authored oak. Thicker trunks also cut the bones from about 1,600 to 375, which thins the crown.
  3. Before more growing, frames of one tree from fixed poses: the pack oak, the rewired Grower at its own settings, and the Grower with the pack's grower preset applied, if it has one. Variety that keeps the authored oak (the Scale nodes, the foliage seed, per-tree yaw, scale and lean) and the free species packs are the other routes.
- **Challenged:** the orchestrator handed the level over without looking at a frame. v1 had none, and the handover read as a result. A visual lane now needs a frame the orchestrator has looked at before the owner is asked to fly it.
- **Left out on purpose:** any fix in the session that logged this. It was past its handoff.
- **Fallback:** the four pack oaks stay the default, as they are on main.

## D-045 Diagnose against nature's rules, learn from the packs, and install every free Quixel tree

- **Status:** said by the owner, 2026-11-29, as the pick on D-044's tree route, with the owner at the editor and signed in to Fab.
- **What was said:** diagnose it, and make sure the trees follow natural rules. Learning how the packs do it and bringing that into the workflow is welcome. There are a lot of Quixel trees, so use them all and get a full grasp of them.
- **The reading:**
  1. **Diagnose first.** The pack oak, the rewired Grower and the Grower with the pack's preset, each measured and framed, with frames the orchestrator looks at before the owner.
  2. **Nature's rules for tree form.** A sourced set of measurable rules (T1, T2 ...) on a tree's branch skeleton: how much branch length points down, the pipe model at junctions, taper, branch angles, crown shape. The authored Quixel trees set the baseline, and any grown tree is checked against it. Research first: [[Tree Form Rules]] and [[PVE Growth Data]].
  3. **Every free Quixel tree.** The catalogue was read through the Fab tool on 2026-11-29: 44 Megaplants listings, all free (trees, saplings, shrubs, ferns, ground plants), and 4 older Megascans tree packs built for 5.6 (Common Hazel, European Beech, European Black Alder, European Hornbeam). All of them go into the owner's project under ignored folders, installed one at a time.
- **Done in the session that logged this:** Norway maple, European beech and Norway spruce installed and on disk. No file of the oak pack changed (515 files hashed before, all matched after).
- **Challenged:** the cost is disk, not money. Roughly 10 to 15 GB, ignored by git. Several species (desert, Japanese, bamboo) do not fit the Ohio site. They stay as a library for later sites. The 5.6 Megascans trees are likely not PVE assets, so they may lack Nanite foliage and wind.
- **Left out on purpose:** placing any new species in the site build. That waits for the baseline, the diagnosis, and a species map.
- **Fallback:** the four pack oaks stay the default.

## D-046 Two more cases for lane v1 part 2, from the PVE craft research

- **Status:** taken in loop by the orchestrator, 2026-11-29, during a night run the owner started. Not yet seen by the owner.
- **What was said:** the owner asked for more research on how to get truly great results from PVE, and to keep going while the editor was busy.
- **The reading:** [[PVE Craft]] found two routes the diagnosis did not test. Lane v1 part 2 gets them as cases GH and GR: the authored oak grown on with its own points held still by the Grower's reinforcement settings, and the authored oak varied by Rotate Branches, Remove Branches and Scale with no regrowth. GR is the cheapest route to the variety of D-029. The time box goes from 120 to 150 minutes.
- **Challenged:** nothing. Both cases fit the diagnosis' go (D-045) and the variety go (D-041), and neither changes the site build.
- **Left out on purpose:** a search that fits Grower settings to Quixel's trees with lane tf's judge as the score. It is a new lane, so it waits for the owner's go on the [[Board]].
- **Fallback:** drop either case with a word. The other six cases are unchanged.

## D-047 Lane n2, species by landform, starts on D-041's order

- **Status:** taken in loop by the orchestrator, 2026-11-29, during the night run. Not yet seen by the owner.
- **What was said:** D-041 gave a go on the nature rules as recommended, in the order N1 and N5, then N2, then N3 and N4 with PVE. N1 and N5 are merged.
- **The reading:** N2's pipeline half runs now, as lane n2 ([[n2 nature species]]): a moisture index layer and a second species picker, with each forest group's counts kept, behind a switch that is off by default. Nothing changes on screen, since every species still draws as the oak.
- **Challenged:** the last handoff listed N2 among the new rules for the owner to order. That list mixed N2, which already had its go, with the stand rules S1 to S10, which did not. Only N2 starts. The stand rules stay the owner's call.
- **Left out on purpose:** the species to asset map, new species mixes, a soil layer, and anything in Unreal.
- **Fallback:** the switch stays off, and picker 1 is today's behaviour.

## D-048 Lane v1 part 2 goes on with the pack restored and a revised case set

- **Status:** said by the owner, 2026-11-29, as two picks after part 2 stopped at step 3.
- **What was said:** restore the two changed pack files from the main checkout, and run the revised set of cases.
- **The reading:**
  1. The two twig parts in `.wt/v1`'s pack copy are copied back from the main checkout's pack, whose copies match the baseline. Done the same day: `PASS v1 pack verify - all hashes match`. The rerun hashes the pack before every editor start too ([[Known]]).
  2. The oak's Grower already runs at gravity 1.0 and equals its preset, so cases G1, G2 and GP are dropped. Added: Gz, the Grower at gravity 0, as a probe (if limbs still point down with no gravity, gravity is not the cause), and O1 to O8, part 1's eight grown oaks dumped and judged with no new export, since they are the trees the owner flew. G0, GI, GH and GR stay, with GH's gravity left at the preset's 1.0.
- **Challenged:** nothing. The orchestrator recommended both picks.
- **Left out on purpose:** a Grower settings search against the judge. It is still the new lane waiting on the [[Board]].
- **Fallback:** the four pack oaks stay the default.

## D-049 Grown trees get the judge and a look against real trees, then lane v1 merges

- **Status:** said by the owner, 2026-11-29, after flying lane v1 part 2's diag level.
- **What was said:** it looks a lot better, and one tree looks a little strange. The deterministic pass is liked, but every tree is also looked at and compared with real trees, and tweaked as needed. Carry on with the next steps, then merge to main.
- **The reading:**
  1. The strange tree is read as GI, whose foliage hugs the trunk in lumps. The label GI reads like G1, and no G1 was grown in that run.
  2. A grown tree is accepted on three checks: lane tf's judge, a look at its frames by the orchestrator, and a comparison with real trees, in numbers and in photos ([[Oak Crown Reference]]).
  3. The first gap found that way: the grown oaks are upright but narrow, crown width over height 0.17 to 0.22. Part 3 of [[v1 pve variety]] proves the radius cause, sweeps axil angle and phototropism for width, then grows a set at the picked settings.
  4. `pve-variety` merges to main once part 3 is judged, looked at and gated. The site build keeps the four pack oaks until the owner flies the new set.
- **Challenged:** nothing.
- **Left out on purpose:** putting grown oaks in the site build.
- **Fallback:** the four pack oaks stay the default.

## D-050 Lumen's cached lighting covers the real sun's exposure

- **Status:** said by the owner, 2026-11-29, after the editor warned that cached lighting in Lumen and the real-time sky capture would be clipped.
- **What was said:** yes to the project config line.
- **The reading:** `r.EyeAdaptation.CachedLightingPreExposure=8` goes in `ue/Config/DefaultEngine.ini` beside `r.Nanite.Foliage`. The default 4 covers exposure up to 12, and lane 2c's sun sits at EV100 12.5. 8 covers -4 to 16, the full physical range by the engine's own help ([[Known]]).
- **Challenged:** nothing. Lowering the exposure under 12 was the other route, left out since it moves the real-light calibration.
- **Fallback:** remove the line, and the engine goes back to 4.

## D-051 The site build uses a mix of the pack oaks and the grown oaks, under a control

- **Status:** said by the owner, 2026-11-30, after flying `variety3`.
- **What was said:** it looks good. Use a mix of all the trees, with a control over it. The grown ones are the custom route: later they are shaped from imagery to match a place more closely. Merge and bring the trees in. Trees are good for now.
- **The reading:**
  1. Lane v1 part 4 is already on main (`9bf2682`).
  2. A new lane brings the eight grown oaks (V1, V2, S3, S4, V5, V6, S7b, S8b) into the site build beside the four pack oaks A to D. The mix is set in the site request or tuning, as weights per source and by height, and can be set to pack only, grown only, or a mix. The default is a mix.
  3. Each site tree takes the asset whose height is closest to its own, so the scale it needs stays small (D-022, and the times 1.4 rule from part 4).
  4. The grown trees exist only in the lane worktree's ignored content today. The lane grows them in the owner's project from the committed script, since Quixel content never goes in git.
  5. Trees shaped from imagery per site are a later lane, not this one.
- **Challenged:** nothing.
- **Fallback:** the mix set to pack only gives today's build.

## D-052 Bring the layers together, and the ground plants are the next big gap

- **Status:** said by the owner, 2026-11-30.
- **What was said:** start to bring things together. Grass, weeds and ground plants are a big fidelity layer that is missing, so note it.
- **The reading:** the next work builds one site level with every layer on: the re-processed package (it predates n1, g1 and r1), terrain, ground material, light, ground scatter, the tree mix (D-051), then the blending pass and n1's Unreal half. The ground plant layer (grass, weeds, ferns, low plants) gets its own lane note, growing out of 2d's scatter and 2f's grass.
- **Challenged:** nothing.

## D-053 One lane for the whole ground layer

- **Status:** said by the owner, 2026-11-30, on pick 1 of [[Realistic Ground - Approaches]].
- **What was said:** one lane is fine.
- **The reading:** lane gp widens to the whole ground layer: the surface, the things lying on it (litter, talus, stream stones) and the things growing on it (grass, sedge, moss, ferns, forbs), placed by one set of scores. Picks 2 to 5 of the approaches note are still open, and no build has its go yet. Unreal stays paused on the owner's word of the same day.
- **Challenged:** nothing.
- **Fallback:** split it again into plants and surface.

## D-054 Lane tm merged, and the tree mix should follow the location

- **Status:** said by the owner, 2026-11-30, after the tm result.
- **What was said:** merge the trees into main. On the mix: it should be inferred from the location, or have some mechanism for that.
- **The reading:**
  1. Lane tm is on main (`bbe6ca2`). The default build now draws from the pack and grown oaks inside the 0.8 to 1.25 band. Merged without frames of the mix in a site level, since Unreal is paused. The eight grown oaks sit in the owner's project, copied from `.wt/v1`, and nothing has loaded them there yet.
  2. The fixed weights per source stay as the user's override. How the location should choose the tree is an open call, written on the [[Board]]: what each tree carries today is its height from the canopy model, a crown width from a rule (0.2 times height, narrowed by its neighbours), and a species from the forest type map that every species still draws as an oak.
- **Challenged:** the merge comes before anyone has seen a grown oak in the site level. If one fails to load, `step_trees` fails naming its path. A pack-only rule file gives the old build.
- **Fallback:** the pack-only rule file in `fixtures/sites/hocking_hills_gorge/pack_only/rules.json`, named by a request's `rules` key.

## D-055 The tree mix follows the location: by form and by species, growing later

- **Status:** said by the owner, 2026-11-30, after the three options on D-054.
- **What was said:** Unreal is back. Do A and B, note C.
- **The reading:** lane tl ([[tl trees by location]]). A: each tree draws the variants whose width over height fits its own crown. B: each species draws its own stand-in first (maple to Norway maple, beech to European beech, pine to Baltic pine), and falls back to the oaks when no stand-in fits its height in the band. Species with no honest stand-in stay oaks. C, growing trees to fit the site, is noted as a later lane. Unreal is open again for this lane.
- **Challenged:** the Norway maple tops out near 14 m, so most of the site's maples will draw as oaks until C grows taller ones. The lane measures that share.
- **Fallback:** a rule file with the plain species lists and no `form_sigma` gives tm's build.

## D-056 Tree density and scale follow the canopy, and the ground's score layers start

- **Status:** said by the owner, 2026-11-30.
- **What was said:** tree density and scaling should match what the canopy and the aerial imagery show. Yes to merging lane tl, a tree crowns lane, and research on FIA and TreeMap. Then go on to the ground, its research being done.
- **The reading:**
  1. Lane tl is on main (`cecf1dd`).
  2. Lane tc ([[tc tree crowns]]): one tree per crown from a watershed of the canopy map, each with its measured height and crown width. Today's crowns cover 51% of the canopy. An independent count from the imagery needs an install (PyTorch) and waits for a yes.
  3. Research on FIA and TreeMap for the trees under the canopy, read only.
  4. The ground layer's step 1 only: the four score layers in the pipeline ([[gp ground plants]]). Picks 2 to 4 of [[Realistic Ground - Approaches]] are still open, and every Unreal step of the ground waits on them.
- **Challenged:** nothing.
- **Fallback:** the old crown rule and the 130 fill stay as a module behind a switch.

## D-057 The trees level looks good, the image count gets its install, and this batch may merge

- **Status:** said by the owner, 2026-11-30, after flying the trees level of lane tl.
- **What was said:** yes to the install, but make sure it is the best implementation first. The fly-around looks good. Some trees still look unnatural, to revisit later. Things can be merged in.
- **The reading:**
  1. The crown count from the aerial image may install PyTorch into the repo's environment, after a short comparison picks the tool (DeepForest against the other open tree crown detectors) and the pick is written in [[tc tree crowns]] with its reasons.
  2. Lane tl stays merged. The unnatural trees go on the Board as a later item, with no detail yet on which ones.
  3. Lane tc, gp step 1 and the understory research may merge on a green gate and the orchestrator's look at the frames, with the frames listed for the owner after. Read as covering this batch, not later lanes.
- **Challenged:** nothing.
- **Fallback:** the count stays out of the gate, so removing the dependency group undoes it.

## D-058 Lane n1u merged

- **Status:** said by the owner, 2026-11-30, after the night run's report.
- **What was said:** the result looks a lot better, merge it in.
- **The reading:** lane n1u, the only lane of the night still on its branch, is on main. The trees level (lane tc) was already merged under D-057.
- **Challenged:** nothing.
- **Fallback:** a table without the trunk columns builds as before, and trees the cliff rule did not move keep their exact transform.

## D-059 Measure the tree memory, and the ground's surface and plants are picked

- **Status:** said by the owner, 2026-11-30, on four few-word picks.
- **What was said:** go now on the memory measurement. S1 then S2 for the surface. G1 plus P for the plants. The check points are labelled later.
- **The reading:**
  1. Step 1 of x4's second pass: find what holds video memory on the tc level, by the method in [[Tree Memory Budget]], sections 5 and 6. A measurement only, the build does not change.
  2. Picks 2 and 3 of [[Realistic Ground - Approaches]] are taken. Lane gp's steps 2 (the surface, S1 then S2, which is also the blending pass of D-041 and D-043) and 3 (grass types with material wind, and a PCG plant branch by score) may start, one Unreal lane at a time, with frames to the owner before each merge.
  3. Pick 4, the downwash proof, was not asked and stays later. Pick 5, who labels, stays open, so rung V3 waits.
  4. The measurement goes first, since step 3 adds plants on a card the trees already fill.
- **Challenged:** the old peaks of 7,263 to 7,331 MiB were read with nvidia-smi for the whole card, so they include every other program on it. The measurement reads Unreal's own share as well.
- **Fallback:** none needed for the measurement. Each ground step stays on its branch until the owner looks.

## D-060 A day run on fidelity: the ground, and how assets are pulled from Quixel

- **Status:** said by the owner, 2026-12-05, starting a day run on loop.
- **What was said:** run through the day with the focus on fidelity. Great improvements are wanted in how the ground is done, and in how assets are pulled from Quixel to make the best scenes.
- **The reading:**
  1. Loop mode for the day. The lanes with a go run in the order of D-059: the memory measurement, then gp step 2 (the surface), then gp step 3 (grass and ground plants).
  2. A new lane ap, the asset pull ([[ap asset pull]]): a repeatable tool in place of ad hoc searches. Read as its go, since the owner named it. Research first ([[Fab Asset Pull]]), then the build. Free Quixel only (D-040). The installs it makes are free listings for the ground layer, which D-040 and D-041 cover.
  3. gp step 4 (litter, talus, stream stones) is read as inside the same ask, after step 3, if the day allows. It was in the order the owner took as one lane (D-053).
  4. Everything that is seen stays on its branch with frames ready. Tools with nothing to see may merge on a green gate.
- **Taken in loop:** the kit may take its Unreal project from an environment variable, so a lane's worktree builds in the owner's project with the lane's own plugin code. Today such a lane had to borrow the main checkout ([[Known]]).
- **Challenged:** the installs need the Fab sign-in to hold in the editor. If the toolset asks for a sign-in, installs park for the owner. Step 4 has no go of its own: a word from the owner drops it.
- **Fallback:** every lane stays on its branch until the owner looks.

## D-061 The ground still reads flat: leaves and grass on it, better blending, from the open data

- **Status:** said by the owner, 2026-12-05, during the day run.
- **What was said:** the big thing is still that the ground is too flat and lacks realism. It needs leaves and grass on the ground, and the blending needs to be better. It should be somewhat physically based, and based on the open data in hand.
- **The reading:**
  1. It confirms gp step 3 part 2, and the leaf litter of step 4. Leaves and grass go first in that lane, ahead of ferns, talus and stream stones. Leaf litter becomes a dense near-camera layer on the grass type route, driven by its own cover map.
  2. Blending is the surface lane's first job from here: every pair of layers that meets on the site, judged at 2 m, 10 m and from the air.
  3. "Physically based and from the open data" is read as: where things go and how much comes only from the site's layers (canopy height for light and leaf fall, the terrain for moisture and slope, the aerial image's greenness for open ground), real sizes, and each layer's brightness held to a published value where one exists. Every number carries its source or the words "starting value".
- **Challenged:** one flag. No source gives cover percentages for this place, so the densities start as stated guesses and are tuned by eye against photos.
- **Left out on purpose:** talus and stream stones are not named, so they stay a reading of D-060 and come after leaves and grass.
- **Fallback:** the grass switch is off by default, and each lane stays on its branch.

## D-062 No random spread: a landscape-level technique that covers each region, research first

- **Status:** said by the owner, 2026-12-05, a few minutes after D-061.
- **What was said:** random spread is not what is needed. A landscape-level technique is needed, so that everything is covered in its own region. Parallax leaves and other techniques have been seen to do a good job. Continue with the research.
- **The reading:**
  1. Scattered meshes are not the route for covering the ground. Coverage is the ground's own job: the material (parallax or displacement from each scan's height), and the landscape's own grass system at full density inside each region.
  2. Research comes before any build of it. Two notes: what 5.9 can do, read from the engine source ([[Landscape Level Ground Cover (Engine)]]), and what shipped work does ([[Landscape Level Ground Cover (Practice)]]). Then an approaches note and the owner's pick.
  3. Lane gp step 3 part 2 narrows: grass types for the lawn and rough grass stay, since that is the landscape's own system driven by the cover map. Leaf litter as a grass type stays a small experiment behind a switch. The PCG scattered groups (ferns, forbs, talus, stream stones) and the Megaplants are parked.
  4. The cover maps still serve: a landscape-level technique needs a mask per region, and that is what they are.
  5. The surface lane builds no parallax occlusion or displacement route until the pick.
- **Challenged:** one flag. Ferns, branches and rocks are things one walks around, and no material technique gives them a real outline. The reading parks them, it does not drop them. The owner's word decides whether they come back as accents.
- **Fallback:** the parked branches sit behind their switches on `ground-plants`.

## D-063 Real ground is mostly geometry, and the research on that comes before the pick

- **Status:** said by the owner, 2026-12-05, after the approaches note of D-062.
- **What was said:** what makes ground look real is that one sees mostly geometry, not a flat material. This should have been researched already. Research it now.
- **The reading:**
  1. It corrects the recommendation in [[Ground Cover Technique - Approaches]], which led with parallax leaves. Parallax is still a flat material: no outline, no shadow. The note is revised once the research is in, and its picks wait until then.
  2. Read together with D-062: dense geometry that fills each whole region, generated by the landscape from the region maps. Not a few scattered pieces, and not a material trick.
  3. Two research notes, started the same hour: what real ground is in numbers and which open data sets the amounts ([[What Makes Ground Look Real]]), and how to build geometry ground in 5.9 on the 8 GB card, with a budget and a check that tells geometry from a flat material ([[Geometry Ground in UE 5.9]]).
  4. The lawn through the landscape's grass system at full density is geometry by this reading, so that builder carries on.
- **Challenged:** nothing. The earlier research listed what the engine can do and what tricks exist. It did not start from what the real thing is, and that was the gap.
- **Fallback:** none needed.

## D-064 The grass has too much contrast, and the aerial image may be the reference

- **Status:** said by the owner, 2026-12-05, after looking at the site level.
- **What was said:** the green grass has a higher contrast than is realistic. Asked which contrast and whether the aerial image may set the target: yes, use the aerial image as the reference, and both contrasts are meant.
- **The reading:**
  1. Both are fixed: the speckle inside the grass, and the grass against what is around it. Each gets its own value in tuning, behind a switch, on `ground-surface`.
  2. The site's aerial image may set colour and contrast targets for a surface. It stays a reference: it is measured, never put on the ground, so D-022 holds. This also answers the open call from the asset pull research ([[Fab Asset Pull]], section 6): the image may score a pick.
  3. Used honestly: the absolute level comes from published reflectance, and the image gives what survives its sun angle, season and camera: the ratios between surfaces in the same image, and the lawn's own contrast at the image's resolution. Shadowed pixels are masked out.
- **Challenged:** nothing.
- **Fallback:** the switch off gives today's grass.

## D-065 The ground cover picks: every recommended route, the engine's own features first, all on Nanite

- **Status:** said by the owner, 2026-12-05, in the evening, on the five picks in [[Ground Cover Technique - Approaches]].
- **What was said:** go with every recommended method. Use the engine's experimental features as much as possible, and try them before anything custom. Everything on Nanite is good. Good parallax is still needed. Make sure what 5.8 and 5.9 added is used. Continue.
- **The reading:**
  1. The five picks are taken as recommended: the landscape's grass system with Nanite patch meshes for the forest floor and the lawn, displacement tested on a fixture before anyone touches the real landscape's scale, parallax as the far field, colour through a runtime virtual texture tuned to the aerial ratios, and ferns, branches and rocks back later as accents.
  2. It is the go for a build lane: [[gg geometry ground]], on `geometry-ground`.
  3. Engine first. Before any custom mesh bake, shader or placement code, the engine's own route is tried, an experimental one included. The routes the approaches note ranked second and third (the PCG GPU spawner, Nanite assemblies) move up: each is tried on the fixture beside the grass system and judged by the same checks and the same cost table.
  4. All on Nanite. Every ground mesh is a Nanite mesh. A scan that ships as masked cards gets a Nanite copy or is replaced.
  5. Parallax is a deliverable with its own proof. It carries the ground wherever geometry does not reach: past the patches' range, and on bare surfaces.
  6. Two research notes come before the routes that depend on them: what 5.8 and 5.9 added that serves the level, with each feature's label and switch, and the parallax recipe.
- **Challenged:** one flag. The project's rule keeps an experimental feature behind a switch that is off by default. The reading keeps the rule: each feature gets its switch, the lane's levels are built with them on, and a default flips only after the owner's look. A word from the owner flips the defaults instead.
- **Left open:** whether the pick also covers the other items waiting on the owner. It is read as the five ground cover picks only.
- **Fallback:** every route sits behind its switch on the lane's branch.

## D-066 The ground work merges, the ground gets 3 ms, and the turf pull has its go

- **Status:** said by the owner, 2026-12-06, after the frames of lane gg.
- **What was said:** go on the turf pull. A budget of 3 ms is fine. Continue, and start to merge all this in: it looks far better.
- **The reading:**
  1. The merge: the whole ground stack went to main the same hour, through an integration branch gated after each step. First `geometry-ground` with `ground-plants` and `ground-cover` under it, then `ground-surface`. The surface work is on by default: blending, anti-tiling, wet, moss and the one-tap parallax. Grass, the leaf tiles and both calibrations stay behind their switches, off.
  2. The ground's budget is 3 ms of GPU time over the floor, at 1080p on the 8 GB card. It sets the leaf tile's part count and end cull.
  3. The turf pull: a free Quixel turf or short lawn scan through the asset tools, then the lawn tile again. It also confirms the reading of D-040 for the ground's free Quixel installs.
- **Challenged:** one flag. The surface lane's frames were handed over and never answered one by one, so its merge is read from "all this". One conflict came up, in the golden fixture's build file. It was rebuilt from the merged code and checked field by field: every value equals one side or the other.
- **Fallback:** each merge is one commit on main. Reverting `0a56099` takes the surface back out, and `9b2c223` the rest.

## D-067 The orchestrator takes the most effective option, and every pick stays open as data

- **Status:** said by the owner, 2026-12-06, while part F of lane gg ran.
- **What was said:** make the call on what is most effective. Leave these things open, so they are easy to tweak later, to build on, and to drive from physical or measured data.
- **The reading:**
  1. The two picks on the ground tiles are taken, not parked. The leaf floor is 130 opaque parts unless part F's frames or costs say otherwise. The lawn is decided on part F's frames, between tinted turf tiles to 15 m and the grass surface alone.
  2. Neither alternative is deleted. A pick is a value in a recipe file, and the other choice is one edit away.
  3. A tuned number records where it came from. The tint is the surface's measured colour over the tile's, not a hand value, so a change of surface moves the tint.
  4. It joins the later note on layers that read the site ([[gg geometry ground]]): the same recipe fields are what a site's data will fill.
- **Challenged:** one flag. It is read as covering tuning picks inside a lane that has its go. A new lane, an install, a change of direction and anything visual going into the default build still go to the owner first.
- **Fallback:** a pick is a data change. Taking it back is one value.

## D-068 A mistake becomes a check

- **Status:** said by the owner, 2026-12-06, while part F of lane gg ran.
- **What was said:** when a mistake is made, lint for it so it does not happen again, where that makes sense.
- **The reading:** the rule is in [[How We Work]], under the gate. Its first use is queued behind part F: three guards on the ground's cost measure, each for a mistake of this lane.
  1. Two cost rows with one tag. The proof read the wrong floor and the saved captures overwrote each other.
  2. A row read against a floor in another post processing state. Such rows were void and were found by hand.
  3. A malformed routes file. It stopped an editor session at its start.
- **Challenged:** nothing. One limit is said: not every mistake has a check. The lawn's first bar was judged over a soil colour no site has. That was a wrong target, and its cure was the real surface under the tile, not a lint.
- **Fallback:** a check is one test or one function. Dropping it is deleting it.

## D-069 The leaf layer is good, too thick, and its thickness follows conditions

- **Status:** said by the owner, 2026-12-06, while part G of lane gg was stopped on a full drive.
- **What was said:** the leaf layer is good. It is too thick. Be aware of that, and make it variable with conditions. Carry on with the work in hand.
- **The reading:**
  1. The route is right: leaves as geometry tiles stay.
  2. The default tile carries too much. How much leaf sits on the ground is a value, not a fixed look.
  3. Thickness joins the later work on layers that read the site ([[gg geometry ground]]): the canopy above, the slope, where leaves collect and the season set it. No go for that work yet.
  4. For now part G adds one thinner tile as a recipe variant and frames it beside the default, so the next look has both. The default does not change until the owner has seen them.
- **Challenged:** one flag. "Thick" can mean the depth of the pile or how closed the cover is. It is read as both until the owner points at a frame. A lifted surface under the tiles makes a thinner layer cheaper to get right, since gaps then show a floor of the right colour.
- **Fallback:** a variant is one block in the recipe file. Dropping it is deleting it.

## D-070 The merged worktrees are removed to free the data drive

- **Status:** picked by the owner, 2026-12-06, from three options.
- **What happened:** part G's first session failed on a write. The data drive is a thin virtual disk of 1024 GB on a storage pool of 931 GB. The pool had 140 MB left while the volume still showed 94.5 GB free, so that free figure is not real space.
- **The pick:** remove the worktrees of the 14 lanes already merged to main (`2c`, `2d`, `2e`, `tf`, `n2`, `tm`, `tl`, `gp`, `tc`, `n1u`, `gp2`, `gc`, `gp3`, `int`). Each was checked first: merged, no commit ahead of main, no changed file. Their branches stay. Their local run records and frames are gone, so paths under them in older lane notes no longer open. The tree crown overlays were kept and moved to `.runs/tc-level/crowns/`.
- **The result:** the volume's free space went from 94.5 to 129.6 GB and the pool's from 0.14 to about 5 GB, and a flushed 512 MB test write passed. Handing the freed space back to the pool needs a re-trim run as administrator, which is the owner's to run.
- **Challenged:** nothing. The remote branches and the four worktrees left (`ap`, `tmem`, `v1`, `x4`) are not touched.
- **Fallback:** a worktree comes back with `git worktree add`. Its run records do not: they are rebuilt by running the lane's steps again.
- **Rule from it:** the volume's free figure on this drive overstates by about 93 GB. Read the storage pool's free space before a long run.

## D-071 The leaf frames look good to the owner, both leaf mixes stay possible, and the sticks repeat

- **Status:** said by the owner, 2026-12-06, after the sheets of part G's tint and part H's hue pull.
- **What was said:** the frames look good. Dead brown leaves in place of the green and yellow ones is agreed as an idea and waits. Both mixes should stay possible, depending on the situation. Merging is fine. One note: the same stick repeating takes a little from the realism. Carry on.
- **What it changes:**
  - The colour line no longer holds the leaf layer back. The orchestrator's verdicts on those frames were "Not yet", by the measure and by its own look. The owner's look is the one that counts. Colour tuning carries on as a part of the next run that is dropped first, not as its gate.
  - The leaf mix becomes a choice by situation, kept as data. Two are in hand today from the same scans: fresh leaves (the scans as they are) and old litter (the hue pull toward the surface's colour, its share k in `gg_tile.json`). Real dead leaf scans would make the better old litter and wait for the owner's word on new assets.
  - The sticks get variety in the next run: more than one stick where the project already holds one, varied size and turn, and fewer of them on an open tile.
- **The orchestrator's reading, not confirmed:** "merging is fine" is taken to mean that what is built may sit on main, which it does, and that the leaf layer may go to the site step behind its switch. It is not taken as a yes to switching anything on in the default build.
- **Challenged:** nothing.
- **Fallback:** each of these is a row of data or a variant, so a word changes it.

## D-072 Open 70 with the pull by distance is the leaf floor's default, and the site step has its go

- **Status:** said by the owner, 2026-12-07, after the thickness sheets of part H's second run.
- **What was said:** yes to open 70 with the pull. Carry on to the site step, with the orchestrator setting its defaults. Keep it easy to tweak later. What needs verifying can be verified later. More stick variety may be worth it and is not important. The base built with its parameters exposed is what counts now.
- **What it changes:**
  - The leaf tile's default variant becomes the open tile of 11 parts with the pull by distance (`opaque_open70_pulld`), the others one edit away.
  - The site step starts: the leaf floor on a level of its own, behind a switch. Its open calls (the tile's input, where the tile lives, the lift, the first values) are the orchestrator's, each kept as a named value with its alternative one edit away (D-067).
  - Measures that only verify wait: the cause of the pale patches, a tile near 90 percent cover, costs by the ab proof. A number that is cheap to take on the way is still written down.
  - The stick meshes become a list, so one more scan is one more line.
- **The orchestrator's reading, not confirmed:** "you determine the default" is taken as the site step's own settings, not as the leaf floor going on in the default build. Its switch stays off there and on in the lane's level (D-065). The note on sticks is taken as a soft yes to pulling one or two free stick scans after the base is built, not before.
- **Challenged:** nothing.
- **Fallback:** every value is a tuning name a build can set from its command line.

## D-073 A realism look at the leaf level, and leave to take assumptions on a night run

- **Status:** said by the owner, 2026-12-08, after flying the leaf level and before a night run.
- **What was said:** the level still lacks some realism: find out what it is. Carry on with the plan. When the work runs out, take assumptions and keep going instead of stopping.
- **What it changes:**
  - Lane [[rl realism look]] starts: real photos and published numbers as the reference, a measure that sets a frame beside them, and the gaps in order of size.
  - The fixes run on the leaf level, each behind a tuning name, in order of size.
  - When the work with a go runs out, the recommended option of a waiting item is taken as a trial: on a lane branch, behind a switch that is off by default, listed for the owner as taken in loop.
- **The orchestrator's reading, not confirmed:** leave to take assumptions covers picks and trials on a lane's own level. It does not cover the default build, deleting anything, an engine or tool change, a paid asset, or a new dependency outside a lane that needs it. Free library scans already asked about (the sticks) count as inside it.
- **Challenged:** nothing.
- **Fallback:** each trial is one branch or one switch away from gone.

## D-074 A second source for the aerial image

- **Status:** agreed by the owner, 2026-12-29.
- **What happened:** the USGS image service failed on every try on two PCs. The same NAIP tiles are on a public mirror.
- **What it changes:** a module `naip_mirror` joins the imagery slot. `naip_usgs` stays the default, and a request picks the other by name.
- **Fallback:** delete one file and its line in the module list.

## D-075 The code is MIT licensed

- **Status:** said by the owner, 2026-12-29.
- **What it changes:** a `LICENSE` file at the top of the repo. The data layers keep their own licenses, recorded in each manifest.

## D-076 A cleanup lane: dead code, one pattern per job, less machinery

- **Status:** said by the owner, 2026-12-29.
- **What was said:** remove dead code, unify the design patterns, and simplify what is over-engineered.
- **What it changes:** lane [[cl cleanup]] starts on branch `cleanup`. Nothing merges before the owner sees the list of changes.
- **The orchestrator's reading, not confirmed:** a module behind a switch or in a module list is parked work, not dead code, and stays. The slot and module layout is a hard rule and stays. The lane keeps to the Python the gate covers, since the gate cannot prove a script that only runs inside Unreal.
- **Fallback:** each change is one commit on the branch, so any one can be dropped.
