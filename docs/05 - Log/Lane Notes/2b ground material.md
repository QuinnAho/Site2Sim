---
updated: 2026-11-28
lane: 2b
branch: ground, merged
worktree: none
status: merged on 2026-11-28 at b5f5941 after the owner's look at the frames (D-034), rock b added at fb47458, and built and read back in the owner's project
---
# Lane 2b: the ground material on the real landscape

**The ask:** the ground material from the six picked surfaces, blended by mask, with depth from their height maps, and the rock layer tested on a real slope (D-031). The picks have the owner's yes and the lane has its go (D-033).

**What it is:** the second step of stage 2. The level's landscape stops showing flat debug colours and shows real surfaces, each inside the bounds its paint layer sets. The aerial image is never put on the ground (D-022).

## What exists

Checked on 2026-11-27 by reading files. Nothing new was run.

- **The level builds by one command** and reads back exactly ([[2a terrain level]]). The steps are one file each in `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/`, listed in order in `__init__.py:9`.
- **A material built by script works.** `step_preview_material.py:39-58` makes a landscape layer blend node with one flat colour per layer, compiles it and sets it on the landscape. That proves the layer blend node, its layer array, the compile call and the landscape's material property in 5.9.
- **The build file** lists seven paint layers in order, each with a name, an image and a colour (`sites/hocking_hills/unreal/build.json`, schema 0.3.0). It names no surface.
- **The six picks** ([[x2c megascans ground surfaces]]), installed under `ue/Content/Fab/Megascans/Surfaces/`, ignored by git. Each folder ends in the scan's own id:

| Paint layer | Pick | Scan | Folder |
|---|---|---|---|
| `forest_floor` | Fallen Oak Leaves | 4 m | `forest_floor_a_ulzoadon` |
| `grass` | Uncut Grass | 1 m | `grass_b_oilpq0` |
| `bare_soil` | Soil Mud | 2 m | `bare_soil_c_sgekddoa` |
| `gravel` | Gravel Floor | 2 m | `gravel_b_tkbhfjyaw` |
| `asphalt` | Fine Asphalt | 2 m | `asphalt_b_tkjlddjcw` |
| `water_bed` | Soil Mud | 2 m | `water_bed_b_peDhI20` |

- **Rock has no pick.** Four candidates are installed (`rock_a_xfipfgn`, `rock_b_wgoradh`, `rock_c_se1mdg0a`, `rock_d_umelfhllw`). On a flat plane none read as a rock face.
- **Each installed surface holds three textures at 2K:** base colour (`_B`), normal (`_N`) and a packed one (`_ORM`), with one material instance. **No separate height texture is on disk.** They are the middle of four sizes that Fab offers per listing (raw, high, mid, low). Whether the middle size carries a height map, in a spare channel or not at all, is not known. It is this lane's first question.
- **Read and never run** ([[Landscape Material Grass and Water]]): the layer blend node has a height blend type with a height input per layer. Samplers set to shared wrap do not count against the limit of 16. A Nanite landscape with displacement is a material feature plus a landscape switch. Every Python name there is a guess from its C++ name.
- **Frames:** `s2sue.py frames` takes fixed poses from `tools/site2sim-ue/poses/hocking_hills.json` (gorge, lake, car parks, whole site, start view). The package's `unreal/checkpoints.json` holds a point at each paint layer's middle.
- **The light is poor for judging a surface.** The level has a sun and a sky light and no atmosphere, so shadows are black and sunlit ground washes out ([[2a terrain level]]).

## How depth can be done

Three routes, cheapest first. The lane builds the first as the default and tries the third behind a switch.

| Route | What it gives | Cost | Here |
|---|---|---|---|
| A. Blend by height map | Where two layers meet, the higher parts of one show through the other: gravel sits in the low spots of soil. No depth inside one layer. The usual way to blend landscape layers | one more texture read per layer | the default |
| B. Parallax in the shader | The look of depth up close, by stepping a ray through the height map | costly per pixel, and known to break at edges and on slopes | only if C fails |
| C. Displaced geometry on a Nanite landscape | Real relief of a few centimetres, with real silhouettes and shadows. Epic's current route | a Nanite build of the landscape, and video memory on an 8 GB card | behind a switch, off by default |

The rule from D-031 holds for C: the measured surface and the collision do not move. Displacement is centred on zero and limited to the scan's own relief, and the read-back check has to pass with the switch on.

## Steps

1. **Find the height maps.** Read the channels of one installed surface's textures and the parameters of its material instance. If the middle size has no height map, install the next size up for one pick, look again, and record its size on disk. Then bring all six picks to the smallest size that has a height map. Stop if the six would take more than 3 GB.
2. **The package names the surfaces.** A table in the pipeline's tuning data gives each paint layer its surface: the scan id, the title, the listing link, the scan size in metres, the license and the date. `process` writes a `surface` block per paint layer into `build.json` (schema 0.4.0, an optional field), and the manifest records source, date and license for each. A layer with no surface says so. A package check holds the table to the layers, with one fault that it catches.
3. **The build step.** `step_ground_material.py`: one file, after the terrain step. It reads only `build.json`. For each layer it finds the installed surface by its scan id and fails with the listing's link when it is not installed. It builds one landscape material:
   - every surface tiles at its real scan size, in metres, from world position. No stretch to fit.
   - base colour, normal, roughness and ambient occlusion per layer, blended by the paint weights with height blending (route A).
   - shared wrap samplers, with the sampler count read back and under 16.
   - a layer with no surface keeps its flat colour.
   - the preview material step stays, and is no longer in the default order.
4. **Light to judge by.** A sky atmosphere, a sky light that captures it, and a fixed exposure, in the sun step's tuning. Time box 20 minutes. The sun from a real date stays its own experiment.
5. **Rock on a real slope.** The rock layer projects along world axes, so a steep wall does not stretch. Frame the four installed candidates on the gorge wall from one pose, and name the best. If none reads as the site's sandstone, search the free catalog for up to 4 more sandstone cliff surfaces and frame those too (at most 150 MB).
6. **Depth as geometry, behind a switch.** Route C, off by default: the landscape as Nanite with displacement from the same height maps. Frames from the same close poses with it off and on. Time box 40 minutes. If it will not build or the card runs out of memory, drop it and say what the engine said.
7. **Checks.**
   - `s2sue check` passes with the same numbers as before: heights and weights do not move.
   - a new check line: the material compiled with no error, it is the landscape's material, every layer with a surface has its textures, and the sampler count.
   - one true PASS and one true FAIL for the new check (a scan id that is not installed must fail the build with its link).
   - the gate: `python tools/gate.py`.
8. **Frames for the owner,** at 1280 x 720, each pose once with the preview colours and once with the ground material:
   - the five poses that exist.
   - one new pose per paint layer at eye height, 1.7 m above that layer's middle checkpoint, looking along the ground.
   - one pose where grass meets asphalt at the car parks, for the blend.
   - the gorge wall pose, for rock.
9. **Measured and reported:** seconds for the build, the material's compile time and instruction and sampler counts as far as the engine reports them, the level's size on disk, and video memory as far as the engine reports it.

## Decided by

The frames, by the owner, and the numbers.

- The read-back check passes unchanged, with the displacement switch off and on.
- Each of the six layers shows its picked surface at its real size inside its mask, by the frames.
- A rock pick, or a plain "none of these", from frames on the real gorge wall.
- Depth: frames from the same close poses, route A against route C.

## Not in this lane

Scatter, grass meshes, trees, water. The georeference and the level's other checks. Hiding the repeat of a tiled surface seen from far away: the frames will show it, and the fix is a later step. Installing surfaces from inside the build: a missing surface fails the build with its link. Nanite as the default.

## Reuse check

The Megascans material that ships with the surfaces (`ue/Content/Fab/Materials/Standard`) and the engine's own landscape sample material `PCG_LandscapeLarge` in the PCG biome sample plugin. Read how each wires height blending and displacement before building, and copy the wiring, not the asset.

## What it changes in the owner's project

One new step file in the build plugin. Perhaps larger copies of the six surfaces under `ue/Content/Fab`, ignored by git. The generated level changes only when it is rebuilt after the merge.

## Eyes before merge

A material is something seen. The lane stays on its branch until the owner has looked at the frames. The builder works in its worktree, on a copy of the installed surfaces and a scratch copy of the package.

## Stop clause

Stop and report after 180 minutes, or if the material does not compile after 30 minutes of trying, if the read-back check fails and the reason is not found in 20 minutes, if a write to the data drive fails, if the surfaces would take more than 3 GB, or if an Unreal process appears that the builder did not start.

## Result

Run 2026-11-28 on UE 5.9.0 in the `.wt/2b` worktree, real GPU (8018 MB), never `-nullrhi`. Package: a copy of `sites/hocking_hills` under `.runs/2b/pkg/`. Surfaces: a copy of the installed `ue/Content/Fab`, plus the installs below.

**Step 1, the height maps.** The middle size (2K, `Medium/<id>_tier_2`) has no height map. Its material instance points `HeightTexture` at the engine's `T_DefaultDisplacement`, and its `ORM` is ambient occlusion in red, roughness in green and metallic in blue (all 0 on the three read). The next size up (4K, `High/<id>_tier_1`) adds `T_<id>_4K_H`, one channel compressed as alpha. It is 90 to 113 MB per surface on disk. The low size (1K) was not checked. The Megascans master material (`M_MS_Srf`) samples that texture as alpha with a shared wrap sampler into Displacement, magnitude 4 and centre 0.5. The engine's `PCG_LandscapeLarge` was not read: its plugin is not enabled in this project.

**Installed** through the editor's Fab tools, `gltf` format, the `_4k_ue_high.zip` file. No click or sign-in was asked for. Each lands beside the existing mid size, as `ue/Content/Fab/Megascans/Surfaces/<folder>/High/`:

| Folder | Bytes |
|---|---|
| `forest_floor_a_ulzoadon` | 113 029 440 |
| `grass_b_oilpq0` | 90 465 423 |
| `bare_soil_c_sgekddoa` | 113 180 983 |
| `gravel_b_tkbhfjyaw` | 113 296 045 |
| `asphalt_b_tkjlddjcw` | 100 519 776 |
| `water_bed_b_peDhI20` | 101 002 725 |
| `rock_a_xfipfgn` | 111 345 562 |
| `rock_b_wgoradh` | 115 788 168 |
| `rock_c_se1mdg0a` | 120 540 036 |
| `rock_d_umelfhllw` | 121 840 808 |

The six picks take 631 MB, all ten 1.10 GB. `ue/Content/Fab` is now 2.24 GB.

**What was built.**
- Package side:
  - `pipeline/src/site2sim/process/surface_tuning.py`: the surface table, one row per paint layer (scan id, title, scan size, projection, listing, published date), with source, license and date. Rock is `None`.
  - `build.json` 0.4.0: a `surface` block per paint layer, or `null`.
  - `site.json` 0.5.0: a `ground_materials` block, source, date and license per layer.
  - The check `unreal.surfaces` with its fault `surface_on_wrong_layer` (grass and asphalt swapped).
  - `process` rewrote the copy from its own `raw/` folder, with no fetch. `height.png`, `checkpoints.json`, the seven paint images and `trees.csv` are byte for byte main's. `build.json` differs only in the new field and its version. Validate: `PASS validate hocking_hills - 37 checks, 33 passed`.
- Engine side:
  - `step_ground_material.py`, one file, after the terrain step. The pure rules are in `ground_rules.py` beside it, tested in the gate.
  - `__init__.py` now has `DEFAULT_STEPS`. The preview material runs only by name.
  - The material: per surface layer, base colour, normal, roughness and ambient occlusion, sampled from world position at the scan's real size, with shared wrap samplers. Four layer blend nodes use height blending, with the layer's own `H` as its height. A layer with no surface keeps its `build.json` colour.
  - A `world_axes` projection samples along the three world axes, weighted by the ground's normal to the 4th power. Its normal map is the top projection's, faded to flat on a wall.
  - Route C sits behind `GROUND_DISPLACEMENT` (off).
- The check: `s2sue check` adds a material line when `build.json` names surfaces. It says whether the landscape's material is `M_s2s_ground`, whether a fresh compile is clean, whether every surface's four textures are read, and how many samplers are not shared.

**Verdict lines:**

| Run | Line |
|---|---|
| first full build | `PASS s2sue build (67.7s) - ... (step_terrain, step_sun, step_start, step_ground_material)` |
| read-back on the ground material | `PASS s2sue check (45.1s) - material M_s2s_ground compiled clean, 6/6 surfaces read their 4 textures, 24 textures on 0 own samplers, player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| true FAIL, a scan id not installed (`zzmissing0` for grass) | `FAIL s2sue build (23.8s) - ... grass: install https://www.fab.com/listings/22dd0fcd-ee19-4da3-a546-8aca1b227484 (zzmissing0, High 4K)` |
| true FAIL of the material line, the preview material on | `FAIL s2sue check (44.7s) - the landscape's material is M_s2s_preview, want M_s2s_ground; forest_floor: the material does not read ulzoadon's B, N, ORM, H; ...` |
| frames, ground | `PASS s2sue frames (115.0s) - 15 frames` |
| frames, preview | `PASS s2sue frames (131.6s) - 15 frames` |
| the level as left, switch off, after route C | `PASS s2sue check (46.6s)`, the same line as the read-back above |

The heights and weights match lane 2a's numbers exactly.

**Measured.**
- Build: 67.7 s for a full new level in this worktree (the shader cache was not cold). The ground step alone: 5 to 6 s inside a 50 to 95 s run, `recompile_material` 1.6 to 3.1 s, 45 nodes.
- On disk: 71 actor files, 38.8 MB. Lane 2a had 70: the sun step now adds a sky atmosphere. The material is 100 KB with the map and layer infos.
- Instruction and sampler counts: not reported. Outside a landscape the layer blend compiles every layer to nothing (`StaticTerrainLayerWeight` returns none without a weightmap), so the material's own statistics read 3 samples and 0 used textures. The per-component instances the landscape makes for each mix of layers are not reachable from Python (`material_instances` is not exposed). The check therefore reads the nodes: 24 textures, all on shared wrap samplers.
- Video memory: the editor reports the adapter (8018 MB) and a streaming pool, set to 1000 MB at start, not a peak. Its log has no over-budget line.

**Step 4, light.** Took 20 minutes.
- Kept: a sky atmosphere in the sun step.
- Not kept: a fixed exposure. The frame capture is the engine's `SceneCaptureToolset`, one view with no view state. Measured in an editor:
  - a 100 000 lux sun with an unbound post-process volume at a fixed EV100 15 gave pure white
  - so did manual exposure at -14 EV
  - with the volume removed and the sun at 10 lux, the ground was still white
  - with the sky light turned off it read
- The white came from the sky light's real-time capture of the atmosphere. The capture keeps a stale, very bright one. Real-time capture is off again and the sun is back at 10 lux, so the shadows still get no fill and read dark navy.
- The real fix is in the kit (an exposure for `capture_pose`) or a sky light captured once in the editor. Neither is in this lane.

**Frames** in `.runs/2b/frames/` at 1280 x 720, `<pose>__preview.png` and `<pose>__ground.png`. The close poses are in `tools/site2sim-ue/poses/hocking_hills_ground.json`, read off the package's checkpoints, height and paint images. The ground verdicts, from looking at each frame:

| Pose | Verdict |
|---|---|
| `eye_forest_floor` | Works. Oak leaves at a believable size, no repeat seen within 30 m, a clear sky. |
| `eye_grass` | Not yet. The grass texture reads in the sunlit corner, but most of the frame is a slope in shadow, dark green to black. |
| `eye_bare_soil` | Works. Dry cracked mud, lit. The far slope behind is in black shadow. |
| `eye_gravel` | Works. A gravel path at its real stone size, blending into soil and grass at its edges. |
| `eye_asphalt` | Works. A fine asphalt road between leaf-covered banks. The leaves cross the edge by height, not as a straight line. |
| `eye_water_bed` | Works for the surface. Even wet mud across the lake bed. There is no water, which is not this lane's. |
| `eye_rock` | Not yet. Rock has no pick, so it is the flat grey, and the forest floor's leaf pattern shows through it. |
| `blend_grass_asphalt` | Works. The grass meets the asphalt along an uneven edge where the taller grass shows through. |
| `rock_wall` | Not yet. Rock is the flat grey, a pale blur on the wall. |
| `terrain_gorge` | Not yet. The gorge's shapes read, but the walls are flat grey in dark blue shadow, and the forest floor reads as an even grey-brown from this far. |
| `terrain_lake` | Works. The lake bed's mud, the green shore and the trail around it. |
| `terrain_car_parks` | Works for the layout. Asphalt rows, grass, forest floor and the gorge in front all read, but from this far each surface looks flat. |
| `terrain_site` | Works for the layout. The whole site reads under a blue sky. From 2 km every surface looks flat, the known far-repeat question. |
| `start_view` | Works for the layout, the same as `terrain_site`. |
| `terrain_gorge_collision` | Works. The same as lane 2a. |

The preview frames show the same poses in flat colours. The close previews are soft blurs of colour, as expected.

**Step 5, rock on the gorge wall.** Each candidate was built as the rock layer with the `world_axes` projection (scratch `build.json` copies, not committed) and framed from `rock_wall` and `eye_rock`. Frames: `rock_wall__rock_a.png` to `rock_wall__rock_d.png`, and `eye_rock__<candidate>.png`. The world-axes projection holds: no stretch on the wall.
- `rock_a` Cracked Sandstone (`xfipfgn`, 1 m): the only sandstone, in a buff-pink colour close to the gorge's, but at 15 m it shows almost no detail.
- `rock_b` Rock Cliff (`wgoradh`, 2 m): a weathered pale rock face, no repeat seen. The best read of the four.
- `rock_c` Mossy Rock (`se1mdg0a`, 2 m): an ochre lichen speckle, reads more like ground than a cliff.
- `rock_d` Mossy Rock Cliff (`umelfhllw`, 2 m): moss streaks that repeat plainly every 2 m.

The builder's pick is `rock_b`, with `rock_a` as the sandstone. The table still has no rock pick: that is the owner's call. No extra search was made, since two of the four read as rock.

**Step 6, route C.** Built behind `GROUND_DISPLACEMENT`, which was turned on in a local copy for these runs and is off in git. Took 20 minutes.
- What the switch does:
  - the material gets tessellation on, a fifth layer blend of the height maps into Displacement, and centre 0.5
  - a layer with no surface gets 0.5, so it stays on the measured surface
  - the landscape gets `enable_nanite`
  - the save builds the Nanite mesh (`ALandscapeProxy::PreSave`), no extra call needed
- First try, magnitude 4 as in `M_MS_Srf`: relief of tens of centimetres to a metre, spikes and shards on every surface (`eye_grass__displaced.png`, `eye_water_bed__displaced.png` and the others from that run). Landscape displacement runs in the actor's local space, so the Z scale of 25 multiplies it. The step now divides the magnitude by `build.json`'s Z scale (4 / 25 = 0.16 local units = 4 cm).
- Second try, 4 cm: `PASS s2sue build (392.6s)`, of which the save that builds the Nanite mesh is most. `eye_gravel__displaced.png` shows real stones with their own shadows, a step past route A. `eye_forest_floor__displaced.png` is close to route A. `blend_grass_asphalt`, `eye_asphalt` and `rock_wall` were framed too. The other four `__displaced` frames are from the first try and show the 1 m spikes.
- On walls the relief is about 4 times larger, since displacement there runs along X and Y (scale 100). Not framed close.
- With the switch on, after the first try (the second was not checked): `PASS s2sue check (93.0s) - material M_s2s_ground compiled clean, ... merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`. The collision does not take the displacement.
- On disk with Nanite on: 222 MB for the 71 actor files, against 38.8 MB off. Off again it went back to 38.8 MB and the same check line. No out-of-memory line on the 8 GB card. Peak use was not reported.

**What the engine proved different from what was read:**
- The mid size has no height map. The 4K size does, as a separate one-channel texture.
- A landscape material's own statistics and used textures are empty, see Measured.
- `capture_pose` paths are relative to the editor's working folder, so `--out` has to be absolute. The first run wrote into the engine's `Binaries/Win64`, and those files were moved back.
- `s2sue frames` does not wait for the editor's slow tasks. Rock c's frames failed twice ("the Unreal Editor is running a slow task") and passed on the third try.
- A frames run's editor can still be closing when its quit returns. A build started right after it was refused ("an Unreal process is already running").
- The kit's one-line verdict cuts a long reason, so the missing-surface message puts the link first.

**Not verified:**
- The low (1K) size, for a height map.
- Real per-mix instruction counts and peak video memory.
- The look under real light. The capture ignores exposure, and the shadows have no fill.
- A play session.
- Route C's second try under `s2sue check`, and its relief on walls up close.
- Anything in the owner's project. All of this ran in the worktree's copy. The ten `High/` folders above have to be brought to `ue/Content/Fab` there after the merge, and the level rebuilt.

## After the merge

By the orchestrator on 2026-11-28.

- **Checked before the owner looked:** on the branch's committed head, `PASS gate all (105.4s) - 395 tests, 8 skipped, lint clean` (the worktree has no flight data, so 8 skip) and `PASS s2sue check (53.0s)` with the material line and lane 2a's heights and weights. The orchestrator looked at 11 of the 47 frames and agrees with the builder's verdicts on those.
- **The owner's look (D-034):** good in the frames, merge. Rock b. The displaced frames do not look good, except gravel. The edge between grass and leaves is harsh. The geometry does not look great.
- **Merged** with no conflict, head `b5f5941`. On main with the data present: `PASS gate all (157.1s) - 407 tests, lint clean`.
- **Rock b** goes into the surface table as its own small change, branch `rock-b`.
- **Rock b merged,** head `fb47458`. On main with the data present: `PASS gate all (77.7s) - 408 tests, lint clean`.
- **Built in the owner's own project,** from the main checkout with no editor open, after a real 1 GB write on the data drive:
  - The surfaces: 50 files, 1.03 GB, copied into `ue/Content/Fab`. Only files the project did not have were copied, and none of the 408 it already had differed.
  - The package: `process` on the real one changed `unreal/build.json` only. `PASS validate hocking_hills - 37 checks, 33 passed`, with `unreal.surfaces`: 7 of 7 paint layers show a surface.
  - `PASS s2sue build (90.3s) - built /Game/Sites/hocking_hills/hocking_hills (step_terrain, step_sun, step_start, step_ground_material)`
  - `PASS s2sue check (47.4s) - material M_s2s_ground compiled clean, 7/7 surfaces read their 4 textures, 28 textures on 0 own samplers, player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`
  - `PASS s2sue frames`, 15 frames in `.runs/2b-owner/frames/`. The orchestrator looked at `terrain_gorge`: the walls now carry rock b and no longer show flat grey, but most of them sit in black shadow, because shadows have no fill light.
  - On disk: 71 actor files, 36.5 MB. `git status` clean after every run.
- **Tidied:** the lane's 47 frames were copied to `.runs/2b/frames/` in the main checkout. The worktrees `.wt/2b` and `.wt/rock` and their local branches are gone. Nothing in them had changed while the owner had the editor open.
- **To open it:** the owner's project, level `/Game/Sites/hocking_hills/hocking_hills`. Select the Player Start and press F, or press Play.
- **Follow-ups queued on the [[Board]], each waiting for a go:** tuning the displaced geometry, a material blending pass, and geometry detail added by hand.
