---
updated: 2026-11-27
lane: x4
branch: pve-wind
worktree: .wt/x4
status: run 2026-11-27. trees place and a script exports and scales a tree. sway not cleanly proven, frame time not measured. the scripts are on main (D-027), and so is the plugin switch (D-028)
---
# Experiment x4: PVE trees and wind

**The ask:** go given by the owner on 2026-11-27 (D-021). PVE is the owner's first choice for trees, for the control it gives and because wind can act on what it grows (D-016).

**The question:** can trees that sway in wind be placed by script at the scale of the first site, about 48,000 trees, on this PC, and how much of a PVE tree can a script control?

## What exists

- **A ready PVE oak**, installed by experiment x2 in the owner's project and ignored by git: `ue/Content/Megaplant_Library/Tree_English_Oak/`, 200 MB. It holds a Procedural Vegetation asset (`PVE_English_Oak_Forest_01`), a grower preset, a growth data asset, a wind settings asset (`English_Oak_Forest_WindSettings`) and four whole trees as skeletal meshes, `Tree_English_Oak_Forest_01_A` to `D`, about 17 m tall, Nanite on, with bark and foliage slots ([[x2 fab assets]]).
- **Where the trees go:** the package's `unreal/trees.csv`, 47,870 rows with a position in engine units, a height, a crown radius, a species and whether the tree was detected or filled. Heights run from about 13 to 26 m for most trees, up to 33 m ([[1c package]]).
- **The kit and its tools:** `uekit.py run`, `editor`, `mcp` and `smoke`, and VerifyKit's level summary, traces and frames ([[0c mcp tools]]).
- **Read from engine source and never run** ([[PVE and Wind]]): wind in 5.9 moves skinned instances only, through the DynamicWind plugin, which calls itself extremely experimental and needs DirectX 12. Both it and the Procedural Vegetation Editor plugin are off by default. One call sets the wind for a level: direction, speed in metres per second, amplitude. PCG has a Skinned Mesh Spawner. The PVE editor subsystem has script calls to copy, run and export a tree, and a tree's height and seed are probably not reachable from a script.

## Steps

1. **Set up on a branch.** Turn on the two plugins in that branch's project file, copy the oak pack into its content, and start the editor with DirectX 12. Record what the engine says it supports.
2. **Load:** the four trees and the wind settings load in a fresh editor, with their Nanite parts.
3. **Place by script,** as skinned instances, on a flat test level: 1,000 trees, then 10,000, then all 47,870 at the positions from `trees.csv`. Random yaw from a seed, the four variants in turn, and a scale from each row's height.
4. **Wind:** set 8 m/s from the west with amplitude 1. Prove the sway by frames, not by the call's return: two frames a fraction of a second apart must differ where the foliage is, and must not differ with the wind at zero. A short clip made of about 24 frames goes to the owner.
5. **Measure** at 1,000, 10,000 and 47,870 trees: frame time, the GPU's share, and video memory on the 8 GB card. Then the cheaper wind mode at the largest count.
6. **What a script controls:** run and export one tree from the PVE asset as a skeletal mesh with a save, restart the editor, and check the saved tree still loads with its parts. Then try to change its height and its seed from a script, by a scale node and by the grower's own settings, and record which works.
7. **Heights:** how far the 17 m oaks have to be scaled to cover the table's heights, and how many height bands that asks for if a tree should not be scaled by more than a quarter.

## Decided by

Fixed before the run. Numbers and frames, for the owner to judge.

- The pack's trees place as skinned instances by script: yes or no.
- Sway shown by frames with the wind on, and none with it off.
- The frame time at 1,000, 10,000 and 47,870 trees on this card. Recorded with no pass limit (D-010).
- A script can export a tree that survives a restart: yes or no. A script can set height: by which route. A script can set the seed: yes or no.

## Not in this experiment

A build step that places trees on the real terrain. Materials, levels of detail, the PCG bake per cell. Species other than the oak. Any change to the package.

## What it changes in the owner's project

Nothing on main. On its branch: two experimental plugins turned on in the project file, and a copy of the oak pack. Whether those plugins get turned on in the owner's project is a decision for after the numbers.

## Stop clause

Stop and report if the editor crashes twice on start with the plugins on, if the card runs out of memory at 1,000 trees, if an Unreal process appears that the builder did not start, or after 150 minutes.

## Result

Run 2026-11-27 on UE 5.9.0 in the `.wt/x4` worktree, DirectX 12, SM6, an 8 GB card (8018 MB dedicated), never `-nullrhi`. Everything below was run unless it says "read".

**Commands** (from the worktree root, scripts in `tools/site2sim-ue/x4/`, numbers in `x4.json`):

- `python tools/site2sim-ue/x4/x4_start.py warm|editor|stop`: the kit's `run` and `editor` verbs with two local settings (below).
- `x4_2_load.py` (steps 1 and 2), `x4_3_place.py [--counts]`, `x4_4_wind.py --count 1000 [--judge-only]`, `x4_5_measure.py --mode-at-max [--parse-only]`, `x4_6_export.py export|control|scale|check`, `x4_7_heights.py`.
- Engine code lives in the step files and runs through `execute_python` in one MCP session (`x4common.call_engine`). Outputs go to `.runs/x4/`.

**Two local settings the run needed, both in ignored files:**

- Nanite foliage. The pack's trees keep their leaves as Nanite assembly parts. With the project as it is, `get_export_support` says `nanite_foliage_supported: False`. `r.Nanite.Foliage` is a read-only project setting, so `x4_start.py` writes it to `ue/Saved/Config/WindowsEditor/Engine.ini` before each start (the editor deletes that file again). Turning it on for the owner's project is a `DefaultEngine.ini` change and the owner's call.
- The cache. The C: drive had 0.25 to 1.1 GB free during the run. The default derived data cache (on C:) answered every write with "Insufficient Storage (507)" and had been trimmed to 334 MB, so every start recompiled shaders. `x4_start.py` sets the engine's `UE-LocalDataCachePath` to `ue/DerivedDataCache` (ignored). The first warm start compiled for 25 min and hit the kit's 900 s silence watchdog. The second finished (914 s). After that, starts took 33 to 101 s.

**Verdict against "Decided by":**

| Line | Verdict | Key number |
|---|---|---|
| The pack's trees place as skinned instances by script | **Yes** | 1,000, 10,000 and 47,870 placed, saved, reloaded and counted back exactly |
| Sway shown by frames with the wind on, and none with it off | **Not shown cleanly** | wind on, 16 px blocks: 2.97 mean, 25.2% changed. Wind set to zero for 20 s: 2.26, 18.2%. The trees still move at zero |
| Frame time at 1,000, 10,000 and 47,870 | **Not measured** | the editor's level viewport did not draw the scene: 7 GPU scene instances and 1.9 ms GPU in every window |
| A script can export a tree that survives a restart | **Yes** | the saved export loads after a restart with 8 Nanite parts, 1,154 bones and its wind data |
| A script can set height | **Yes, by the graph's own Scale nodes** | Scale nodes times 1.5: tree 17.79 m to 26.32 m. Not by the grower: its parameters struct is empty in Python |
| A script can set the seed | **No** | the node's PCG `seed` sets without error, but the exported tree is identical (1,154 bones, 3,561 vertices, 17.79 m) |

**Verdict lines:**

| Run | Line |
|---|---|
| steps 1 and 2, no foliage setting | `PASS x4 load - 4 of 4 trees, wind settings loaded, nanite foliage supported False` |
| warm start with both settings | `PASS uekit run (914.4s) - warm: 4 oaks loaded, nanite foliage supported True` |
| steps 1 and 2 | `PASS x4 load - 4 of 4 trees, wind settings loaded, nanite foliage supported True` |
| step 3 | `PASS x4 place - 1000 read back 1000 (0.1 MB)`, then `PASS x4 place - 10000 read back 10000 (0.5 MB), 47870 read back 47870 (2.3 MB)` |
| step 4 | `FAIL x4 wind - 16 px blocks, wind on: mean diff 2.972, changed 25.22%; wind off: mean diff 2.262, changed 18.17% (world gaps 0.647 and 0.62 s), clip 24 frames` |
| step 5 | `PASS x4 measure - ...` (numbers came back, but they are not the level's cost, see below) |
| step 6 | `PASS x4 export export`, `PASS x4 export control`, `PASS x4 export scale - ... height 2632.2 cm`, after a restart `PASS x4 export check` |
| step 7 | `PASS x4 heights - 47870 rows, scale 0.147 to 1.851, 33.2% outside 0.75 to 1.25, 5 bands for all, 4 for 1st to 99th percentile` |

**Step 1, what the engine says.** RHI D3D12, feature level SM6 (adapter max 12_2, shader model 6.7), 8018 MB dedicated video memory. With `r.Nanite.Foliage=1`, Nanite, Nanite foliage and Nanite voxels are all supported. Without it, foliage and voxels are not.

**Step 2, the four trees** (Nanite foliage on). All four load, and so does the wind settings asset (`PVWindSettings`).

| Tree | Bones | Nanite | Assembly parts | Vertices (trunk mesh) | Material slots | Bounds height |
|---|---|---|---|---|---|---|
| A | 1,154 | on | 8 | 3,552 | bark, foliage | 17.79 m |
| B | 3,948 | on | 10 | 5,937 | bark, foliage | 15.01 m |
| C | 2,899 | on | 9 | 5,046 | bark, foliage | 13.09 m |
| D | 555 | on | 10 | 2,751 | bark, foliage | 8.45 m |

Only A is the "17 m oak". Each tree carries `DynamicWindSkeletalData` and a `ProceduralVegetationLink` as asset user data. Python gives no triangle count for a Nanite skeletal mesh, so vertices are listed.

**Step 3, placement.** Route: straight onto an `InstancedSkinnedMeshComponent`, one per variant, added to an empty actor through `SubobjectDataSubsystem`. Its transform provider is a `DynamicWindData` asset made with `DynamicWindDataFactory` in `/Game/Sites/x4/`, and `add_instances` fills it. Why not PCG's Skinned Mesh Spawner: `add_instances` is Blueprint callable and the count reads straight back from the component, while the spawner needs a PCG graph built by script plus a generate step. The spawner route was not tried. A count takes the trees nearest the site centre, so every level holds the same core at real density. The four variants go in turn by row id, the yaw comes from seed 4, and the scale is the row's height over its variant's bounds height. Every tree stands at height 0 on a 2.2 km plane. Each level is saved, then loaded again from disk, and its components are counted.

| Count | Read back | Map on disk |
|---|---|---|
| 1,000 | 1,000 (A 235, B 257, C 261, D 247) | 74 KB |
| 10,000 | 10,000 | 506 KB |
| 47,870 | 47,870 | 2.3 MB |

Placing, saving and reading back took about 10 s per level, as the call timings show.

**Step 4, wind.** The call is `DynamicWindSubsystem.update_wind_parameters` with direction (1, 0, 0) (toward +X, so from the west if +X is east), 8 m/s and amplitude 1, then a 6 s wait. Python in 5.9 has no getter for a world subsystem, so the script finds the instance whose outer is the editor world. Frames are VerifyKit scene captures from the `near` pose: 30 m south of the tree nearest the centre, at 55% of its height, looking north. Anti-aliasing, auto exposure, motion blur, Lumen and screen space reflections are off. One capture takes 1.2 to 2.2 s of wall time, so frames 0.25 s apart were not possible. `slomo 0.125` brought the world-time gap down to 0.62 to 0.65 s, not to 0.25 s.

| Pair | World gap | Per pixel, foliage mask: mean diff, changed (> 8) | 16 px blocks: mean diff, changed (> 4) |
|---|---|---|---|
| wind on, 8 m/s | 0.647 s | 23.97, 55.0% | 2.97, 25.2% |
| wind zero (call and override switches), 20 s settle | 0.620 s | 24.41, 55.8% | 2.26, 18.2% |
| zero, 40 s settle (a later run that timed out in its clip) | about 0.6 s | 31.69, 68.1% | 3.12, 24.1% |
| probe: zero for 30 s | 0.637 s | not taken | 1.19, 3.8% |
| probe: storm, 30 m/s, amplitude 2 | 0.633 s | not taken | 1.87, 12.2% |

- Per-pixel numbers do not work here. Nanite foliage draws leaf pixels differently in every frame, so a frame never matches itself. Averaging over 16 px blocks removes that. Sky blocks change by 0.003, so the camera and the light hold still.
- In the main runs the trees moved about as much with the wind at zero as with it on. Only the short probe shows less motion at zero than in a storm. So the frames show motion, but they do not show that the wind call controls it. This was not explained within the time box.
- Clip: `.runs/x4/clip/clip.gif`, made with Pillow from the pipeline environment. It holds 24 frames from the run at 19:11, with world steps of about 0.49 s. The run that timed out later overwrote PNGs `clip_00` to `clip_14`. The block change between frames is 1.4 to 3.4.

**Step 5, measured.** The engine's CSV profiler (`csvprofile start/stop`) gave FrameTime, GPUTime, GPUMem/LocalUsedMB and GPUSceneInstanceCount over 6 s, after a 5 s warm up. The editor's level viewport was moved to the pose and set to realtime. `nvidia-smi` gave video memory for the whole card, which used 2,203 MB before the editor started. Wind came from `DynamicWind.OverrideSpeed 8` and `OverrideAmplitude 1`.

| Count | Pose | Wind mode | Frame ms | GPU ms | Video memory MB (nvidia-smi, card) | GPU scene instances |
|---|---|---|---|---|---|---|
| 1,000 | ground | force | 8.56 | 1.96 | 3,619 | 7 |
| 1,000 | high | force | 8.44 | 1.91 | 3,618 | 7 |
| 10,000 | ground | force | 9.28 | 1.96 | 3,634 | 7 |
| 10,000 | high | force | 8.60 | 1.90 | 3,637 | 7 |
| 47,870 | ground | force | 8.55 | 1.97 | 3,650 | 7 |
| 47,870 | high | force | 8.61 | 2.00 | 3,650 | 7 |
| 47,870 | ground | parametric (Mode 0) | 8.59 | 1.95 | 3,650 | 7 |
| 47,870 | high | parametric (Mode 0) | 8.40 | 1.96 | 3,652 | 7 |

These numbers are not the forest's cost. GPU time and memory stay flat across the counts, and the GPU scene holds 7 instances in every window. The level viewport did not draw the level, likely because the kit starts the editor detached and its window is not on screen. A first run without `editor_set_viewport_realtime` gave the same numbers. What the table does show: with 47,870 trees loaded, the editor uses about 1.4 GB more on the card than the desktop alone, and it ticks every 8.4 to 9.3 ms. Setting realtime raised a handled ensure at `EditorViewportClient.cpp:748`.

**Step 6, what a script controls.**
- Export: `create_graph` copied `PVE_English_Oak_Forest_01` to `/Game/Sites/x4/export/PVE_x4_oak`. `execute_graph` took 14 s. `export_with_settings` (skeletal mesh, Nanite foliage, the pack's wind settings, save on) took 56 s with no error. It made `x4_oak_export` and its skeleton: 17.79 m, 8 assembly parts, 1,154 bones, wind data.
- After `editor --stop` and a fresh start, the saved tree loads with the same parts, bones, materials and wind data.
- **The export wrote into the oak pack.** Its warning: "The exported mesh uses Nanite foliage part meshes that the export created or rebuilt next to the foliage meshes they come from: .../Instances/SKM_Twig_English_Oak_Dead_01, .../Instances/SKM_Twig_English_Oak_07. They aren't in CreatedAssets." With save on, both files in the worktree's copy of the pack were saved at 19:20. Later exports ran with save off. The pack copy in `.wt/x4` should be copied again before anything else uses it. To keep the pack clean, copy the foliage meshes the graph uses into the export folder before exporting.
- Height through the grower: `get_editor_property("grower_params")` returns a `PVGrowerParams` with no fields, so `PlantTargetLength` is out of Python's reach.
- Height through a Scale node: the copied graph already has three `ProceduralVegetationScale` nodes (0.95, 0.75, 0.70). Multiplying each by 1.5, then running and exporting with save off, gave a 26.32 m tree against 17.79 m. This works. Adding a new Scale node and wiring it failed: `add_edge` returned nothing, and the export then said "Export node 'SK_Black_Alder_01_A_0' got no mesh in the latest execution".
- Seed: the grower node's PCG `seed` (1248531372) can be read and set, but the exported tree comes out identical. `describe_node` takes one argument, not the graph and node name the research note gave.

**Step 7, heights** (bounds heights with foliage). The table runs from 2.6 to 32.9 m, median 20.1 m, 5.3 to 28.0 m between the 1st and 99th percentile. Scaling tree A (17.79 m) to every row takes factors from 0.147 to 1.851, and 33.2% of rows fall outside 0.75 to 1.25. With each variant scaled from its own height, as in step 3, the share outside is 33% for A, 70% for B, 85% for C and 97% for D. A quarter limit needs 5 bands for the whole table (3.5, 5.8, 9.7, 16.2 and 27.0 m), or 4 for the 1st to 99th percentile (7.1, 11.8, 19.7 and 32.8 m).

**What the engine proved different from what was read:**
- Nanite foliage stays off unless the project sets `r.Nanite.Foliage=1`. Without it the trees load without complaint, but export support reports no foliage.
- Python in 5.9 has no getter for a world subsystem. `SubsystemBlueprintLibrary`, `EditorPerformanceSettings` and `DynamicWindSkeletalData` are not Python names.
- Skinned instances need a `DynamicWindData` transform provider on the component. The wind data rides on the skeletal mesh as asset user data. Nothing else was needed for the trees to draw with their leaves.
- The grower's parameters show up as a struct with no fields. `describe_node` takes one argument.
- A saved export rebuilds foliage part meshes and saves them beside their sources, inside the pack.
- The editor ran out of memory once while it built the assembly parts ("The paging file is too small"). The page file cannot grow on a full C: drive. The crash reporter then restarted the editor with the same command line, and that copy was stopped.

**Frames** (`.runs/x4/wind/`, 1280 x 720, near pose):
- `on_a.png`: a dense stand of oaks from 30 m, with full crowns of leaves, trunks and blue shadows on a white ground (with exposure off, the ground washes out). The leaves read and no parts are missing.
- `on_b.png`: the same view with the crowns shifted slightly.
- `off_a.png`, `off_b.png`: the trees stand more upright than with the wind on. The two frames look alike to the eye but differ by blocks as above.
- `warmup.png`: the same view before the wind was set.
- `clip/clip_12.png`: the same stand, leaves and shadows, nothing broken.

**Not verified:**
- Frame time and GPU time of the forest at any count. The level viewport never drew the level.
- That the wind call drives the sway. The motion at zero wind was not explained.
- The PCG Skinned Mesh Spawner route and `Wind_Example_PCG`, which were only read.
- Frames from the ground and high poses, and any frame of the 10,000 and 47,870 levels.
- Whether a saved export survives a restart once the pack copy is restored.
- Steps 3 to 6 ran with under 1.1 GB free on the C: drive, which caused one editor crash.
- Pushing: the pre-push hook looks for its term list in the worktree's own git folder, finds none, and blocks every push. The commits are local only.

## Checked by the orchestrator

On 2026-11-27, after the builder's report. Nothing in Unreal was rerun: the owner's editor was open by then.

- **The gate** on the branch, with the downloaded data present: `PASS gate all (138.3s) - 384 tests, lint clean`. One line of this note changed after that run.
- **The project file** differs from main by the two plugin entries only.
- **Frames looked at:** `on_a.png` and `off_a.png`. Both show a stand of oaks with full crowns, trunks and shadows, and no missing parts. With the wind on the crowns lean to the east. With it off they stand upright.
- **One more comparison,** on the four frames left on disk by the last run, in 16 px blocks:

| Pair | Mean block difference | Blocks changed by more than 4 |
|---|---|---|
| wind on, frame a against b | 5.05 | 40.4% |
| wind off, frame a against b | 3.15 | 24.2% |
| wind on against wind off, frames a | 7.43 | 49.4% |
| wind on against wind off, frames b | 6.28 | 42.4% |

  The wind setting changes the trees' pose by more than the motion inside either state, and the trees move less with the wind off. But they are not still at zero. This is a hint that the call works. It is not the proof this experiment asked for.

**What a second pass needs,** if the owner wants the two missing answers:

1. A window that draws. The frame cost has to be read in a game window or a play session, not in the kit's detached editor.
2. Frames at a fixed time step, so two frames are exactly 0.25 s apart, and a longer settle at zero wind.
3. Room on the system drive, or the engine's cache kept inside the repo for every run. The run had under 1.1 GB free there and lost one editor to it.
4. A fresh copy of the oak pack in the worktree.

## On main

Since 2026-11-27 (D-027) the scripts in `tools/site2sim-ue/x4/` are on main. The two plugin entries in the project file are not: they stay on the branch `pve-wind`, with the builder's own commits. The scripts need those plugins and the Nanite foliage setting, so run them on a branch that turns both on. Before the plugins go on in the owner's project, the terrain build and its check have to pass with them on.

**Update, later on 2026-11-27 (D-028):** the owner turned the plugins on. The two plugin entries and `r.Nanite.Foliage=1` are on main, and the terrain build and its check pass with them on. The scripts still set that same setting through a local file before each start, which is no longer needed. The frames and the clip of this experiment are in `.wt/x4/.runs/x4/` on the dev PC.

**Flagged by the owner, 2026-11-27:** the worktree's project, opened by hand, says the oaks failed to build their Nanite assemblies, and the trees show without leaves. Its log has `Failed to build Nanite Assembly skeletal mesh` for all four trees. The cause is read from the files, not rerun: that copy's `DefaultEngine.ini` has no `r.Nanite.Foliage=1`. The experiment set it through a local file that only its start script writes, and the editor deletes that file. Main's project has the line since D-028. To see the test levels with leaves, add the line to the worktree's config, or bring the test levels under `/Game/Sites/x4/` into main's project.
