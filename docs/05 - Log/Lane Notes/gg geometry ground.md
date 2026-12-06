---
updated: 2026-12-05
type: lane
---
# Lane gg: the geometry ground

The ground as real geometry, region by region, from the cover maps. Go: D-065.

## The ask

The owner picked every recommended route in [[Ground Cover Technique - Approaches]] on 2026-12-05 (D-065), and added four steers:

1. Use the engine's own features first, experimental ones included. Try them before anything custom.
2. Everything on Nanite.
3. Good parallax is still needed.
4. Use what 5.8 and 5.9 added.

## Branch

`geometry-ground`, worktree `.wt/gg`, cut from `ground-plants` at `0a7727f`. That branch holds `ground-cover` and most of `ground-surface`. None of the three is on main yet: they wait for the owner's look.

## What exists (checked 2026-12-05 on `0a7727f`)

- The grass step: `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/step_grass.py`. `run` at line 86, one grass type per group at line 37. Switches in `tuning.py`: `SCATTER_GRASS` (240), `GRASS_GROUPS` (246), `GRASS_LEAF_LITTER` (249), `GRASS_DYNAMIC_SHADOW` (251). All off.
- A fixture that proved a map drives the grass, 6 of 6: `tools/site2sim-ue/probes/cover_fixture_make.py` and `cover_fixture_mcp.py`, judged by `tools/site2sim-ue/cover_judge.py` (`bright_mask` 165, `blob_centres` 186, `pixels_to_world` 209).
- Mesh facts for the grass scans: `tools/site2sim-ue/probes/grass_mesh_facts.py`. The grass clump scans are not Nanite: masked two-sided cards on LOD 0 and 1, a billboard on LOD 2.
- The working recipe for grass in an editor: [[gp ground plants]], "Run 2". In short: the kit's windowed editor, `grass.FlushCache` after a changed map, frames through the `view_state` route.
- A worktree builds in the main checkout's project: `UEKIT_UPROJECT` (`tools/ue-kit/uekit.py:52`) and `s2sue.py --project` (`tools/site2sim-ue/s2sue.py:377`).
- The memory script: `tools/site2sim-ue/x4/x4_8_memory.py` (on main since `76d10c2`).
- The recipe and the budget, read and not run: [[Geometry Ground in UE 5.9]].

## Scope

### Block 1: the patch fixture

Proves the recommended route and the check that tells geometry from a flat material. No site level.

1. **Mesh facts.** For every installed leaf, litter, twig, stone and grass scan in the catalogue: triangles, bounds, height of relief, blend mode, Nanite on or off. A table here. Pick the patch with the most real relief.
2. **A Nanite copy.** Duplicate the picked mesh into `/Game/Sites/_probe/gg_patch/` and turn Nanite on for the copy. A Fab asset is never saved.
3. **The fixture.** One 126 m landscape (127 x 127 vertices, 1 m quads), not Nanite, one grass type, one variety, 2 per m2 (the engine's 200 per 100 m2), end cull 60 m. Under `/Game/Sites/_probe/gg_fixture/`.
4. **The geometry judge**, pure Python with tests in the gate:
   - Check A, Nanite cover: the green share of ground pixels in the Nanite mask view at 20 degrees pitch.
   - Check B, depth fit: fit a plane to each 64 x 64 tile of a float depth frame, RMS in cm, and the share of tiles over 1 cm.
   - Each with one true pass (grass on) and one true fail (`grass.Enable 0`).
5. **The half map.** West half 0, east half 1. Both checks follow the map, half by half.
6. **The frame cost** at end cull 30, 60 and 100 m: GPU Scene MiB, visible Nanite clusters, frame and GPU time, the card's peak. Against 48 bytes per instance.
7. **Frames:** eye height (1.7 m), 10 m back at 20 degrees, 60 m up. Before and after, as sheets.

### Block 1, run (2026-12-05)

Branch `geometry-ground`, worktree `.wt/gg`, the main checkout's project through `UEKIT_UPROJECT`, the kit's windowed editor. Outputs in `.wt/gg/.runs/gg/` (not in git).

**Run, not read:** the mesh facts, the nanite copy, the fixture, checks A and B with a true pass and a true fail each, the half map, frame and GPU time at three culls, GPU Scene MiB, the built instance counts, the card's peak, the lit frames.
**Read, not run:** the 48 B per instance (from [[Geometry Ground in UE 5.9]]), the 16 MiB GPU Scene step, the radius rule. Visible Nanite clusters were not read (below).

*Step 1, mesh facts* (`probes/gg_mesh_facts.py`, commandlet). Medium tier, the rule file's leaf, litter, twig, stone and grass scans. Height of relief is the bounds' z extent, which includes what sits below the pivot. Full table per mesh: `.runs/gg/logs/mesh_facts.json`.

| Scan | Kind | Meshes | Triangles, LOD 0 | Widest, cm | Z extent, cm | Blend | Nanite |
|---|---|---|---|---|---|---|---|
| rbtpO | leaves, leaf pile | 3 | 648 to 1835 | 99 to 169 | 6.7 to 8.6 | masked | off |
| rbrkA | leaves, dead leaves | 3 | 910 to 2702 | 66 to 118 | 7.8 to 8.4 | masked | off |
| rbtnZ | leaves, dead leaves | 3 | 358 to 1643 | 79 to 173 | 6.0 to 8.8 | masked | off |
| wd0pcgibw | twig, oak branch | 1 | 1442 | 259 | 33.9 | opaque | on |
| tliiadmva | stone, mossy | 4 | 958 to 1870 | 13 to 34 | 7.7 to 18.4 | opaque | on |
| vd3ffgp | stone, boulder | 1 | 2816 | 284 | 149.0 | opaque | on |
| vmiibgl | stone, sandstone | 1 | 1054 | 48 | 30.4 | opaque | on |
| vdkjab2iw | stone, pebbles | 6 | 902 to 1268 | 6 to 20 | 4.5 to 12.0 | opaque | on |
| rhlxZ | stone, concrete chips | 10 | 608 to 1216 | 6 to 14 | 2.4 to 6.2 | opaque | on |
| tlemci1hw | stone, asphalt chunk | 1 | 1854 | 12 | 2.5 | opaque | on |
| vmkicft | stone, sandstone slab | 1 | 1876 | 358 | 317.7 | opaque | on |
| vmkicct | stone, sandstone slab | 1 | 2450 | 258 | 202.0 | opaque | on |
| wfstcdnaw | stone, mossy boulder | 1 | 2118 | 198 | 129.6 | opaque | on |
| ujjkdhwiw | stone, cobble | 1 | 798 | 6 | 3.5 | opaque | on |
| ulfubbliw | stone, rounded cobble | 1 | 510 | 8 | 2.1 | opaque | on |
| rbdoo | grass clumps | 3 | 476 to 3660 | 61 to 75 | 21.3 to 26.3 | masked | off |
| rbEkI | tall grass | 3 | 838 to 3050 | 68 to 166 | 90.3 to 106.1 | masked | off |
| rbDjZ | clover | 3 | 288 to 472 | 75 to 79 | 13.8 to 15.8 | masked | off |
| skFjJ | meadow grass | 5 | 1240 to 3296 | 55 to 112 | 48.9 to 169.4 | masked | off |
| rbEla | wild tall grass | 3 | 208 to 1488 | 55 to 101 | 57.0 to 64.2 | masked | off |
| tefocd1r | swamp grass | 8 | 396 to 8030 | 19 to 59 | 34.2 to 101.0 | masked | off |
| slBjG | reed | 6 | 564 to 7102 | 28 to 86 | 37.5 to 87.5 | masked | off |

Every 3D scan is already Nanite, every plant scan is not. The pick: `SM_rbtnZ_VarA` (dead leaves), the flat patch with the most z extent (8.8 cm) and the widest footprint (165 x 172 cm). Its z min is -5.6 cm, so about 3 cm stands above the pivot.

*Step 2, the nanite copy* (`probes/gg_patch_make.py`, commandlet): `/Game/Sites/_probe/gg_patch/SM_gg_rbtnZ_VarA_nanite`, Nanite on, valid Nanite data, 1,643 Nanite triangles and 2,243 vertices (the same as LOD 0, so no reduction). Python gives no cluster count (1,643 / 128 is at least 13, reasoned). The Fab mesh was only read.

*Step 3, the fixture* (`probes/gg_probe.py`, driven by `probes/gg_fixture_mcp.py`): `/Game/Sites/_probe/gg_fixture/gg_fixture`, one component of 2 x 2 sections of 63 quads (127 x 127 vertices, 1 m quads), landscape Nanite off, a sun, a sky light and an atmosphere, a lit soil colour, the map's red into one grass type with one variety. The engine's own count (`log LogGrass Verbose`, the line `ASYNC GRASS INSTANCES COMPLETE`): **32,041 instances** in 1 cell at 200 per 100 m2 (31,750 wanted, inside 15,000 to 50,000), 158,404 in 4 cells at 1000 per 100 m2. Grass components held within 41 to 44 s each time.

*Step 4, the judge* (`geometry_judge.py`, numbers in `geometry_judge.json`, 7 tests). The check pose is 10 m back at 20 degrees down (3.64 m up), looking north along x = 63.5 m, 1280 x 768, fov 90. Check A uses the capture tool's `VisualizeNanite` with sub-mode `Mask` (the research's names were right). Check B uses a `SceneCapture2D` with `SCS_SCENE_DEPTH` into an `RTF_RGBA32F` target, read with `read_render_target_raw`. 180 tiles of 64 x 64 are ground, the top 3 rows are sky and left out.

| Case | Check A green share | Check B tiles over 1 cm | B median RMS | A | B |
|---|---|---|---|---|---|
| leaves 200, grass on (run 1) | 0.088 | 0.00 | 0.29 cm | fail | fail |
| leaves 200, grass on (run 2) | 0.077 | 0.00 | 0.29 cm | fail | fail |
| `grass.Enable 0`, flat ground | 0.000 | 0.00 | 0.0002 cm (max 0.005) | true fail | true fail |
| leaves 1000 (the cap, 10 per m2) | **0.598** | 0.00 | 0.48 cm | **pass** | fail |
| mossy stone `tliiadmva` 001 at 200, the stand-in | 0.187 | **0.967** | 4.72 cm | fail | **pass** |

So each check has one true pass and one true fail, but not on the same patch. The judge is right on the flat ground (0.005 cm at worst, far under 1 cm). The leaf patch is geometry, its median tile about 60 times the flat ground's worst tile, but its leaves lie flat: no leaf density passes the brief's 1 cm bar. That is the brief's "no scan has 1 cm of real relief" case for leaves, so B's true pass is the stone stand-in. A's 0.5 bar and B's 1 cm bar are kept as set before the run.

*Step 5, the half map* (west 0, east 1, leaves 200): west A 0.000, B median 0.0002 cm (true flat, both pass as flat). East A 0.089, B median 0.28 cm, the same as the full map. Both checks follow the map half by half. The cover edge leans past the middle line near the camera because a 1.7 m patch reaches over its vertex. Frame `frames/mask_half_on.png`, `frames/half_map_back10.png`.

*Step 6, the cost* (leaves 200, the check pose, CSV profiler over 6 s, `rhi.DumpResourceMemory summary Name=GPUScene`, nvidia-smi):

| | Grass off | Cull 30 m | Cull 60 m | Cull 100 m |
|---|---|---|---|---|
| GPU ms | 5.35 | 6.23 | 6.44 | 6.58 |
| Frame ms (editor, game thread bound) | 12.26 | 12.80 | 13.33 | 12.91 |
| GPU Scene MiB | 16.81 | 16.81 | 16.81 | 16.81 |
| Card at the pose, MiB | 5,325 | 5,297 | 5,482 | 5,259 |

- 32,041 x 48 B = 1.47 MiB, 158,404 x 48 B = 7.25 MiB. Both fit the first 16 MiB GPU Scene chunk, so the buffer reads the same in every column. The 48 B is not proven by this, only not contradicted.
- The instance count is the same at every cull: the camera sits inside the one cell, and whole cells are built.
- The CSV's `GPUSceneInstanceCount` read 8 in every window, grass on or off. It is a global stat that more than one scene writes, so it is no count of this scene. Not used.
- Visible Nanite clusters: not read. `NaniteStats` draws with shader print on screen only, and `CaptureEditorViewport` returned a different viewport without it (`frames/nanitestats_*.png`).
- Card peak: 6,430 MiB (run 1), 6,145 MiB (run 2), with 1,921 to 1,971 MiB before the editor. Under the 7,800 MiB stop.

*Step 7, frames.* Sheets, before (grass off) left: `.runs/gg/sheets/eye_1p7m.png`, `back10_pitch20.png`, `up_60m.png` (leaves 200), and `.runs/gg/sheets/leaves_200/`, `leaves_1000/`, `stone_200/` at eye height.

| Sheet | Verdict | Why |
|---|---|---|
| eye height, leaves 200 | Not yet | Real leaves with their own shadows and parallax, but the soil shows between them everywhere |
| 10 m back, leaves 200 | Not yet | The same, 8 percent green share |
| 60 m up, leaves 200 | Not yet | No leaves at all: from 60 m up every patch is past the 60 m end cull, so after equals before |
| eye height, leaves 1000 | Works for cover near the camera | The floor reads as leaf litter to about 40 m. Still flat in depth (0.48 cm) |
| eye height, stone 200 | Works as geometry | Stones with shadows and parallax. A stand-in, not a forest floor |

Logs: `.runs/gg/logs/run1.txt`, `run2_variants.txt`, `mesh_facts.json`, `patch_make.json`. Numbers: `.runs/gg/results_run1.json`, `results_variants.json`.

**Not verified (block 1):** visible Nanite clusters. The 48 B per instance (under the 16 MiB step). Frame cost of leaves 1000 and of the stone. The 60 m up frame with a longer cull. Shadow cost alone. The leaf patch's relief above ground (only the bounds were read). Lumen on the grass.

### Block 2: experimental routes on the same fixture

Set on 2026-12-05 from block 1 and the research ([[Engine Features for the Ground, 5.8 and 5.9]], on main). Block 1 left two faults: the leaf patch covers 8 percent at 2 per m2 and 60 percent at the cap, and its leaves lie flat (0.3 to 0.5 cm against a real floor's 2 cm). The orchestrator's own second reading of block 1's depth and mask frames gave the same verdicts.

The target, from [[What Makes Ground Look Real]]: a closed floor, so check A at 0.9 or more, and check B with half the tiles over 1 cm.

Each route is one probe file behind its own switch, judged by block 1's checks and cost table. A plugin or setting a route needs goes on the editor's command line, never in the project's files.

Part A, one builder:

1. **The plain route at full density.** The nine leaf meshes as nine varieties, 10 per m2 each. It is the baseline for cover and cost.
2. **A Nanite assembly litter tile**, placed by the grass system. A 2 m tile built by the engine's assembly builder from the leaf scans, the leaf pile and the oak branch, with enough parts for full cover and small tilts and lifts for relief. Three tiles from three seeds. Cover needs about 33 patch parts per m2 by block 1's numbers (60 percent at 10). The view cap on assembly parts is 262,144 by default and can be raised.
3. **The voxel setting** for the far look: none, preserve area and voxelize on the same mesh, from 60 m up with the cull past the camera.
4. **Per-instance occlusion queries**, on and off, by GPU time.
5. **Visible Nanite clusters**, which block 1 could not read.

Part B, a second builder after part A: **Epic's PCG grass recipe on the GPU**, reading the same grass map, with no cap of 10 per m2.

### Block 2 part A, run (2026-12-06)

Same fixture and pose as block 1. Outputs in `.wt/gg/.runs/gg/block2/` (not in git): `s1/` (routes 1 and 2 round 1), `s2/` (rounds 2 to 4 and the voxel setting), `logs/`, `routes_s*.json`. Plugins went on the command line only (`uekit.py editor --ue-arg`, new).

**Run, not read:** nine Nanite leaf copies (`gg_patch_make.py`, `GG_JOBS`), the assembly tiles (`gg_tile_make.py`, recipe `gg_tile.json`), routes 1 and 2 by the grass system, checks A and B, built counts, occlusion queries 0 and 1, the shape preservation trio, lit frames. **Read, not run:** the part-cap fix (not needed, below), the CSV GPU time's meaning across sessions.

**The assembly builder works from Python** with `-EnablePlugins=NaniteAssemblyEditorUtils` in a commandlet: `NaniteAssemblyStaticMeshBuilder.begin_new_static_mesh_assembly_build`, `add_assembly_parts` per part mesh, `finish_assembly_build`. A 2 m tile of 130 leaves is about 170,000 Nanite triangles and 7 material slots. The finished tile **draws as a grass variety** (2,704 per variety, 8,112 in all). A plain actor of the same tile also draws (`s1/frames/r2_tile_round1_placed_eye.png`). The parts were Nanite copies, and the Fab oak branch (already Nanite) went in as is. Masked leaves draw on parts.

| Route | A | B median | B share > 1 cm | Instances or parts | GPU ms (same session floor) | Card peak MiB | Verdict |
|---|---|---|---|---|---|---|---|
| 1, plain, 9 leaves x 1000 per 100 m2 | **0.975** | 0.50 cm | 0.00 | 1,425,636 instances | 15.18 | 6,553 | Not yet: closed but flat |
| 2 round 1, 130 leaves, 2 to 4 twigs, tilt 4, lift 0-4 | **0.981** | 5.56 cm | **1.00** | 8,112 tiles, about 1.08 M parts | 13.47 | 6,364 | Not yet: a carpet of branches |
| 2 round 2, no twigs, tilt 4, lift 0-4 | 0.47 | 1.45 cm | **1.00** | 8,112 tiles, 1.05 M parts | 2.26 (floor 2.21) | 6,346 | Not yet: A fails (shape preservation, below) |
| 2 round 3, tilt 8, lift 0-6 | 0.46 | 2.22 cm | **1.00** | same | 2.19 | 6,346 | Not yet: same |
| 2 round 4, tilt 12, lift 0-8 | 0.45 | 3.15 cm | **1.00** | same | 2.20 | 6,346 | Not yet: same |
| 2 round 2 tile, Preserve Area, 1 variety at 50 | **0.999** | 1.26 cm | **0.99** | 8,100 tiles | not measured | 6,346 | **Works** |

- The card column is the peak up to that row. The whole-session peaks: 6,983 MiB (session 1) and 6,346 MiB (session 2), under the 7,800 stop.
- Session 1's floor was not measured, so its GPU times only compare with each other (route 1 costs 1.7 ms more than round 1). Session 2's GPU time read 2.2 ms with the grass on or off, so it did not see the grass: **the cost of the winning route is not known.** GPU Scene: 80.8 MiB for route 1, 16.8 MiB for the tiles.
- Rounds 2 to 4 drew no twigs: `twigs` was [0, 1] and seeds 1 to 3 all drew 0. The 2 to 4 of round 1 is far too many (about 1.5 branches per m2).
- **Why rounds 2 to 4 fail A:** with shape preservation None, Nanite thins the masked leaves as it simplifies, so the floor opens with distance (A 0.50 at the check pose, 0.14 at 60 m up, 0.0 at 120 m). Preserve Area keeps it closed. The part cap was not the cause, so `r.Nanite.MaxVisibleAssemblyParts` stayed at 262,144.

*The voxel setting* (round 2 tile s1, one variety at 50 per 100 m2, end cull 300 m), check A at the check pose, 60 m up and 120 m up: None 0.50, 0.14, 0.00. Preserve Area 0.999, 0.999, 0.998. Voxelize 0.968, 0.998, 0.997. Preserve Area keeps the colour of the near floor. Voxelize also closes the floor but shifts it to a flat yellow green (`s2/frames/vox_*/up_60m.png`). The 120 m up lit frames are blown out white in all three and the before frame, so only the mask is read there.

*Occlusion queries* `r.InstanceCulling.OcclusionQueries` 0 against 1, check pose: route 1 15.18 against 15.27 ms, round 1 13.47 against 13.45 ms. No gain.

*Visible Nanite clusters:* still not read. `GetStatCounters` reads stat groups, and `STATGROUP_Nanite` has no visible cluster counter (read in the source). A cap of 64 on `r.Nanite.MaxVisibleClusters` and on the part cap for 3 s logged no overflow line, though `NaniteFeedback.cpp` should log one. Not traced further.

*Frames:* sheets in `s1/sheets/<route>/` and `s2/sheets/<route>/`, before (grass off) left. Eye height for rounds 3 and 4 shows a closed, lumpy leaf floor with its own shadows and no leaf in the air. Route 1 reads as fine noise from 10 m. A real hardwood floor in autumn looks closest to round 4 near the camera: overlapping leaves in drifts, a few sticks, no soil.

**Best route:** the assembly tile with Preserve Area. Next: one run of round 4's tile with Preserve Area and 0 to 1 twigs, with the eye frame and a cost row against its own floor.

**Not verified (block 2 A):** the winning route's cost, an eye frame of the Preserve Area tile, visible clusters, the twig count on a tile that has one, Lumen, the 120 m lit look.

**Checked by the orchestrator (2026-12-06):** the gate on `99237e3`, `PASS gate all (130.7s) - 994 tests, 15 skipped, lint clean`. A second reading of the saved frames with other maths agrees: the Preserve Area tile reads 0.998 green with every depth tile rough, shape None reads 0.29 at the check pose and 0.14 from 60 m up. Seen: route 1 is a closed, flat, noisy carpet. The tile is layered leaves with their own shadows near the camera. From 60 m up Preserve Area holds a closed floor and None thins to soil. Its colour is yellow green where a real autumn floor is brown, which is block 3's colour step.

### Block 2 part C: the tile's cost, and a lawn tile

Set on 2026-12-06. The assembly tile with Preserve Area is the route. Two things are missing before the site: what it costs, and the same route for the lawn.

1. **A GPU time measure that sees the grass.** The same session, the same pose, grass off and on in turn, three times each. Proven on route 1, which is known to be heavy.
2. **The leaf tile, final recipe.** Round 4's tilt and lift with Preserve Area, twigs so that about one tile in three has one. Checks A and B, eye height frames, and the cost at end cull 30, 60 and 100 m, with the grass casting shadows and without.
3. **A lawn tile.** The grass clump scans and the clover as parts of a 2 m tile with Preserve Area, enough parts to close the ground, at a mown height. The same checks, frames and cost.

Part B, Epic's PCG recipe on the GPU, waits: the tile needs under one instance per m2, so the grass system's cap of 10 is no longer in the way. It comes back if the cost says the grass system is the bottleneck.

Later, with block 4: a displaced tile on an even-scale patch.

### Block 3: the site

The forest floor and the lawn on the site level through the winning route, then colour from a runtime virtual texture tuned to the aerial ratios, then the far field in parallax ([[Parallax for the Far Field]]).

### Block 4: displacement

On a fixture with an even scale. The real landscape's scale is not touched.

## Checks

- `python tools/gate.py`, bare, in this worktree.
- The judge's test file runs five times before it counts.
- Every Unreal proof names its frames and its numbers here.

## Not in this lane

- The real landscape's scale and the height encoding.
- Ferns, branches and rocks as accents (later, D-065).
- Trees, light, the pipeline's cover maps.
- Any change to the owner's project files or config. A plugin or a read-only setting a trial needs is passed on the editor's command line.

## Reuse

The landscape grass system, Nanite, the scene capture toolset and the kit's frames are all the engine's or already ours. The only new code is the judge and the probes.

## What the owner flies

Block 1: `/Game/Sites/_probe/gg_fixture/gg_fixture`, and the sheets under `.wt/gg/.runs/gg/sheets/`. Block 3: a site level in its own folder.

## Seams

- A route is one probe file, later one step file. Its switch is one name in `tuning.py`.
- The judge is pure and knows nothing of the route.
- A patch is a row in the rule file: mesh, density, cull.

## Stop

- The same proof fails three times.
- The card passes 7,800 MiB.
- An Unreal process the lane did not start is still there after 15 minutes of waiting.
- No installed scan has real relief. That is a finding: report it.
