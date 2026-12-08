---
updated: 2026-12-06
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

### Block 2 part C, run (2026-12-06)

Same fixture and check pose. Three editor sessions, outputs in `.wt/gg/.runs/gg/block2c/` (not in git): `s1/` (the measure's proof), `s2/` (leaf tiles c4 and c12, lawn 60 and 90 parts), `s3/` (65 parts, the final leaf, lawn rounds 3 and 4), `logs/`, `routes_s*.json`, `sheets/<recipe>/`.

**Run, not read:** Preserve Area copies of the nine leaves, the oak branch and the six grass and clover meshes (`gg_patch_make.py`), the tiles (`gg_tile_make.py`, now one maker for `gg_tile.json` and `gg_lawn.json`), the measure and its proof, checks A and B, built counts, every cost row, the lit frames. **Read, not run:** why part A's second session read 2.2 ms (below), the pass breakdown under the scene render.

**The measure** (`gg_probe.measure`, `gg_cost.py`, numbers in `gg_cost.json`). The number is the CSV profiler's `GPUTime` column, its mean over 6 s at the check pose, the level viewport realtime and invalidated on every slate tick, 1085 x 870 in every row. A second number rides along: the median of 5 captures of the engine's GPU profiler tool (`PerfToolset.GpuProfilerToolset.TriggerGPUProfile`), its graphics queue total. Each session measures its own floor three times with the grass off, and every cost below is GPU ms over that floor.

Proof on the nine plain varieties (1,425,636 instances), off and on in turn three times (`s1/results_s1.json`): off 5.47, 5.45, 5.45 ms, on 15.19, 15.32, 15.20 ms. The load reads 9.78 ms over the floor, the repeats agree within 0.2 and 0.6 percent. The GPU profiler agrees: 4.90 off, 14.88 on. **Pass**, first try. Without the invalidation the same session read 5.40 off and 15.07 on, so the invalidation was not what part A's second session missed. That session's 2.2 ms floor is still not explained, and its tile costs are void. The floor moves between sessions (5.46 ms in s1, 4.03 ms in s2 and s3), which is why each row is read against its own session.

| Recipe | A | B median | B > 1 cm | Tiles | Parts | GPU over floor, 30 / 60 / 100 m | Card peak MiB | Verdict |
|---|---|---|---|---|---|---|---|---|
| leaf c4: 130 parts, tilt 4, lift 0-4 | 0.980 | 2.68 cm | 1.00 | 8,112 | 1.06 M | 5.34 / 8.68 / 10.00 | 5,755 | Not yet: cost, and the same branch repeats at 10 m |
| leaf c12: 130 parts, tilt 12, lift 0-8 | 0.983 | 3.32 cm | 1.00 | 8,112 | 1.06 M | 5.48 / 8.85 / 10.05 | 5,776 | Picked: the best look |
| leaf c12, 65 parts | 0.976 | 4.10 cm | 1.00 | 8,112 | 0.53 M | - / 5.10 / - | 5,728 | Not yet: still over 3 ms |
| **leaf final**: c12, twig tile at 5 per 100 m2 | 0.982 | 3.26 cm | 1.00 | 8,041 | 1.05 M | 5.45 / 8.71 / 9.82 | 6,407 | **Works** on the look, **not yet** on cost |
| lawn p60: 60 parts, 50 per 100 m2 | 0.181 | 2.71 cm | 1.00 | 8,112 | 0.49 M | 10.10 / 12.36 / 12.72 | 6,424 | Not yet: soil between the tiles |
| lawn p90: 90 parts, 50 per 100 m2 | 0.707 | 3.38 cm | 1.00 | 8,112 | 0.73 M | 17.03 / 20.74 / 21.73 | 5,892 | Not yet: holes, 20 ms |
| lawn r3: p60 tiles at 100 per 100 m2 | 0.564 | 3.95 cm | 1.00 | 15,987 | 0.96 M | 18.00 / 22.31 / 23.07 | 5,871 | Not yet: a weedy pasture, 22 ms |
| **lawn r4**: r3 with the tile Voxelize | **0.911** | 3.28 cm | 1.00 | 15,987 | 0.96 M | - / 10.22 / - | 5,857 | **Not yet**: closed, but a seam at 12 m, clover-heavy, 10 ms |

- Floors: s2 4.03 ms (4.02, 4.02, 4.04), s3 4.04 ms (4.05, 4.03, 4.03). Frame ms over the floor at 60 m: leaf final 4.3, lawn r4 4.2, lawn r3 16.2 (floor 11.9, the editor is game thread bound).
- Tiles are the engine's built count (`LogGrass`). Every cell is built at every cull, so the cull changes only what is drawn. Parts are tiles times parts per tile.
- **Shadows** at 60 m: c12 8.85 with the grass casting dynamic shadows, 8.32 without (0.5 ms). c4 8.68 and 8.40.
- **65 parts** (the brief's fallback past 3 ms): A 0.983 to 0.976, so the floor stays closed (one layer of leaves, a little dark soil between), and the cost drops from 8.85 to 5.10 ms. Still over 3 ms. Cost falls with parts (8.85 at 130, 5.10 at 65), so a straight line meets 3 ms near 30 parts, which would open the floor. Not run.
- Most of the cost is the main view, not shadows or building: masked leaves and grass blades go down Nanite's programmable raster, and every layer near the camera is shaded. The lawn costs more per tile than the leaves because its blades overlap more. The pass breakdown under `SceneRender - ViewFamilies` was not read (the capture holds it, the parser stops one level up).
- Card peaks per session: 6,364, 6,492 and 6,407 MiB, with about 1,970 before the editor. Under the 7,800 stop.

**Twigs.** One tile in three (seed 1) has one branch, checked in the maker's output (`logs/tile_c12.json`: s1 1 twig, s2 and s3 none). At 50 tiles per 100 m2 that is a branch every 6 m2, the same Fab branch each time, and it reads as a repeat at 10 m (`sheets/leaf_c4/back10_pitch20.png`). The final recipe keeps the tile and places the twig tile at 5 per 100 m2 and the other two at 22.5: a branch every 20 m2, half buried by the lifted leaves. A was unchanged (0.982).

**The lawn.** The clump and clover scans are scaled in height only, z scale 0.25 to 0.78 (clumps 0.25 to 0.49 of a 20 to 25 cm top, clover 0.41 to 0.78 of a 13 to 15 cm top), so each part stands 6 to 10 cm. Four rounds, the cap: 60 parts, 90 parts, 60 parts at double the placement, and the same with the tile Voxelize. With Preserve Area the thin blades vanish with distance (only the clover shows from 60 m up, `sheets/lawn_p90/up_60m.png`). Voxelize closes the far floor and halves the cost, but switches at about 12 m with a visible band. Near the camera every round reads as short rough grass with clover and bare spots, a pasture more than a mown lawn: the scans are wild clumps, not turf, and squashing them lays the blades flat instead of making them dense.

**Frames, looked at** (`sheets/<recipe>/`, before left):

| Sheet | Verdict | Why |
|---|---|---|
| leaf final, eye height | Works | A closed autumn floor of layered leaves with their own shadows, branches half buried, no leaf in the air seen |
| leaf final, 10 m back | Works | No tile repeat seen. The colour is yellow green where a real floor is brown (block 3's colour step) |
| leaf final, 60 m up | Works | Closed to the far edge, branches show as fine dark lines |
| lawn r4, eye height | Not yet | Rough grass and clover with bare soil spots, not a mown lawn |
| lawn r4, 10 m back | Not yet | A band at about 12 m where the voxels take over |
| lawn r4, 60 m up | Works for the far look | A closed even green floor |

**The final recipes**, for the site step:

- **Leaf litter** (`gg_tile.json`): a 2 m Nanite assembly tile of 130 parts on a jittered 12 x 12 grid, each one of the nine leaf scans (rbtpO, rbrkA, rbtnZ, Var A to C) as a Nanite copy with Preserve Area, random yaw, tilt up to 12 degrees in a cone, lift 0 to 8 cm. Tile Preserve Area. Seeds 1, 2, 3, seed 1 with one oak branch (wd0pcgibw, Nanite copy, Preserve Area) lying flat. Placed by the grass system at 5, 22.5 and 22.5 per 100 m2, end cull 60 m, dynamic shadows on.
- **Lawn** (`gg_lawn.json`): a 2 m Nanite assembly tile of 60 parts on a jittered 8 x 8 grid, grass clumps (rbdoo Var A to C) at weight 5 each and clover (rbDjZ Var A to C) at 1 each, Nanite copies with Preserve Area, random yaw, tilt up to 6 degrees, height scaled to 6 to 10 cm, no lift. Tile Voxelize. Seeds 1, 2, 3 at 33.3 per 100 m2 each, end cull 60 m. Not yet: the best of four rounds, kept so the next try starts from it.

**Next:** cost is the gap for both. The leaf floor needs about a third of its cost: fewer parts with bigger leaf clusters, or a shorter end cull for the tile with a far field from block 3's material. The lawn needs a different source: a turf scan or Nanite foliage built for density, not wild clumps squashed flat. Both are new lanes, for the owner.

**Not verified (block 2 C):** the pass breakdown inside the scene render. The cost of 30 parts. The lawn's cost at 30 and 100 m with Voxelize. Leaves in the air were looked for in 1280 x 768 frames only. Lumen on the grass. The 2.2 ms reading of part A's second session.

**Checked by the orchestrator (2026-12-06):** the gate on `ad65f4f`, `PASS gate all (130.6s) - 1005 tests, 15 skipped, lint clean`. Seen: `sheets/leaf_final/eye_1p7m.png` is a closed floor of layered leaves with shadows and a few half buried branches, the best ground so far, with too many fresh green leaves for autumn. `sheets/lawn_r4_vox/eye_1p7m.png` is clover and rough grass with bare patches and a band where the voxels take over, not a lawn. The 3 ms line in the brief was the orchestrator's own number, not the owner's: the budget for the ground is the owner's call.

**Where it stands:** the route is proven on look and by both checks, for leaves. Open, in the order recommended: read the pass breakdown and run one tile with an opaque material, to learn whether the mask is the cost. Then the site step with the leaf tile behind a switch, at a cull and a part count the cost allows, measured with trees on. The lawn waits for a turf source.

### Block 2 part D: the turf pull, and the lawn tile again

Set on 2026-12-06. Go: D-066. Part C's lawn failed on its source: wild clumps squashed flat. This part pulls a turf source and builds the tile again. One builder, the Unreal slot.

1. **The need.** One new row, `lawn_turf`, in `tools/site2sim-ue/assets/needs_hocking_hills_ground.json`: a short, dense lawn or turf plant, free Quixel. Query words such as lawn, turf, mown grass, short grass, lawn grass. Mid tier, 3 installs at most.
2. **Scout, then install.** `scout --only lawn_turf --no-install` first, and the ranked table goes here with each candidate's species. A cool-season turf fits Ohio. A warm-season one, such as kikuyu, is a stand-in by form and is named as one. Then the top picks: 3 installs and 1 GB at most. Each gets a catalogue row with source, date and license.
3. **Mesh facts** for each new scan: triangles, footprint, blade height, blend mode, Nanite.
4. **The turf tile**, a new recipe file beside `gg_lawn.json`, which stays as the baseline. Nanite copies with Preserve Area under `/Game/Sites/_probe/gg_lawn/`. Real size first: a height scale only where the scan stands over 10 cm, and the scale is named.
5. **Checks, frames and cost**, as in part C: checks A and B at the check pose, the three sheets, and the cost over the session's floor at an end cull of 15, 30 and 60 m.
6. Four recipe rounds at most.

The target: check A at 0.9 or more, half of check B's tiles over 1 cm, 3 ms or less over the floor at the picked end cull (D-066), and at eye height a mown park lawn: even, dense, 6 to 9 cm tall, no soil, no band where a far form takes over.

Past the tile's end cull the lawn is the ground material's job, the grass surface already on main.

### Block 2 part D, run (2026-12-06)

Same fixture, poses and measure as part C. Three editor sessions, outputs in `.wt/gg/.runs/gg/block2d/` (not in git): `r1/`, `r2/`, `r3/` (frames, sheets, results), `raw*/` (the scout's saved replies), `thumbs/` (listing thumbnails), `logs/`, `routes_r*.json`.

**Run, not read:** the scout (three passes, the last one installing), the installs, mesh facts, Nanite copies with Preserve Area, the tiles, three fixture rounds with checks A and B, built counts, every cost row, the lit frames. **Read, not run:** the species of the two Grass Clumps listings (not stated), why the cost at 15 m sometimes reads over the cost at 30 m.

**The scout.** Need `lawn_turf` in `needs_hocking_hills_ground.json`. Pass 1 (wanted lawn, turf, short, grass) ranked Kikuyu Grass, Tall Grass and one Grass Clumps: 209 found, 40 read, 0 rejected, but Tall Grass is not turf. The thumbnails showed four short dense patches. Pass 2 tuned the words (wanted lawn, turf, grass, green, healthy, patch, park, ground, cover; unwanted adds dead, dry, sedge, tall, tufted) and pass 3 installed its top 3. 55 MB in all, nothing untracked under `ue/Content`. The nine Megaplants listings in the search were never read (no grass word in the title).

| # | Listing | Title | Scan | Species | Tags (short) | Score |
|---|---|---|---|---|---|---|
| 1 | 3818b256 | Grass Clumps | rbptq | not stated | Lawn, Garden, Green, Ground, Healthy, Patch | 15.5 |
| 2 | 70b6ac17 | Grass Clumps | rbojr | not stated | same | 15.5 |
| 3 | 4a7f5036 | Kikuyu Grass | wiljearqx | kikuyu, a warm-season lawn grass: a stand-in by form for an Ohio cool-season lawn | Lawn, Ground, Cover, Park, Perennial | 14.5 |
| - | e6d0a66a | Grass Clumps | - | not stated | Lawn, Garden, Healthy, Park, Lush | 13.5, not installed |

**Mesh facts** (`logs/mesh_facts.json`). All masked, none Nanite as installed. Top is the height above the pivot.

| Scan | Vars | LOD 0 triangles | Footprint cm | Top cm | LODs |
|---|---|---|---|---|---|
| rbojr | A to C | 188 to 864 | 85 x 79 to 86 x 85 | 20 to 23 | 3, cards |
| rbptq | A, B (C left out, 31 x 18 cm) | 324, 1,135 | 97 x 95, 113 x 105 | 31, 32 | 3, cards |
| wiljearqx | A to H | 4,253 to 15,877 | 34 x 36 to 115 x 118 | 23 to 52 | 4, blade geometry |

Every scan stands over 10 cm, so every part is scaled in height only to 6 to 9 cm: z scale 0.12 to 0.45 (kikuyu 0.12 to 0.39, clumps 0.19 to 0.45), read from the maker's output.

**The recipe** (`gg_turf.json`): parts on a jittered grid in a 2 m tile, kikuyu Var A to H at weight 2 each, the five clump meshes at 1 each, tilt up to 4 degrees, no lift, Nanite copies with Preserve Area under `/Game/Sites/_probe/gg_lawn/`.

| Round | A | B median | B > 1 cm | Tiles | Parts | GPU over floor, 15 / 30 / 60 m | Card peak MiB | Verdict |
|---|---|---|---|---|---|---|---|---|
| r1: 24 parts, tile Preserve Area, 3 seeds at 12.5 per 100 m2 | 0.031 | 1.81 cm | 0.88 | 6,075 | 0.15 M | 4.30 / 5.48 / 5.70 | 6,526 | Not yet: half soil, 5 ms |
| r1 vox: the same, tile Voxelize | 0.136 | 1.56 cm | 0.86 | 6,075 | 0.15 M | 3.43 / 2.78 / 3.21 | same session | Not yet: half soil |
| r2 grid: 48 parts, Voxelize, seed 1 alone at 26 per 100 m2, jitter 0 | 0.244 | 1.72 cm | 0.97 | 4,225 | 0.20 M | 5.10 / 3.89 / 5.48 | 6,793 | Not yet: even, soil between plants |
| r2 random: the same tiles, 3 seeds at 8.67, jittered | 0.223 | 1.40 cm | 0.84 | 4,332 | 0.21 M | - / 4.21 / 4.90 | same session | Not yet: holes where tiles miss |
| **r3 grid**: 96 parts, otherwise r2 grid | **0.459** | 1.94 cm | **0.99** | 4,225 | 0.41 M | 3.98 / 5.70 / 6.54 | 6,606 | **Not yet**: the best look, still soil, 4 to 6.5 ms |

- Floors: r1 4.43 ms (5.22, 4.04, 4.04: the first row was a warm up, read against the two steady rows r1's costs are 0.39 ms higher), r2 5.48 ms (5.51, 5.50, 5.44), r3 4.13 ms (4.13, 4.13, 4.13). Every floor sits inside 3 to 7 ms and every built count over 4,000.
- **Shadows** at 30 m on r3: 5.70 ms with the grass casting dynamic shadows, 3.71 ms without. A third of the cost.
- The 15 m row read over the 30 m row twice (r1 vox, r2 grid), so a row carries about 0.7 ms of noise at this size.
- **Why A stays low:** the check counts pixels that are wholly Nanite green. Blades this thin are under a pixel at 10 m, so a blade over soil reads as a pale mixed pixel and counts as neither. Doubling parts from 48 to 96 nearly doubled A (0.24 to 0.46) and added 1 to 2 ms. A straight line puts 0.9 near 4 times r2's parts, over 10 ms.
- **The grid placement** (one seed, jitter 0, a 1.96 m spacing) closed more ground than three seeds at random for the same count (A 0.244 against 0.223, B over 1 cm 0.97 against 0.84) and costs the same. It shows the one tile's bare spots as a faint repeat from 10 m.
- Preserve Area on the tile cost 0.9 to 2.7 ms more than Voxelize and closed less (r1).

**Frames, looked at** (`r3/sheets/turf_r3grid/`, `r3/sheets/turf_r3grid_far/`, before left), against a mown park lawn:

| Sheet | Verdict | Why |
|---|---|---|
| r3 grid, eye height | Not yet | Green, even and short near the camera, but soil shows between plants, and the blades lie flat. It reads as a thin young sward, not a dense mown lawn |
| r3 grid, 10 m back | Not yet | Soil patches in a faint repeat of the one tile, pale yellow tops past 20 m |
| r3 grid, 60 m up | Not yet | Close to closed and even, soil specks, a pale dry yellow green, a faint grid |
| r1 and r2, all three | Not yet | Patches of grass on soil (r1), or an even but thin cover (r2) |

**Best recipe:** r3 grid, kept in `gg_turf.json` so the next try starts from it: 96 parts, tile Voxelize, seed 1 placed alone at 26 per 100 m2 with jitter 0, end cull 30 m. It is not a lawn and not inside 3 ms: 5.70 ms at 30 m, 3.71 without the grass shadow, 3.98 at 15 m.

**Answer:** no. The turf scans do not make a mown lawn inside 3 ms on this card. They are better than part C's clumps (even, short, no clover, no seam band seen), but the blades are thin and the ground needs four times the parts to close. Ways on, for the owner: a lawn-coloured ground under the tile (the grass surface on main) so the gaps read green, with the tile at 15 m and no shadow (about 2 to 3 ms, A low by design); or a source with wider, denser blades; or check A read with the mixed pixels counted for fine grass.

**Not verified (block 2 D):** the species of the two Grass Clumps scans. The tile over the lawn-coloured ground. Shadows off at 15 and 60 m. A at the picked end cull (A was read at 60 m only). Kikuyu alone against the mix. The pass breakdown inside the scene render. Lumen.

**Checked by the orchestrator (2026-12-06):** the gate on `e8889e3`, `PASS gate all (132.4s) - 1022 tests, 15 skipped, lint clean`. Seen, `r3/sheets/`: at eye height short green plants with brown soil between them over about half the ground. From 10 m back the bare patches repeat. From 60 m up a pale yellow green floor with soil specks in a faint grid. Not a lawn. The bar was the orchestrator's and fits leaves, not blades: check A at 0.9 asks the geometry to hide the soil, and under a real lawn the ground is green. Common practice is a grass surface for the lawn's colour and blades only near the camera. So the fourth round, unused here, is the tile over the grass surface at a short end cull with no grass shadow. It is in part E.

### Block 2 part E: the tiles inside 3 ms, over their real surfaces

Set on 2026-12-06. The budget is 3 ms of GPU time over the floor (D-066). The leaf tile reads 5.45 ms at 30 m and the turf tile 5.70 ms. Both were judged over a flat soil colour, which no site has: on a site the forest floor surface lies under the leaves and the grass surface under the lawn. One builder, the Unreal slot.

1. **Where the time goes.** The GPU profiler's passes one level under the scene render, for the floor and for the leaf tile, and the raw capture kept on disk. Pure, with tests.
2. **Is the mask the cost.** One leaf tile whose parts wear an opaque copy of their material, same session, same pose.
3. **A real surface under the tile.** An option on the fixture: the forest floor surface the build uses, or its grass surface, in place of the soil colour. Read only.
4. **The leaf tile's fit.** Parts of 130 and 65, end cull of 15, 20 and 30 m, the grass shadow on and off. The pick is the look that holds inside 3 ms, over the forest floor surface.
5. **The lawn's fourth round.** Part D's best tile over the grass surface, end cull 15 and 30 m, no grass shadow.
6. **Frames:** eye height and 10 m back, where the end of the tiles shows. Check A is read inside the end cull only.

The target: 3 ms or less over the floor for each, a floor that still reads closed at eye height, and no hard line where the tiles end.

### Block 2 part E, run (2026-12-06)

Same fixture, poses and measure as part C. Four editor sessions, outputs in `.wt/gg/.runs/gg/block2e/` (not in git): `l1/`, `l2/` (leaves), `g1/`, `g2/` (lawn), each with `frames/`, `sheets/`, `results_*.json` and `logs/profile_<tag>.json` (the raw GPU profiler captures), plus `routes_*.json`, `logs/` and the makers' sentinels (`opq_make_sentinel.json`, `tile_opq.json`). A first try of `l1` stopped on a malformed routes file before any route, so it is not counted.

**Run, not read:** the parser and its tests, the surface option, the opaque parts and tile, every cost row, the pass breakdowns, the lit frames, one start cull try. **Read, not run:** why the post processing pass switches between 1.6 and 0.5 ms (below), Lumen's async compute cost against the frame.

**Code.** `gg_cost.profile` now also returns `scene_ms` and `passes`, the scene render's passes biggest first, top 12, read inside the render graph's `Scene` scope with the few passes beside it, and the same for the async compute queue (`compute_passes`). `median_passes` takes each pass's median over a row's 5 captures. Each cost row saves its raw captures to `logs/profile_<tag>.json`. `gg_ground.py` (new, pure) finds a build surface the way the ground step does (tier, size, folder rule, real tile size from the land use rules), and `gg_fixture_mcp.py --surface <scan id>` draws its base colour, normal and roughness at that size in place of the soil colour. The default is still the soil colour. `gg_patch_make.py` takes `"opaque": true` per job: each slot gets a new instance of its own material with the blend mode forced opaque, one per parent, so the tile keeps the masked tile's 6 to 7 materials. A route takes `start_cull_m`. The ab floor rows now carry the route's label: two routes with ab rows used to share the tags, so the proof read the last route's floor and the saved captures overwrote each other (found here, the numbers below are read by hand from the row order).

**The floor moves with one pass.** Every session's floor read 5.6 ms, against 4.2 ms in this part's first try and 4.0 to 5.5 ms before. The captures say why: `PostProcessing` reads either 1.6 ms or 0.5 ms and switches between rows on its own (in `l2` between two routes, in `g1` right after the floor rows). Every row below is read against floor rows in the same post state (checked per row from the saved captures). Rows that switched state from their floor are void and were read again.

**Where the time goes** (`l1`, the GPU profiler's medians of 5 captures, graphics queue, ms, over the forest floor surface, all three rows in the 1.6 ms post state):

| Pass | Floor | Leaf 130 parts, 30 m | Opaque 130 parts, 30 m |
|---|---|---|---|
| Nanite::VisBuffer | 0.29 | 4.46 | 2.42 |
| RenderDeferredLighting | 0.51 | 1.07 | 1.07 |
| PostProcessing | 1.60 | 1.67 | 1.67 |
| ShadowDepths | 0.60 | 0.67 | 0.63 |
| BasePass | 0.10 (1 of 5) | 0.38 | 0.37 |
| LumenSceneUpdate | - | 0.26 | 0.28 |
| Nanite::Streaming | 0.11 | 0.21 | 0.28 |
| Graphics queue total | 5.09 | 10.71 | 8.68 |
| Async compute: DiffuseIndirectAndAO | 1.56 | 2.05 | 2.09 |
| Async compute: LumenSceneLighting | 0.47 | 0.79 | 0.83 |

Three quarters of the leaf tile's cost is the Nanite raster (`Nanite::VisBuffer`, +4.2 ms), then lighting the extra pixels (+0.6 ms) and the base pass (+0.3 ms). Shadows add little (+0.1 ms in the pass, 0.3 ms in the rows). Lumen on the async queue grows by 0.8 ms and runs beside the frame.

**Is the mask the cost: about 40 percent.** The opaque tile, same parts, same layout, same session: 3.45 ms over the floor at 30 m against 5.62 masked, a 2.2 ms drop, all of it in the raster (4.46 to 2.42 ms). At 20 m it read about 2.3 ms (one row). The look was meant to be wrong, and at eye height it is close to right: the leaf scans are cut out in their geometry, so the opaque leaves show only slightly straighter edges (`crop_opq_vs_masked.png`, eye height, masked left).

**Rows** (GPU ms over a floor in the same post state, forest floor surface, built 8,041 tiles each; three numbers are three reads, `ab_repeats`):

| Setup | Parts | End cull | Shadow | GPU over floor, ms |
|---|---|---|---|---|
| leaf c12 | 130 | 30 m | on | 5.62 |
| leaf c12 | 130 | 30 m | off | 5.32 |
| leaf c12 | 130 | 20 m | on | 4.23 |
| leaf c12 | 130 | 20 m | off | 3.98 |
| leaf c12 | 130 | 15 m | on | 3.35 (`l1`), 3.49, 3.37, 3.38 (`l2`) |
| leaf c12 | 130 | 15 m | off | 3.16 (`l1`), 3.09, 3.13, 3.11 (`l2`) |
| leaf p65 | 65 | 30 m | on | 3.44 |
| leaf p65 | 65 | 30 m | off | 3.16 |
| **leaf p65** | **65** | **20 m** | **on** | **2.58 (`l1`), 2.66, 2.61, 2.60 (`l2`)** |
| leaf p65 | 65 | 20 m | off | 2.32 |
| leaf p65 | 65 | 15 m | on | 2.24 |
| leaf p65 | 65 | 15 m | off | 2.00 |
| opaque 130 | 130 | 30 m | on | 3.45 |
| opaque 130 | 130 | 20 m | on | 2.34 |
| **turf r3** (grass surface, 4,225 tiles) | 96 | **15 m** | **off** | **1.87, 1.89 (`g2`)** |
| turf r3 | 96 | 30 m | off | 2.59, 2.32 (`g2`) |
| turf r3 | 96 | 15 m | on | 3.89 (`g2`) |

- Floors (CSV GPU time): `l1` 5.62 (5.62, 5.61, 5.64), `l2` 5.64 (5.64, 5.66, 5.63) then 5.53 and 4.18 in the ab floor rows, `g1` 5.69 (5.68, 5.69, 5.69), `g2` 5.66 (5.66, 5.65, 5.66) and 5.58 to 5.64 in the ab floor rows. Every floor sits inside 3 to 7 ms, every built count inside 4,000 to 40,000. Card peaks 6,628, 6,666, 6,700 and 6,033 MiB, under the 7,800 stop.
- `g1`'s three lawn rows all ran in the 0.5 ms post state against floors in the 1.6 ms state, so they are void as costs (0.24, 0.65 and 2.34 ms as read) and `g2` read them again with ab floor rows between, all in one state. `g1`'s frames stand.
- The lawn's grass shadow costs 2 ms at 15 m (3.89 against 1.88), as part D found at 30 m.
- The three reads of each repeated row agree within 0.12 ms, far inside the 0.7 ms noise part D saw. The noise was the post pass switching.
- `l2`'s own proof lines (in `results_l2.json`) read every route against the last route's floor, the tag bug above. Read against their own ab floors the rows are as in the table.

**The end of the tiles.** At every end cull the tiles stop in a hard line: a bright yellow green disc of leaves on a darker brown surface (`l2/sheets/leaf_p65_cull20/back10_pitch20.png`). The line is mostly colour: the leaf scans are greener and lighter than the forest floor scan, and the exposure darkens the surface past them. Start cull, one try (`leaf_p65_cull20_start15`, 15 to 20 m): no change seen, as the engine source says it should be: the Nanite scene proxy keeps only the end cull (`NaniteResources.cpp`, `SetInstanceCullDistance_RenderThread` drops the start). A fade at the tiles' end needs the material (a distance dither or a colour blend toward the surface), not the grass type. The second try was not spent.

**Frames, looked at** (`<session>/sheets/<route>/`, before left):

| Sheet | Verdict | Why |
|---|---|---|
| leaf p65 20 m, eye height (`l2`) | Works | A closed floor of layered leaves with their shadows and half buried branches over the forest floor surface |
| leaf p65 20 m, 10 m back (`l2`) | Not yet | A hard line where the tiles end at 20 m, and one dark gap between tiles on the right |
| leaf c12 15 m no shadow, eye height (`l2`) | Works | Denser than 65 parts, though without the grass shadow the leaves lose their dark gaps and read flatter |
| leaf c12 15 m, 10 m back (`l2`) | Not yet | The hard line comes in to 15 m |
| leaf c12 30 m, eye height (`l1`) | Works | The look of part C over the real surface |
| leaf c12 30 m, 10 m back (`l1`) | Not yet | The line at 30 m |
| leaf opaque 30 m, eye height (`l1`) | Works | Close to the masked tile at 1280 x 768, slightly straighter leaf edges |
| leaf opaque 20 m, 10 m back (`l2`) | Not yet | Closed, the same line at the end |
| turf 15 m no shadow, eye height (`g1`) | Not yet | No soil any more: the grass surface fills the gaps, even and green near the camera. Pale yellow white tops from about 5 m on, and a hard line at 15 m |
| turf 15 m no shadow, 10 m back (`g1`) | Not yet | A pale disc on a darker green surface with a hard edge |
| turf 30 m no shadow, 10 m back (`g1`) | Not yet | The same, and a faint grid of the one tile |
| turf 15 m with shadow, eye height (`g1`) | Not yet | Darker clumps give depth near the camera, but rougher, and the same pale tops and line, for 2 ms more |

Against a mown park lawn (even, dense, 6 to 9 cm, no bare ground, no line where the tiles end): even yes, no bare ground yes, height yes by the maker's numbers; dense near the camera only, and a hard line at the end. Not yet.

**The picks**, written into the recipes for the site step:

- **Leaf litter** (`gg_tile.json`): 65 parts (`SM_gg_tile_c12p65`), end cull 20 m, grass shadow on, placed at 5, 22.5 and 22.5 per 100 m2. **2.6 ms** over the floor, three reads. Check A 0.976 (part C, read at 60 m; the end cull does not change the cover inside it). Runner up: 130 parts at 15 m with no shadow, 3.1 ms, just over. Not yet on the line where the tiles end.
- **Lawn** (`gg_turf.json`): part D's round 3 tile unchanged (96 parts, Voxelize, seed 1 alone at 26 per 100 m2, jitter 0), end cull 15 m, grass shadow off. **1.9 ms** over the floor, two reads. Runner up: 30 m without shadow, 2.3 to 2.6 ms. Not yet on the look: pale tops and the line at 15 m.

**Answer:** the leaf floor fits 3 ms: 65 parts at a 20 m end cull with shadows, 2.6 ms, closed at eye height. The 130 part look fits only past 3 ms (3.1 at 15 m without shadow), or opaque (about 2.3 ms at 20 m, one read). The raster is the cost and the mask is 40 percent of it. The lawn fits too: 1.9 ms at 15 m with no grass shadow, and over the grass surface no soil shows, but it is not a mown lawn yet. Neither ends cleanly: both tiles stop in a hard line, which a start cull cannot soften on Nanite. Ways on, for the owner: an opaque leaf tile (the mask buys little look for 2.2 ms), a fade at the tiles' end in the tile material, and the tiles' colour brought to the surface they sit on.

**Not verified (block 2 E):** why the post processing pass switches between 1.6 and 0.5 ms, and whether the switch shows in the frames. The lawn rows read three times (two here). Rows read once (all but the three repeated). Check A at the picked culls. The opaque tile's look at more than 1280 x 768 and its cost read three times. Lumen's async cost against the frame time. A second start cull try. The lawn at eye height judged by anyone but this builder.

**Checked by the orchestrator (2026-12-06):** the gate on `65b65cc`, `PASS gate all (133.3s) - 1029 tests, 15 skipped, lint clean`. Seen, five sheets. The 65 part leaf floor at eye height is closed and layered. From 10 m back it is a bright yellow green disc that stops dead on a dark brown surface. The opaque tile at eye height is hard to tell from the masked one. The lawn over the grass surface shows no soil, with pale tops and a hard edge at 15 m, and from 10 m the grass surface alone reads more like a lawn than the tile on it. The line is colour first: the scans are fresh and light, the surfaces under them dark. On the site that disc would follow the camera, so colour and the end of the tiles come before the site step: part F.

### Block 2 part F: the tile wears its surface's colour, and ends without a line

Set on 2026-12-06. Both tiles fit the budget and both stop in a hard line, mostly of colour. One builder, the Unreal slot.

1. **Measure the gap.** The tile's mean base colour against the surface under it, as a colour distance (CIEDE2000, the asset kit's function), from a base colour frame. For the lawn, also whether the pale tops are base colour or shine.
2. **Bring the colour over.** The scans' own material settings first, set on copies: a tint toward the surface, with the leaf to leaf variation kept.
3. **The end of the tiles.** First the engine's own way: the same tiles as more varieties with staggered end culls, so the cover thins over the last metres. Then a fade in a copy of the material, two tries at most.
4. **Both leaf tiles:** 65 masked parts and 130 opaque parts, so the owner picks on frames.
5. **Cost again**, three reads each, against 3 ms.
6. **Frames:** eye height and 10 m back, before and after.

The target: no line seen from 10 m back, a colour distance of 5 or less, and 3 ms or less.

### Block 2 part F, run (2026-12-06)

Same fixture and poses, forest floor surface (`ulzoadon`). Two editor sessions, both leaf: `l1` (stopped by this builder after the tint loop showed no change, its frames over exposed) and `l2`. Outputs in `.wt/gg/.runs/gg/block2f/` (not in git): `l1/`, `l2/` (`frames/base/` the base colour captures as raw floats and pngs, `frames/exposure/`, `sheets/`, `results_l2.json`, `logs/profile_<tag>.json`), `logs/` (the session logs, `mat_params.json` the scans' parameters), the makers' sentinels and the routes files. **The lawn was not run:** the time box went to the leaf tiles.

**Run, not read:** the base colour capture and its maths, the parameter list, the tint set live (`l1`) and baked (`l2`), the spread end culls, the held exposure, the costs, the frames. **Read, not run:** the grass grid's placement (`LandscapeGrass.cpp`, below), what the foliage parent does with its tint (its graph hides behind named reroutes the Python API cannot read).

**Code.** `gg_colour.py` (new, pure, 20 tests, run five times): each pixel's distance to flat ground from the pose, a band of it, the band's mean colour as Lab (mean taken in linear light, the asset kit's conversion), its spread (root mean square Lab distance of the pixels from their mean), CIEDE2000 between two bands, the tint rule (neutral times the surface's mean over the tile's), a secant tint step, and the exposure step. `gg_probe.base_colour` captures the g-buffer's base colour (`SCS_BASE_COLOR`) the way `depth` does, `set_vector` sets a tint live, `varieties` takes a row `[mesh, density, end_m, jitter]`. `gg_patch_make.py` jobs take `"params"` (switches, vectors, scalars) beside `"opaque"`, read back after setting. `gg_tile_make.py` picks a recipe variant (`default_variant`, env `GG_VARIANT`). `gg_mat_params.py` (new) lists a mesh's materials, parent chain and parameters. The fixture's routes file takes `exposure_from_ev100`: a manual exposure stepped until the bare surface matches the level's own (`l2`: ev100 -1.6, 0.181 against 0.183 mean luminance), then held over every lit frame, before and after.

**The gap, measured** (base colour, ground 4 to 10 m from the check pose, 424,356 pixels):

| Tile | Mean linear rgb | Lab | Spread | CIEDE2000 to the surface |
|---|---|---|---|---|
| bare forest floor surface | 0.026, 0.019, 0.011 | 15.4, 1.2, 7.7 | 6.7 | - |
| masked 65 parts (`l1`) | 0.170, 0.139, 0.050 | 44.2, -2.4, 24.7 | 16.8 | **24.6** |
| opaque 130 parts (`l2`) | 0.171, 0.131, 0.063 | 43.4, 0.6, 19.2 | 14.6 | **22.7** |
| masked 65, tinted (`l2`) | 0.161, 0.126, 0.048 | 42.4, -0.9, 23.1 | 18.1 | **22.7** |
| opaque 130, tinted (`l2`) | 0.175, 0.143, 0.056 | 44.7, -1.9, 23.1 | 16.1 | **24.7** |

The leaf scans' base colour is six to seven times the forest floor scan's. The gap is lightness first (L 44 against 15), then yellow.

**The colour control: none found.** The part materials are instances of `M_MS_Foliage` (Fab's foliage parent). Their colour controls: `Base Color Tint` (0.5) behind the static switch `Tint Base Color` (off in every scan), `Base Color Tint Leaves` and `Branches` behind `Split Base Color Controls` (off), `Base Color Controls` (1, 1, 1), and colour variations behind `use Color Variations` (off). Tries: (1) the switch on and the tint set live in the editor, six steps (`l1`): six captures identical to the last digit, no change. (2) The switch on and the tint baked into the copies by the maker, at the rule's value for this surface (0.075, 0.068, 0.115, with the leaves and branches tints the same), tiles rebuilt (`l2`): the masked tile moved 5 percent (inside the gap between sessions), the opaque one not at all. So the tint does not reach the base colour here, and the loop was not worth its other four tries. Not tried: `Base Color Controls` (its channels' meaning is not readable from Python), and the fallback, a copy of the parent with a multiply tint (no time left in the box). The rule and its source are written in `gg_tile.json` (`tint`, `applied: false`), so a working control picks them up.

**The end of the tiles.** The engine's own way, run: the same three tiles as six varieties ending at 12, 14, 16, 18 and 20 m (seed 2 10 at 12, seed 3 10 at 14, seed 2 10 at 16, seed 3 10 at 18, seed 1 5 and seed 3 5 at 20; total 50 per 100 m2 as before), shadow on. From 10 m back the hard circle is gone: the cover breaks into patches and islands over the last metres. The line is still there, because of the colour: bright yellow green patches on a dark brown surface. The fade in a material copy was not tried. The lawn's one tile on a regular grid cannot be split by density: with jitter 0 every variety of the same density lands on the same points (the grid's cells come from the variety's density, `LandscapeGrass.cpp`), so `gg_turf.json` now holds a split that keeps the grid to 12 m and carries three sparse jittered rows to 16.5 m. Built, not measured.

**Cost** (GPU ms over a floor, CSV GPU time, three reads, `ab_repeats` 3; floors 4.13 to 4.16 ms):

| Setup | End cull | Shadow | GPU over floor, ms |
|---|---|---|---|
| masked 65, spread | 12 to 20 m | on | 2.18, 2.31, 2.15 |
| opaque 130, spread | 12 to 20 m | on | 2.00, 1.95, 1.94 |

Both inside 3 ms, and the measure's proof passes for both (`results_l2.json`, the repeats agree within 0.02 ms). All nine floor rows read 4.13 to 4.18 ms, so the session stayed in one post processing state. The spread end costs less than one 20 m end (2.6 ms in part E for the masked tile) because the outer rings carry fewer tiles.

**Frames, looked at** (`l2/sheets/<route>/`, before left is the bare surface, the exposure held the same, ev100 -1.6):

| Sheet | Verdict | Why |
|---|---|---|
| masked 65 spread, eye height | Not yet | Closed and layered near the camera, but the leaves are fresh yellow green on a brown floor, and the far edge shows as a band of patches |
| masked 65 spread, 10 m back | Not yet | No hard circle any more, the end breaks into islands, but the colour still draws the line |
| opaque 130 spread, eye height | Not yet | Closer and with fewer dark gaps than the masked tile, the same yellow green against the brown surface |
| opaque 130 spread, 10 m back | Not yet | The same patchy end as the masked tile, and the colour line |

**The picks**, in the recipes: `gg_tile.json` holds both leaf tiles as variants (`masked_p65`, `opaque_130`), `default_variant` opaque 130 (as close to the masked look at eye height in part E, and here 2.0 ms against 2.2 for the masked tile with a closer floor in the frames), and `placement.varieties` the spread rows. `gg_turf.json` holds the lawn's two states (`turf_to_15m`, `surface_alone`), default unchanged, and the tail rows.

**Answer:** not yet. The tiles fit 3 ms and no longer stop in a circle, but their colour is still the scans' own: a CIEDE2000 of 23 to 25 against the forest floor, target 5. The scans' own tint switch does not move the base colour. The next step is the fallback the brief names, a copy of the parent with a multiply tint, then the same rule.

**Not verified (block 2 F):** any colour control that works; the material copy fallback; the fade; the lawn (gap, pale tops, tint, tail, cost, frames, and which of turf or surface alone is better); the spread's cost against a single 20 m end in the same session; Check A with the spread; the masked tile's cost in the 1.6 ms post state.

**Checked by the orchestrator (2026-12-06):** the gate on `72aca07`, `PASS gate all (163.1s) - 1051 tests, 15 skipped, lint clean`. Seen, the opaque tile's two sheets with the exposure held: the end breaks into ragged patches, which works as a shape, and the leaves are a pale bright carpet on a dark brown surface. Not yet. The numbers say which side may be off. The leaf scans' base colour is 0.13 to 0.17 and the forest floor scan's is 0.02. The ground contrast measure found that surface 4 to 5 times too dark, and its cure, the albedo calibration, is built and off ([[gp ground plants]]). The orchestrator's reading, not checked against the albedo table yet: tinting the leaves down to the surface would move the side that is nearer right. So the next try lifts the surface first, on the fixture, then tints only the gap that is left: part G.

### Block 2 guards, run (2026-12-06)

Three guards on the cost measure, one for each mistake made in parts e and f (D-068). Each is a pure function with one call site, so each is easy to delete.

1. **One tag per cost row.** `probes/gg_routes.py` `tags()` and `ab_plan()` derive every tag a routes doc makes. `ab()` and `routes()` in `gg_fixture_mcp.py` take their tags from them, so the check and the run cannot drift. `duplicates()` returns repeated tags, and a label starting with `grass_off` is refused. At run time `Engine.cost()` refuses a tag already used in the session before it writes anything.
2. **Void rows.** `gg_cost.over()` reads each row against the floor rows in its own post state, from the `PostProcessing` entry of `profile_passes`. A row with no floor in its state is `void` with a `void_why` and no `_over_floor`. A row with no post reading is `post_unreadable`, not void. `proof()` is not ok when it is given a void tag. `summarise()` prints one line with the void and unreadable counts. Tolerance `post_tol_ms` is 0.3 in `gg_cost.json`. Measured over the 43 invalidated rows of block 2 e g1, e l2 and f l2: the pass reads 1.586 to 1.660 ms in the high state (spread 0.074) and 0.497 to 0.540 ms in the low state (spread 0.043), and the states are at least 1.046 ms apart. The spread is under a third of the gap.
3. **Routes file checked first.** `gg_routes.check()` returns the problems in plain words: shape, missing keys, unknown poses, variety rows, non-positive numbers, duplicate labels and duplicate tags. `main()` runs it before the editor starts and prints one `FAIL gg fixture - routes file: ...` line per problem. To run it alone: `python tools/site2sim-ue/probes/gg_fixture_mcp.py --check-only --routes <file>`.

Real data. Void rows: e g1 3 of 6 (the three lawn rows, as expected), f l2 0 of 15, e l2 0 of 22. Routes files: 16 of 16 pass. The first draft refused an empty `poses` list and failed 9 files. A cost-only route has no frames, so an empty list is valid and the rule was wrong, not the files.

Run, not read: the new tests five times each (26 pass every time), the void rule over the three real results files, the routes check over the 16 real routes files, and `--check-only` on a real file.

Not verified: the `Engine.cost()` repeat-tag refusal and the rewired `ab()` have not run in a live editor session. No Unreal was started.

**Checked by the orchestrator (2026-12-06):** the gate on `b8da1fd`, `PASS gate all (338.4s) - 1068 tests, 15 skipped, lint clean`. Two checks the builder did not see. The routes check on a real file passes, and on a file with four planted faults (a label used twice, a label starting with `grass_off`, an unknown pose, an end cull under 0) it names all four and exits 1. The void rule over four real results files: part E's `g1` 3 of 6, its `g2` 0 of 12, its `l1` 0 of 16, part F's `l2` 0 of 15. Merged to main.

### Block 2 part G: lift the surface, then tint what is left

Set on 2026-12-06. One builder, the Unreal slot. The owner's go came the same evening.

**What the lift aims at, measured since part F** ([[Leaf Litter Albedo]], run on open data, 2026-12-06). Dried oak litter on a contact probe reads a luminous reflectance of 0.154, from 0.078 to 0.321 over 137 samples, with red 0.240, green 0.143 and blue 0.091. The set is the darker of two that the export does not label, and probably the intact leaf. It is an upper bound for a floor, since a porous layer reads under a single leaf by an amount nobody measured.

| | Linear rgb | Luminance | Against the measured 0.154 |
|---|---|---|---|
| forest floor surface scan (`ulzoadon`) | 0.026, 0.019, 0.011 | 0.019 | 8 times darker, and 4 times darker than the darkest oak sample |
| the build's table, a starting value | | 0.09 | inside the oak range, under its mean |
| leaf tile, 130 opaque parts | 0.171, 0.131, 0.063 | 0.135 | near it |

So part F's reading holds: the leaf scans are the side that is nearer right, and the surface is the side to move. The surface's own channel ratios (red over green 1.37, green over blue 1.73) sit near the leaves' (1.31 and 2.08), so a plain gain may close most of the gap with no tint. That is a guess until it is measured.

1. **The lift, as the build does it.** The fixture's surface times one gain on its base colour, by the build's own rule (`ground_rules.albedo_gain`, target over measured), at two targets: the table's 0.09 (a gain of 4.7) and the measured 0.154 (8.1). The gap to both leaf tiles measured again at each, with part F's measure and band.
2. **The gap that is left, only if it is over 5 at the better lift.** A copy of the foliage parent with a multiply on its base colour, the value from part F's rule. Two tries at most. A gap of 5 or less with no tint is an answer, and the copy is then not built.
3. **The lawn**, which part F did not reach: its gap over the grass surface, whether the pale tops are base colour or shine, the split tail, its cost three times, and turf against the surface alone.
4. **Frames** with the exposure matched on each bare surface and held: eye height and 10 m back, before and after.
5. **The guards, live.** The sessions run through the new routes check and the tag refusal, and the summary's void count is reported.
6. **A thinner tile beside the default (D-069, added the same evening).** The owner finds the leaf layer good and too thick. One thinner tile as a recipe variant, framed and costed beside the default at the better lift, with how much of the ground each covers. The default stays until the owner has seen both.

The target stays: a colour distance of 5 or less, no line from 10 m back, 3 ms or less. Each lift is a value in a data file with its source beside it (D-067). The build's own table and its switch are not changed here. Which target the table takes, and whether the calibration goes on in the default build, are picked after the frames, the second by the owner ([[Board]]).

### Block 2 part G, prep (2026-12-06)

The part of G that needs no Unreal. The lift is easy to delete: one data file, one optional argument, one optional node.

- `probes/gg_lift.json`: per ground layer, named lift targets with a source each. `forest_floor` has `table` (read from the build's `LAYER_ALBEDO_TARGET` at run time, not copied) and `oak_litter_measured` 0.154. `grass` has `table`.
- `gg_ground.surface(..., albedo_target=None)` and `lift_gain()`: with a target (a number or a name) the surface also holds `albedo_target`, `albedo_measured`, `albedo_gain` and `albedo_source`, the gain from the build's `albedo_gain`. With none, the same keys as before.
- `gg_fixture_mcp.py --surface-albedo <name or number>`: needs `--surface`. A bad name or a scan with no measured albedo stops before the editor with one `FAIL gg fixture` line. It prints the gain it would use, also with `--check-only`.
- `gg_probe._surface`: with a gain, one multiply between the base colour texture and the material's base colour, as the build does, and `surface albedo gain` in the engine's answers. No gain, no node.

The three gains: forest floor at the table 0.09 over 0.019 is 4.737, at the oak litter 0.154 over 0.019 is 8.105, grass at its table 0.12 over 0.102 is 1.176.

Session files in `.runs/gg/block2g/` (not in git), both pass `--check-only`, 19 tags each. `routes_leaf_lift.json`: 3 floor rows, exposure from the bare surface (start -1.5), the untinted masked 65-part tile (`leaf_p65_spread`) and the untinted opaque 130-part tile (`leaf_opq_spread`), the spread end rows of `gg_tile.json`, shadow on, colour band 4 to 10 m, 3 ab repeats, poses `eye_1p7m` and `back10_pitch20`. `routes_lawn.json` is part F's lawn file unchanged (`turf_t_cull15`, `turf_t_tail`, `turf_orig` is colour only). All the tile and turf meshes exist on disk.

Run, not read: the tests (8 in `test_gg_ground.py`, five times) and the routes check on both files and on `--surface-albedo` (good name, bad name). Not verified: `gg_probe._surface` with the gain has not run, the node and its pin names are read from the build's material code, not seen in an editor. No Unreal was started, and the fixture has not drawn a lifted surface.

### Block 2 part G, run (2026-12-06)

Same fixture and poses. The first try stopped on a full drive: the data drive's storage pool ran out mid session and a base colour capture failed with "no space left on device". Its partial lift check, on 133,796 of 424,356 band pixels, read 0.1196, 0.0891, 0.0538, 99 percent of the expected value. After the owner freed the drive, five editor sessions ran in full, plus three commandlet runs (the thin tile, the tinted copies twice). Outputs in `.wt/gg/.runs/gg/block2g/` (not in git): `a_table/` (table lift), `b_oak/` (measured lift), `d_thin/` (default and thin tile at the measured lift), `e_tint/` (tinted and untinted tile at the measured lift), `c_lawn/` (the lawn), each with `results_<x>.json`, `frames/base/` (base colour captures), `sheets/<route>/`. Session logs and the makers' logs in `logs/`, the routes files and the makers' sentinels beside them. `cover.py` there reads the cover share from the captures.

**Run, not read:** the write probe (true pass and true fail in tests), the lift in a live editor, the cost guards live (tag refusal never fired, void counts below), the base colour captures at both lifts, the steady read, the tinted parent copy and its tiles, the thin tile, the cover share, the costs, the frames. **Read, not run:** why the first capture after a grow sometimes shows Nanite's coarse clusters (read as streaming not yet done, from how the frames look, not from the engine's code).

**Code.**
- `gg_fixture_mcp.py`: `write_probe()` writes and flushes 64 MiB (`WRITE_PROBE_MIB`) in the out folder before the editor starts, and stops with `FAIL gg fixture - cannot write 64 MB to <out>: <error>` (D-068). Tests in `test_gg_write_probe.py`, run five times. `colour_read()` now reads again (5 s apart, up to 4 reads) until two reads in a row sit within 1.0 CIEDE2000, and keeps `steady` and the earlier reads' distances (`unsteady`).
- `gg_colour.cover()`: the share of a band whose Lab moved more than 2 from the bare surface's capture at the same pose. Two tests, run five times.
- `gg_patch_make.py`: job option `params.tint_parent` `{"from", "copy", "rgb"}`. It copies the parent material (`M_MS_Foliage`) into the probe folder, puts one multiply on whatever feeds its base colour (a named reroute), copies each fab instance of it beside the tile and sets it on the copy. The fab parent is only read. The copy compiles only with `-AllowCommandletRendering`, the plain commandlet refused (try 1).
- `gg_tile.json`: variants `opaque_thin` and `opaque_130_tint`, and the tint's inputs and result under `tint.part_g_*`. `default_variant` is unchanged.

**The lift check passed.** The bare surface's band mean, against the build's gain times part F's unlifted values:

| Lift | Gain | Expected linear rgb | Measured linear rgb | Lab |
|---|---|---|---|---|
| table 0.09 | 4.737 | 0.121, 0.090, 0.054 | 0.1207, 0.0900, 0.0541 | 36.7, 2.1, 13.0 |
| oak litter 0.154 | 8.105 | 0.207, 0.154, 0.093 | 0.2064, 0.1539, 0.0926 | 47.1, 2.5, 15.5 |

**A trap in the measure.** The same untinted opaque tile at the same lift read a gap of 4.37 in session b and 6.56 in session d. The captures show why: in b, and in four of the six tile reads in sessions a, b and d, the leaves are drawn as large flat triangles, Nanite's coarse clusters before their pages arrive. The lit frames taken later, and every eye height capture, show the fine leaves. The coarse reads are left out below. The steady read (above) was in place for session e, where both tiles' reads settled on the second capture.

**The gap** (base colour, ground 4 to 10 m, settled reads only; eye height in brackets, ground 4 to 10 m from the eye pose):

| Lift | Tile | Tile linear rgb | Tile Lab | CIEDE2000 |
|---|---|---|---|---|
| table | masked 65 | 0.169, 0.139, 0.050 | 44.1, -2.4, 24.5 | **10.4** (10.5) |
| table | opaque 130 | 0.176, 0.143, 0.057 (eye) | 44.8, -1.7, 22.8 | **10.1** at eye height, check pose coarse |
| measured | masked 65 | 0.171, 0.141, 0.051 (eye) | 44.3, -2.3, 24.5 | **7.6** at eye height, check pose coarse |
| measured | opaque 130 | 0.175, 0.142, 0.058 | 44.7, -1.7, 22.6 | **6.6** (6.6), and 6.8 in session e |
| measured | thin | 0.177, 0.145, 0.056 (eye) | 45.0, -2.0, 23.4 | **6.9** at eye height, check pose coarse |
| measured | opaque 130, tinted | 0.206, 0.155, 0.091 | 47.1, 2.2, 16.1 | **0.55** (0.17) |

The measured lift is the better one. It leaves 6.6 for the default tile. The lift fixes the lightness (L 44.7 against 47.1, a step of 2.4). What is left is hue: the leaves are yellower (b 22.6 against 15.5) and a little greener (a -1.7 against 2.5).

**The tint.** Built, because 6.6 is over 5. The rule (`gg_colour.tint_rule`, neutral 1.0): the lifted surface's mean over the settled tile's, 0.20641, 0.15391, 0.09256 over 0.17495, 0.14248, 0.05762, gives a multiply of 1.180, 1.080, 1.606 on the leaves' base colour (the twig keeps its own). Two tries: the first stopped at the material compile in the plain commandlet, the second made the copy and nine leaf copies. One session measured it: 0.55 at the check pose, 0.17 at eye height. The rule's inputs are in `gg_tile.json` (`tint.part_g_*`, `part_g_applied` true).

**The thin tile** (`opaque_thin`, D-069). It changes both senses of thick: the cover, with half the parts (130 to 65 per tile), and the depth, with the pile halved (each part lifted 0 to 4 cm instead of 0 to 8 cm). Measured at the measured lift beside the default in session d:

| | Default (opaque 130) | Thin |
|---|---|---|
| ground covered, 4 to 10 m, eye height | 99.2 % | 98.4 % |
| ground covered, 4 to 10 m, check pose | 99.1 % | 96.9 % (coarse read) |
| CIEDE2000 to the lifted surface | 6.6 | 6.9 (eye height) |
| GPU over floor, ms | 1.73, 1.71, 1.67 | 1.21, 1.23, 1.25 |

Half the parts barely opens the cover: each part is a clump of leaves, and at 50 tiles per 100 m2 they still overlap. So the thin tile reads mostly as a lower pile, not an open one. Its GPU time proof failed on one floor row that hitched (6.58 ms over 239 frames, frame time 26 ms). The profiler's proof passes at 1.47 ms.

**The lawn** (session c, grass surface `oilpq0` unlifted, part F's lawn file, ev100 0.0). The bare surface reads 0.086, 0.117, 0.025 (Lab 38.5, -14.2, 28.0).

| Route | Turf linear rgb | Lab | CIEDE2000 (eye) | Cover, check pose (eye) |
|---|---|---|---|---|
| `turf_orig` | 0.171, 0.193, 0.058 | 49.3, -11.4, 28.5 | **10.3** (12.1) | 50 % (64 %) |
| `turf_t_cull15`, the tinted copies | 0.171, 0.193, 0.057 | 49.3, -11.4, 28.5 | 10.2 (12.2) | 50 % (65 %) |
| `turf_t_tail`, the split end | 0.182, 0.203, 0.062 | 50.5, -11.2, 28.7 | 11.5 (13.0) | 58 % (71 %) |

- The gap is lightness: L 49 against 38.5, the hue within 3. The turf's base colour is about twice the surface's.
- The pale tops are base colour, not shine: the base colour capture shows them as pale as the lit frame.
- The tinted copies did not move. Six tint steps from 0.5 down to 0.01 read 10.24 to 10.31. The scans' own tint does not reach the base colour on the grass either.
- From 10 m back the split tail breaks the end into pale islands past the main field. The line is gone as a circle and stays as a colour step, pale on darker green.
- Cost, three reads over the floor: `turf_t_cull15` 1.79, 1.80, 1.80 ms (proof ok, 1.78). `turf_t_tail` 1.94, 1.98, 1.97 ms (proof ok, 1.92).
- On the frames, the surface alone reads as an even green lawn from 10 m. The turf to 15 m adds real blades at eye height, but as a pale, dry carpet over half the ground, brighter than the surface around it.
- The first turf read caught coarse clusters (9.9 off) and the steady read took it again. That is the steady read's first true catch in a live session.

**Cost** (GPU ms over the session's floor, CSV GPU time, three reads, `ab_repeats` 3; the proof by CSV GPU time):

| Session | Tile | GPU over floor, ms | Proof |
|---|---|---|---|
| a, table | masked 65 | 2.25, 2.25, 2.36 | ok, 2.17 (the profiler's proof failed on a floor spread of 0.20) |
| a, table | opaque 130 | 1.92, 1.97, 1.91 | ok, 1.92 |
| b, measured | masked 65 | 2.15, 2.17, 2.18 | ok, 2.15 |
| b, measured | opaque 130 | 1.96, 1.89, 1.91 | ok, 1.97 |
| d, measured | opaque 130 | 1.73, 1.71, 1.67 | ok, 1.95 |
| d, measured | thin | 1.21, 1.23, 1.25 | failed on one hitched floor row, the profiler's ok at 1.47 |
| e, measured | opaque 130 tinted | 2.03, 1.96, 1.99 | ok, 1.98 |

Every leaf tile fits 3 ms. The tint's copy of the parent costs nothing measurable (1.98 against 1.95 to 1.97). Void rows: 0 of 15 in a, b and d, 0 of 9 in e, 0 of 15 in c. Post unreadable: 0 in every session. The tag refusal did not fire.

**Frames, looked at** (`<session>/sheets/<route>/`, before left is the bare lifted surface, exposure matched on it and held: ev100 -0.39 in a, 0.0 in b, d and e):

| Sheet | Verdict | Why |
|---|---|---|
| a masked 65, eye and 10 m back | Not yet | The surface is no longer black, but yellow green leaves on a tan surface still draw the edge |
| a opaque 130, eye and 10 m back | Not yet | The same, a little less yellow |
| b masked 65, eye and 10 m back | Not yet | Lightness close, the green yellow hue still makes the line, and the end shows as patches |
| b opaque 130, eye and 10 m back | Not yet | The same; the numbers said 4.4, but that was a coarse read |
| d opaque 130, eye and 10 m back | Not yet | As b |
| d thin, eye and 10 m back | Not yet | Lower and flatter than the default, the same green line at the end |
| e opaque 130 tinted, eye height | Not yet | Mean colour on the surface, but the brown leaves turn mauve under the blue gain and the green ones stay green |
| e opaque 130 tinted, 10 m back | Not yet, close | The edge is the softest yet, no bright band. The cover reads as a mauve brown carpet against a tan one |
| c turf orig, eye height | Not yet | Real blades near the camera, but pale tops over a darker green surface |
| c turf tinted cull 15, eye height | Not yet | The same as the original, the tint did nothing |
| c turf split tail, 10 m back | Not yet | No circle, the end breaks into pale islands, the colour step stays |
| c turf orig 10 m back, cull 15 10 m back, tail eye height | Not looked at | Out of time. The numbers match their neighbours |

**Answer:** the measured lift (0.154, gain 8.1) closes the lightness, and leaves a hue gap of 6.6 for the default tile. A multiply on a copy of the foliage parent closes the mean to 0.55 inside 2 ms. The frames say a mean match is not enough: one gain per channel turns brown leaves mauve while the green ones stay green, so the line is softer and not gone. The thin tile is a lower pile at 1.2 ms. It is no more open. The lawn's turf is 10 too light, by its own base colour, and its scan tint does nothing, so it needs the same parent copy multiply to close the gap.

**Not verified (block 2 G):** a tint that moves the leaves' hue spread as well as their mean; the masked tile and the thin tile at the check pose on a settled read; the fade; the thin tile's GPU proof by CSV time; Check A with the spread; which lift the build's table should take, and the default tile, both left to the owner; the lawn with a parent copy tint, and its pick between turf and the surface alone.

### Block 2 part G, the orchestrator's check (2026-12-06)

Gate on the committed head `ac3fa1b`, run bare in `.wt/gg`: `PASS gate all (146.4s) - 1076 tests, 15 skipped, lint clean`, exit 0. Merged to main. The five session logs were read: void 0 and post unreadable 0 in each, the proofs as tabled above. The sheets were looked at by the orchestrator: both of e, the default and thin tile of d at eye height, four of the lawn's six.

**Three faults found in the check. Each becomes a check (D-068), in part H.**

1. **The exposure was not held in sessions b, c, d and e.** The fixture keeps 0.0 to mean "the level's own exposure", and the matcher landed on exactly 0.0: its first step from -1.5 is capped at 1.5 stops. At 0.0 no manual value is sent, so the "matched" frame was the level's own frame and matched itself. Measured on the sky strip (the top 15 percent of each frame), after over before:

   | Session | Eye height | 10 m back |
   |---|---|---|
   | a (ev100 -0.39, held) | 1.000 | 1.000 |
   | b, d (leaf tiles) | 1.15 to 1.18 | 1.09 to 1.11 |
   | e (tinted tile) | 1.07 | 1.04 |
   | c (lawn) | 0.82 | 0.87 |

   So the lit pairs of b to e are not a fair pair for lightness: the leaf frames are up to 18 percent brighter than their before frame, the lawn frames up to 18 percent darker. The base colour numbers have no light in them and stand. The verdicts stand too, since each is about hue or about pale on dark inside one frame.
2. **Session d's per row costs read low.** `gg_cost.over()` takes the mean of the floor rows, and one floor row hitched (6.58 ms). The same opaque tile reads 1.67 to 1.73 ms by rows in d, 1.95 by d's own proof and 1.89 to 1.96 in b. The thin tile is about 1.5 ms (the profiler's proof, 1.47), not 1.2.
3. **The colour measure passed a frame the eye fails.** The tinted tile reads 0.55 from the surface and still draws a line. The measure compares two means. The tile is a mix of green, yellow and mauve leaves, the surface a tan litter of dead leaves, and two mixes can share a mean.

**Seen on the sheets.**
- e, tinted, both poses: Not yet. The far edge shows as a change of mix, speckled green and mauve against tan, not as a step in brightness.
- Every leaf frame: black holes between the leaves near the camera, deep shadow under the pile. The bare surface has none. Not measured yet.
- d, thin beside default, eye height: hard to tell apart. Both close the ground. The thin one shows more of the sticks.
- c, lawn: pale straw tops over a darker green. From 10 m the turf is a pale patch with a hard outline, and the split tail's islands read as separate pale patches. The surface alone is plain and even.

**Picks (D-067), each kept as data.**
- **The forest floor's lift target is the measured 0.154** (`gg_lift.json`, `oak_litter_measured`, gain 8.105). It leaves the lightness 2.4 apart (L 47.1 against 44.7), the table's 0.09 leaves 8. The leaf scans agree with it on their own: the tile's mean is about 0.143. The build's table takes it at the site step, with 0.09 one edit away. Still open: which of the dataset's two sets is the intact leaf ([[Leaf Litter Albedo]]).
- **The lawn stays the grass surface alone.** The turf's base colour is 1.7 times the surface's (0.179 against 0.104), its scan tint does not reach it, and a pale carpet over half the ground reads worse than the plain surface. The turf routes stay in the session files. One more try in part H, on the parent copy, and it is the first thing dropped.
- **The multiply tint is not taken.** `gg_tile.json` keeps it as the variant `opaque_130_tint`, and `tint.part_g_applied` describes that variant only. The default variant is unchanged.
- The default leaf variant waits for the owner's look (D-069).

### Block 2 part H: hue, a measure that sees it, and a held exposure

Goal: the leaf tile stops drawing a line on the lifted surface, judged by a measure that sees the mix of colours and not only the mean, on frames that share one exposure. And three thicknesses side by side for the owner (D-069).

**Prep, no Unreal.**
1. **Exposure.** `None` means the level's own, and any number is sent, 0.0 included. A check on every lit pair: the sky strip of the after frame over the before frame's, held when within a tolerance kept as data. Recorded per route, counted in the session's summary line. True pass on session a's frames, true fail on b's and c's, both on disk.
2. **The cost floor.** The floor a row is read against is the median of its floor rows, so one hitched row cannot lower every row. Proven on session d's rows: the opaque tile should read near its proof's 1.95.
3. **A mix measure** in `gg_colour.py`, beside the mean gap: the overlap of the two regions' colour histograms, hue and chroma (a and b) as one, lightness as another, each 0 to 1. Its targets come from data on disk: the bare surface at one pose against itself at the other is the pass, the tinted tile of session e and the untinted tile of session b are the fails. If the pass and the fails do not separate, stop and say so.
4. **The dark share**: the share of a lit frame's band darker than a floor, for the holes under the pile. A number to report, no target yet.

**Run, with Unreal.**
5. **A hue pull in place of the multiply.** On the copy of the foliage parent: each leaf keeps its own light and dark, and its colour is pulled toward the surface's colour by a share k. Tried at k 0.5, 0.75 and 1.0, with one gain to land the lightness. The lowest k that meets the mix target is the pick, since it keeps the most of the leaves' own variety. k and the target colour are data. Later they are where a season or a site condition plugs in.
6. **An open tile** (`opaque_open`) for D-069: cover of 60 to 80 percent on the cover measure, two tries at the part count. Then one sheet of three at the same pose and exposure: default, low (`opaque_thin`), open. Cost and dark share for each.
7. **The lawn's turf on the parent copy**, darkened by the surface over the turf mean. One session. Dropped first if time runs short.
8. Every frame at a held exposure, every tile read steady, costs by the median floor.

**Not in part H:** the default build, the default variant, the site level, a runtime virtual texture (block 3 does the same pull per pixel from the landscape's own colour, and part H's k is its stand-in on the fixture), new scans.

**Seams:** k, the target colour, the tolerance and the mix targets are rows of data. The hue pull is one block on one copied parent. The open tile is one variant row. The mix measure is two pure functions.

### Block 2 part H, prep (2026-12-06)

No Unreal. Everything ran on the part G frames and captures on disk, and on session d's rows. Only read, not run: the fixture glue (it is written and wired but no session has run it). New numbers live in `tools/site2sim-ue/probes/gg_colour.json` (sky share, exposure tolerance 0.02, dark fraction 0.15, the mix bins and the two mix targets, each with its source).

1. **Exposure.** `Engine.ev` is `None` for the level's own and any number is sent, 0.0 included. Each route's lit pair records `exposure_pairs` {ratio, exposure_held} in the results, the summary prints `lit pairs: N, exposure not held M`, and each unheld pair prints `FAIL gg fixture - exposure not held on <route> <pose>: ratio <r>` and the run exits 1. One-off run of the glue on the real frames (top 15 percent of rows, after over before, tolerance 0.02):

   | Session | Eye height | 10 m back | Verdict |
   |---|---|---|---|
   | a_table | 1.0000 | 1.0000 | held |
   | b_oak | 1.1492 | 1.0943 | not held |
   | c_lawn | 0.8216 | 0.8686 | not held |

2. **Cost floor.** `over()` reads against the median of the floor rows, its `floor` field too. Session d's floor rows (9, one hitched to 6.582 ms) give 4.211 by median. The opaque tile reads 1.985, 1.966 and 1.922 ms over the floor (the mean gave 1.67 to 1.73, d's proof says 1.947). Real rows in `tests/gg_cost_rows_d.json`. One old test number moved (block 2 e l2: 3.087 became 3.089, the median of its low floors is 4.182). `proof()` is as it was.
3. **Mix measure.** `mix_overlap` gives hue (a,b histogram, bins of 4 from -64 to 64) and light (L histogram, bins of 4 from 0 to 100), each the sum of the per bin minimum. Read on session e's base colour captures, band 4 to 10 m:

   | Pair | Hue | Light |
   |---|---|---|
   | pass: surface, check pose against eye pose | 0.9398 | 0.9687 |
   | pass: surface left half against right, check pose | 0.9823 | 0.9875 |
   | fail: tinted tile (gap 0.55) against surface | 0.2800 | 0.7361 |
   | fail: untinted tile (gap 6.8) against surface | 0.5945 | 0.7689 |

   They separate (hue 0.345, light 0.2 between the lower pass and the best fail). Targets halfway: hue 0.7672, light 0.8688. The tinted tile that passes by mean fails the mix on hue by a wide margin, which is fault 3. Bins of 8 read the same order (lower pass 0.9637, best fail 0.6154 on hue). The measure is wired into `colour()` beside each mean gap (`mix` with `ok`), by re-reading the raw captures.
4. **Dark share** (band pixels under 0.15 of the frame's band median luminance, band 4 to 10 m, no target, not wired):

   | Frame | Eye height | 10 m back |
   |---|---|---|
   | before (grass off) | 0.0486 | 0.0652 |
   | e, tinted opaque (`leaf_opqg_spread`) | 0.1138 | 0.1008 |
   | d, opaque (`leaf_opq_spread`) | 0.1088 | 0.0968 |
   | d, thin (`leaf_thin_spread`) | 0.1166 | 0.1074 |

   The bare surface already reads 5 to 6 percent, so the holes under the pile add about 5 points. The thin tile is not more open by this measure.

Not verified: the fixture glue has not run in a session (the sky pair, the mix in `colour()` and the exit code were read and unit tested through their pure parts, and `sky_pair` ran on disk frames).

**The orchestrator's check of the prep.** Gate on the committed head `a02bf3e`, bare in `.wt/gg`: `PASS gate all (173.1s) - 1087 tests, 15 skipped, lint clean`, exit 0. Merged to main. Checks the builder did not see, on part G's files:
- Sky pairs of sessions d and e: all six not held, the nearest at 1.035 (e, 10 m back). Session a's second route: held, 1.000.
- The median floor on real rows: session b's opaque tile 1.92 to 2.00 ms (no hitch, as before), d's opaque tile 1.93 to 1.99, d's thin tile 1.47 to 1.50, e's tinted tile 1.95 to 2.02. So the thin tile is 1.5 ms.
- The mix measure on captures outside its calibration: the same surface in two sessions reads 1.0 and 1.0. The surface at the table lift against the measured lift passes hue (0.80) and fails light (0.65). The masked tile (0.55, 0.79), the thin tile (0.57, 0.80) and the lawn's turf (0.50, 0.37) all fail.
- Read in the tinted tile's numbers: the multiply made the mix worse (hue 0.28 against 0.59 untinted) while it made the mean better. That is what the eye saw.

### Block 2 part H, run (2026-12-06)

One editor session (a_pull) and three commandlet runs (the pulled leaf copies, the pulled default tile, the open tile). The run stopped after a_pull on two of the brief's stop lines: the hue overlap at k 1.0 read 0.39 (under 0.6), and the exposure was not held on both lit pairs. Sessions b_thick (three thicknesses) and c_lawn did not run. Outputs in `.wt/gg/.runs/gg/block2h/` (not in git): `a_pull/` (`results_a_pull.json`, `frames/base/`, `sheets/leaf_pull/`), the makers' sentinels, `jobs_gpull.json`, `routes_a_pull.json` with `make_jobs.py` and `make_routes.py` beside them, and logs in `logs/`.

**Run, not read:** the hue pull on a parent copy, k stepped live on the leaf instances, the mix, cover and dark share wired into the fixture, the exposure hold check live, the median cost floor, the open tile's first try. **Read, not run:** why ev100 0.0 is not held (from the kit's source, below), and the offline remaps at the end (on the captures on disk, no engine).

**Code.**
- `gg_colour.py`: `pull_rule` (the surface and tile means to unit and gain), `pull` (the shader's maths in numpy), `pick_k` and `between_k`. Tests in `test_gg_pull.py`, worked by hand, run five times. `gg_colour.json` takes `gap_max` 5.
- `gg_patch_make.py`: `tint_parent.pull` puts `lerp(base, Y * unit, k) * gain` on the copy of `M_MS_Foliage` in place of the multiply, with k, unit and gain as parameters (`gg_pull_k`, `gg_pull_unit`, `gg_pull_gain`). The multiply route is kept. `instance_suffix` names the copy instances.
- `gg_probe.py` (outside the brief's list): `set_scalar`, the scalar twin of `set_vector`, so k steps live.
- `gg_fixture_mcp.py`: colour `steps` (k_steps), every colour read with its gap, mix and cover against the bare surface at the same pose, a dark share on every lit frame.
- `gg_tile.json`: the `pull` block (inputs, unit 1.2849, 0.9581, 0.5762, gain 1.1214, the measured k rows), variants `opaque_130_pull` and `opaque_open` (19 parts, lift 0 to 4 cm). `default_variant` unchanged.

**The pull reaches the base colour, and the mix gets worse as k rises.** Base colour, band 4 to 10 m, steady reads, eye height in brackets:

| k | Mean gap | Hue | Light | Cover |
|---|---|---|---|---|
| untinted (`opaque_130`) | 6.79 (6.62) | 0.595 (0.599) | 0.769 (0.791) | 99.1 % (99.3 %) |
| 0.5 | 3.61 (3.51) | 0.557 (0.580) | 0.734 (0.754) | 98.9 % |
| 0.75 | 1.87 (1.84) | 0.455 (0.490) | 0.735 (0.755) | 98.7 % |
| 1.0 | 0.08 (0.07) | 0.388 (0.423) | 0.737 (0.758) | 98.2 % |

Targets: hue 0.767, light 0.869, gap 5. **No pick**: no k meets the mix, so k 1.0 was left set and framed. GPU at k 1.0 over the median floor (4.22 ms): 1.90, 1.92, 2.17 ms, proof ok at 1.99. Void rows 0 of 9, post unreadable 0.

**What the captures show.** The pull does what it was built to do: the mean lands within 0.08 of the surface. It also squeezes every leaf onto one hue, so the leaves' colour spread drops from 12.2 to 2.1 (chroma, standard deviation) against the surface's 5.8. The untinted tile is too wide (green leaves at a -17, yellow ones at b 46), the pulled tile too narrow, and the surface sits between. The lightness never moves: the pull keeps each leaf's own light, and the tile's L spread is narrower than the surface's at both ends (5 to 95 percent: tile 31.6 to 60.0, surface 28.8 to 66.1). So the surface has more darks and more lights than the leaves, and no k reaches the light target.

**The exposure was not held, again.** Sky ratios 1.075 at eye height and 1.034 from 10 m back. The matcher landed on ev100 0.0 in one step, the fixture now sends 0.0, and the kit drops it: `verify_kit/post.py` and `route_view_state.py` read ev100 0 as "keep the level's own" (`if ev100:`, `ev100 or None`). The hold check from the prep caught it live, its first true fail in a session. The fix is in data, not the kit: start the matcher off 0 (for example `exposure_from_ev100` 0.05, inside its 0.1 stop close test), so a number the kit honours is sent. Not tried, the hue stop came first.

**The open tile, try 1** (`opaque_open`, 19 parts, lift 0 to 4 cm, untinted leaves): cover 88.4 % at eye height, 82.9 % at the check pose, over the 60 to 80 % asked. Gap 5.82, hue 0.633, light 0.848 at eye height. Its mix is the closest of any tile yet, because more bare surface shows. Try 2 (fewer parts) did not run.

**Frames, looked at** (`a_pull/sheets/leaf_pull/`, k 1.0, exposure not held, so the brightness between before and after is not a fair pair):

| Sheet | Verdict | Why |
|---|---|---|
| leaf_pull, eye height | Not yet | The leaves are one flat beige grey against a varied orange brown litter. The line is now a change of texture, not of colour |
| leaf_pull, 10 m back | Not yet | The same. The far ring shows green specks: the far leaves' billboard slot is not on the foliage parent, so it keeps its scan colour. The twigs stand out red brown |
| base capture k 1.0, eye height | Not yet | A monotone carpet, the mean right and the variety gone |
| open tile, ref, k 0.5, k 0.75 | Not looked at | No lit frames taken for them, base colour captures only |

**Offline, on the captures on disk (read, not run).** Remaps of the untinted tile's capture against the surface, band 4 to 10 m, check pose: a multiply then a pull peaks at hue 0.71 at k 0.7 (light 0.735). Shifting the leaves' a,b onto the surface's mean and scaling their spread to the surface's (0.32 on a, 0.49 on b) reaches hue 0.70, and a lightness stretch of 1.48 then takes light to 0.85. So no per-colour remap of these scans meets 0.767 on hue. The green and yellow leaves are a different mix from the dead oak litter, not a shifted copy of it. That points at picking or weighting the leaf scans by colour, or a surface-led per-pixel pull (block 3), over another tint.

**Answer:** the hue pull lands the mean (0.08) inside 2 ms and fails the mix at every k, worse the harder it pulls, because it flattens the leaves' variety. The light gap is the tile's narrower lightness range, which no hue change touches. The exposure is still not held, because the kit reads 0 as "the level's own". The open tile at 19 parts covers 88 %, still too closed.

**Not verified (block 2 H):** a held exposure in a live session; any k between the three tried (none could pass, so the extra try was not taken); the thickness sheet (default, low, open); the open tile's second try; the dark share of the open and thin tiles; the lawn on a parent copy; the billboard slot under the pull.

### Block 2 part H, the orchestrator's check of the run (2026-12-06)

Gate on the committed head `c449575`, bare in `.wt/gg`: `PASS gate all (174.7s) - 1098 tests, 15 skipped, lint clean`, exit 0. Merged to main. The run stopped itself on two stop lines, which is what they were for. Looked at by the orchestrator: both lit sheets of `a_pull` and the open tile's base colour capture at eye height.

- **k 1.0, eye height: Not yet.** A flat khaki carpet over a varied litter. The black holes under the pile stand out more against one colour.
- **k 1.0, 10 m back: Not yet, and the far end is the softest yet.** Past a ring of green specks (the far slot keeps its scan colour) and the red brown sticks, the end of the field no longer shows as a step in hue. So the pull helps where the line is, at the far end, and hurts up close.
- **The open tile, try 1, base colour only:** the surface shows through in patches and the green and yellow leaves read as fresh leaves on old litter. The sticks dominate, since their count stayed while the leaves went from 130 to 19.

**Two readings.**
1. **The measure reads the wrong place for the line.** Its band is the ground 4 to 10 m out, and the line the owner sees is where the field ends, 12 to 20 m out. The mix fell as k rose while the far edge got better. The next run reads a far band too.
2. **Cover may close the mix with no tint.** Every bit of bare ground adds its own overlap: from 99 to 88 percent cover the hue overlap rose from 0.595 to 0.633 and the light from 0.769 to 0.848. On a straight line the hue target is met near 57 percent cover. That is a guess from two points, to be measured. It is also the owner's steer (D-069).

**The exposure.** The kit takes 0 as "the level's own" by its written contract (`tools/ue-kit/VerifyKit/Content/Python/verify_kit/post.py:18`, `route_view_state.py:22`, `toolset.py:193`). The kit stays as it is. The fixture sends a held 0.0 as a tiny offset the kit takes as set, which covers every way the matcher can land on zero. Moving the matcher's start does not.

**Picks (D-067).** The hue pull at one k for the whole field is not taken. It stays in `gg_tile.json` as the variant `opaque_130_pull`, and its maths is what the pull by distance and block 3's per pixel pull reuse. The multiply variant is dead weight once either lands, remove it then.

### Block 2 part H, second run: scope

Nothing here is built. Same fixture, same lift (0.154), same poses.

**After the owner's look (D-071):** the owner finds the tinted and the pulled frames good, so colour is no longer the gate. First in this run: the held exposure, the thickness sheet and the sticks' variety. The far band and the pull by distance are dropped first.

**Prep, no Unreal.**
1. A held 0.0 goes to the kit as a tiny offset. A test on the pure part.
2. A far band: every colour read also over the ground where the field ends (12 to 20 m), with its mean gap and mix beside the near band's. The band as data.

**Run, with Unreal.**
3. The first session must print `exposure not held 0`. If not, stop.
4. **Open tiles:** two variants, about 11 and about 7 parts (cover near 70 and near 55 percent by the cover measure), lift 0 to 4 cm, two tries each at the part count. The sticks scale down with the leaves, their count as data. **The sticks' variety (D-071):** one stick scan repeats across the field and the owner sees it. Use more than one stick where the project already holds one, vary size and turn per stick, and say how many different sticks a 10 m view now shows. New stick scans are the owner's call.
5. **The pull by distance:** k 0 near the camera, rising to 1 at the field's end, the two distances as data (first try 8 and 16 m). The far slot goes on the pulled parent too. Near leaves keep their variety, far leaves take the surface's colour. A game does the same with a blend to the terrain's colour.
6. One session: default, low, open 70, open 55, untinted, and the default and one open tile with the pull by distance. For each: cover, mean gap and mix at both bands, dark share, lit frames at both poses. Cost only for the open tiles and the pull by distance.
7. One sheet of the thicknesses per pose for the owner (D-069), at one held exposure.

**Not in this run:** the lawn (the pick is made, the surface alone), the default build, the default variant, new scans.

**Answered (D-071):** dead brown leaf scans are agreed as an idea and wait. Both mixes stay possible by situation: fresh leaves are the scans as they are, old litter is the hue pull (k in `gg_tile.json`), and real dead leaf scans replace the pull when the owner says so.

### Block 2 part H, second run, prep (2026-12-06)

Built, pure Python and tests only. The fixture's glue has not run in a session.

- **Exposure sent.** `gg_colour.ev_to_send`: None stays None, a value under `ev_offset` (0.001 stops, a row in `gg_colour.json`) in size goes as the offset, any other value is unchanged. The kit reads 0 as "keep the level's own", so a held 0.0 was never held. 0.001 of a stop is about 0.07 percent of brightness, far under the 0.02 tolerance. `Engine.lit` sends it. The matcher's own pick stays in `ev100` and the value sent is recorded beside it as `ev100_sent`. The kit is untouched.
- **Bands as data.** `bands_m` in `gg_colour.json`: near 4 to 10 m, far 12 to 20 m (where the tile's parts end). The five repeated defaults in the fixture now read that row, and a route's own `band_m` still wins for the near band.
- **Far read.** Every colour read gives a `far` sub key beside the old keys, from the same final capture, no extra capture or engine call. `colour_read` has the far stats and pixel count. `judged` has the far stats, mean gap, mix and cover against the bare surface at the same pose. A far read under `far_thin_px` (500, a data row) is marked `thin` and still reported. Old keys and values are as they were.
- **Tests.** 9 new in `test_gg_colour.py` (the exposure cases worked by hand, the bands, a far read equal to the same maths on the far mask, thin, old shape). Five runs green.

Proof with no engine: the far band read beside the near band on the part a captures on disk (`.runs/gg/block2h/a_pull`, raw base colour at the check pose and the eye pose), each tile against the bare surface at the same pose. All eight near rows equal `results_a_pull.json` (gap, hue, light and cover).

| pose | tile | band | pixels | mean gap | hue overlap | light overlap | cover |
|---|---|---|---|---|---|---|---|
| check | untinted | near | 424356 | 6.79 | 0.5945 | 0.7689 | 0.9912 |
| check | untinted | far | 120130 | 5.79 | 0.6531 | 0.8676 | 0.8883 |
| check | pulled k 0.5 | near | 424356 | 3.61 | 0.5567 | 0.7337 | 0.9888 |
| check | pulled k 0.5 | far | 120130 | 3.09 | 0.6691 | 0.8521 | 0.883 |
| check | pulled k 0.75 | near | 424356 | 1.87 | 0.4553 | 0.7346 | 0.9872 |
| check | pulled k 0.75 | far | 120130 | 1.6 | 0.6486 | 0.8522 | 0.8785 |
| check | pulled k 1.0 | near | 424356 | 0.08 | 0.3875 | 0.7372 | 0.982 |
| check | pulled k 1.0 | far | 120130 | 0.19 | 0.6022 | 0.8467 | 0.8688 |
| eye | untinted | near | 260910 | 6.62 | 0.5992 | 0.7905 | 0.9925 |
| eye | untinted | far | 53896 | 6.0 | 0.5886 | 0.8978 | 0.9433 |
| eye | pulled k 0.5 | near | 260910 | 3.51 | 0.5796 | 0.7539 | 0.9895 |
| eye | pulled k 0.5 | far | 53896 | 3.12 | 0.6964 | 0.8949 | 0.9333 |
| eye | pulled k 0.75 | near | 260910 | 1.84 | 0.4895 | 0.7548 | 0.9872 |
| eye | pulled k 0.75 | far | 53896 | 1.6 | 0.7108 | 0.8935 | 0.9243 |
| eye | pulled k 1.0 | near | 260910 | 0.07 | 0.4225 | 0.7576 | 0.9814 |
| eye | pulled k 1.0 | far | 53896 | 0.08 | 0.7325 | 0.8929 | 0.9034 |

Read: the far band's mean gap follows the near band's, and its hue overlap sits higher (0.60 to 0.73 at k 1.0 against 0.39 to 0.42 near), so the far mix is less wrong than the near one. Both bands are far from the 0.77 hue target at every k. Every far read has tens of thousands of pixels, none thin.

What was run: the unit tests, and the table above on the captures. What was only read: the fixture's glue (`Engine.lit`, `colour_read`, `judged`, `exposure`, `routes`).

Not verified: the fixture's glue has not run in a session, so the kit taking `ev100_sent` and the far keys in a live results file are unproven.

**The orchestrator's check of the prep (2026-12-06).** Gate on the committed head `7887cc5`, bare in `.wt/gg`: `PASS gate all (149.4s) - 1112 tests, 15 skipped, lint clean`, exit 0. Merged to main. A check the builder did not see, on part G's captures (sessions d and e), both bands at both poses:
- The same surface in two sessions reads gap 0.00, hue 1.0 and light 1.0 at the far band too.
- The near rows equal the numbers on record (the tinted tile at the check pose: gap 0.55, hue 0.28, light 0.7361).
- The far band holds 120,130 pixels at the check pose and 53,896 at eye height.
- At the far band the light target is nearly met already (0.84 to 0.90 against 0.869) and the cover is lower (0.84 to 0.95), since the parts end there. What is left at the far end is hue: the multiply tile reads 0.26 to 0.34 there, the untinted tiles 0.57 to 0.70.
- The offset: 0.0, -0.0, 0.0005 and -0.0005 go as 0.001. -0.001 and larger values go as they are.

One reading from the builder's table: at eye height the far hue overlap rises with k (0.59, 0.70, 0.71, 0.73), and at the check pose it does not (0.65, 0.67, 0.65, 0.60). So the pull by distance has a measured case at eye height only.

**Facts for the run, read by a scout, not run.**
- The project holds one stick scan (`wd0pcgibw`, one mesh, no variants). So this run's variety is size, tilt, turn and count from the one scan. More scans are the owner's call, and it is asked.
- `gg_tile_make.py:41-48` counts the twigs (`twig_seeds` [1]: one twig on seed 1, none on seeds 2 and 3). `:78-81` places them: position and yaw are random, pitch and roll are 0 and the size is 1.0. `twig_mesh` is a single path (`:103`, checked at `:107`).
- `gg_patch_make.py:88-105` (`retarget`) puts the pulled parent only on slots whose parent is `M_MS_Foliage`. Any other slot is left as it is. Which slot is the far one is not named anywhere.
- The fixture runs against the main checkout's project (`tools/ue-kit.json:2`, or `UEKIT_UPROJECT`), so an open editor there blocks the run.

### Block 2 part H, second run, run (2026-12-06)

Three editor sessions and six commandlet runs. Session `thick` (default, low, open 70, open 55 try 1, the sticks as their own variety on all four), session `open55b` (open 55 try 2 alone), session `pulld` (the pull by distance on the default and open 70). Commandlet runs: the open tiles (11, 7 and 6 parts), the leaf copies pulled by distance, and their two tiles. Outputs in `.wt/gg/.runs/gg/block2h2/` (not in git): `thick/`, `open55b/`, `pulld/` (each with its `results_*.json`), `sheets/`, the makers' sentinels, `routes_*.json` with `make_routes.py`, `make_jobs.py` and `make_sheets.py` beside them, and logs in `logs/`.

**Run, not read:** the held exposure in a live session, the sticks as a grass variety with a size range and a turn, both open tiles with their second try, the far band in a live results file, the pull by distance with the billboard slot on a pulled parent, the cost rows of the open and pulled tiles. **Read, not run:** the grass system's per instance options (`LandscapeGrassType.h` and `LandscapeGrass.cpp` in 5.9: Uniform scaling reads ScaleX, RandomRotation turns about the up axis only, it is on by default), and the far slot's parent (from the instance asset's own text).

**Code.**
- `gg_tile_make.stick_row`: the sticks' grass variety row from data, its density by variant. `gg_tile.json` `sticks`: mesh, scale 0.6 to 1.3, tilt 0, random turn, density by variant, each number with its source.
- `gg_probe.varieties`: a fifth item in a variety row sets the grass system's own size range (Uniform, `scale_x`) and turn (`random_rotation`), and the step reads them back from the saved grass type. `gg_routes` checks that item.
- `gg_tile.json` variants `opaque_open70` (11 parts) and `opaque_open55` (6 parts), lift 0 to 4 cm, no baked twig. `opaque_130_pulld` and `opaque_open70_pulld` for the pull by distance. `default_variant` unchanged.
- `gg_patch_make.hue_pull`: with `by_distance`, k is `k * saturate((depth - near) / (far - near))`, near and far as material parameters (`gg_pull_near_cm`, `gg_pull_far_cm`). `tint_parent.also` puts more parents on their own pulled copy, here `M_MS_Billboard`. `gg_colour.distance_k` is the same ramp in numpy.
- Tests: one new test and six new bad row cases in `test_gg_routes.py`, three new tests in `test_gg_tile_layout.py`, two in `test_gg_pull.py`, each file five runs green.

**The exposure is held.** The matcher sent 0.001 for 0.0, the kit took it, and the level then read brighter than its own (0.173 against 0.140). It stepped to 0.306, then 0.141, and held 0.141 (0.150, inside the 0.1 stop close test). Session `thick`: `lit pairs: 8, exposure not held 0`, every sky ratio 1.0. Sessions `open55b` and `pulld` started the matcher on 0.141 and kept it in one step: 2 and 4 lit pairs, none unheld. Across the three sessions the bare surface's read is equal to five places at both poses and the before frames' sky ratio against session `thick` is 1.0 at both poses, so the four panels of the sheets share one exposure.

**The table.** Base colour, untinted, eye height first and the check pose in brackets. Near band 4 to 10 m, far band 12 to 20 m. Dark share of the lit frame's near band (bare ground: 0.042, 0.064). Cost over the session's median floor of three, CSV GPU time and the GPU profiler, one read each.

| Tile | Parts | Cover near | Near gap | Near hue, light | Far gap | Far hue, light | Dark | Cost ms |
|---|---|---|---|---|---|---|---|---|
| default `opaque_130` | 130 | 99.3 (99.2) | 6.60 (6.77) | 0.60, 0.79 (0.60, 0.77) | 6.13 (5.91) | 0.58, 0.90 (0.64, 0.86) | 0.135 (0.121) | not taken |
| low `opaque_thin` | 65 | 98.6 (97.9) | 7.00 (6.95) | 0.55, 0.80 (0.56, 0.78) | 6.15 (5.92) | 0.55, 0.90 (0.63, 0.88) | 0.147 (0.127) | not taken |
| open 70 | 11 | 73.5 (65.1) | 5.36 (5.03) | 0.64, 0.89 (0.66, 0.88) | 4.56 (3.54) | 0.63, 0.89 (0.76, 0.93) | 0.205 (0.172) | 0.99, 0.82 |
| open 55, try 1 | 7 | 61.7 (53.9) | 4.97 (4.23) | 0.72, 0.90 (0.77, 0.90) | 4.37 (3.16) | 0.70, 0.88 (0.81, 0.95) | 0.168 (0.149) | 0.90, 0.85 |
| open 55, try 2 | 6 | 51.3 (42.0) | 4.19 (3.49) | 0.77, 0.91 (0.81, 0.92) | 3.53 (2.49) | 0.75, 0.91 (0.85, 0.95) | 0.154 (0.135) | 0.85, 0.82 |
| default, pull by distance | 130 | 99.3 (99.2) | 6.48 (6.65) | 0.57, 0.76 (0.57, 0.74) | 3.20 (2.77) | 0.72, 0.89 (0.70, 0.85) | 0.140 (0.122) | 1.92, 2.18 |
| open 70, pull by distance | 11 | 73.5 (65.1) | 5.51 (5.35) | 0.62, 0.87 (0.65, 0.86) | 2.12 (1.71) | 0.74, 0.87 (0.80, 0.91) | 0.210 (0.177) | 0.97, 0.96 |

Mix targets: hue 0.767, light 0.869. Open 55 try 2 meets both at both poses in the near band, the first tile to do so, with no tint. That fits the reading from part H's check that bare ground closes the mix. Open 70 sits at 73.5 % on its first try, so it kept its count. Open 55 landed at 61.7 % on 7 parts, just over its 50 to 60 range, and at 51.3 % on 6 parts, picked from the curve through try 1 (1 - exp(-a n), a = 0.137 a part at eye height).

The low tile reads as the default does: half the parts and half the pile still cover 98.6 %. Its leaves are big enough that 65 of them close a 2 m tile.

**The sticks.** The engine took the row: the read back gives scale 0.6 to 1.3 and random turn on the stick variety, 1.0 to 1.0 on the leaf tiles. Counted on the frames, not asserted: the default's eye frame shows about 11 sticks and its 10 m back frame about 12. Open 70 shows about 9 at eye height. Every one lies at its own turn. At about the same distance, lengths differ by up to about two times (in the default's eye frame, the stick in the middle left is near twice the one to its right). No two look like copies at a glance. They are still one scan, so the same fork shows on the big ones. The default and the low tile show the same sticks in the same places: same density, and the grass system places by position.

**Frames, looked at** (`sheets/thickness_eye_1p7m.png` and `thickness_back10_pitch20.png`, default, low, open 70 and open 55 try 2, ev100 0.141 held. The try 1 sheets are kept beside them).

| Panel | Verdict | Why |
|---|---|---|
| default, eye height | Not yet | A closed carpet, no ground shows. This is the thickness the owner called too much. The sticks now differ in size and turn |
| default, 10 m back | Not yet | The same. The green band of the field ends in a clear line at about 20 m |
| low, eye height | Not yet | Looks the same as the default. The lower pile does not show at this range and the cover is still 99 % |
| low, 10 m back | Not yet | The same as the default |
| open 70, eye height | Works | The old litter shows between the leaves in patches, so it reads as fresh leaves on a floor. The sticks no longer stand out against the leaf count |
| open 70, 10 m back | Works, close | The same, but near the camera the bare patches read paler and grainier than the leaves, so they show as blotches |
| open 55, eye height | Not yet | Bare ground is about half of the near view. The pale grainy patches and the leaf patches read as two floors side by side, though the numbers meet the mix |
| open 55, 10 m back | Not yet | The same. The patchwork is plainer from above |

**The pull by distance.** k 0 up to 8 m, rising to 1 at 16 m, on the leaves and on the far billboard. The maker shows both slots on a pulled parent on every copy (slot 0 on `M_gg_Foliage_gpulld`, slot 1 on `M_gg_Billboard_gpulld`), compiled with no errors. The far band's mean gap falls by about half (default 5.91 to 2.77 at the check pose, 6.13 to 3.20 at eye height, open 70 3.54 to 1.71) and its hue overlap rises (default 0.58 to 0.72 at eye height, open 70 0.63 to 0.74). Open 70 pulled meets the mix in the far band at the check pose (0.80, 0.91). The near band barely moves (gap 6.77 to 6.65), since only its last 2 m are past 8 m. Its hue overlap drops a little (0.60 to 0.57). Frames (`sheets/pulld_eye_1p7m.png`, `pulld_back10_pitch20.png`, no pull beside pull): **Works.** The green band at the field's end is gone and the field fades into the bare surface. The near leaves keep their green and yellow. Cost: the default pulled is 1.92 ms over the floor (2.18 by the profiler), the open 70 pulled 0.97 (0.96), about the same as open 70 unpulled.

**Picks, with their numbers.**
- Sticks: scale 0.6 to 1.3, a pick (no measured spread of fallen stick sizes was read). Tilt 0: the grass system has no per instance tilt and the fixture is flat. Density 5.0 per 100 m2 on the default and the low tile (the baked tile's rate), 3.5 on open 70 and 2.8 on open 55, a pick: 5.0 times the cover aim over the default's measured 99.3 %.
- Open 70: 11 parts, 73.5 % at eye height, inside 65 to 75. Open 55: 6 parts, 51.3 %, inside 50 to 60.
- Pull by distance: near 8 m, far 16 m, k 1.0, the brief's first try, not tuned.

**Answer:** the exposure is held now (ev100 0.141 over 14 lit pairs in three sessions). The thickness the owner asked for is reached by the part count, not the pile: open 70 (11 parts) looks right at eye height, the low tile does not differ from the default, and open 55 meets the colour mix but shows as patches. The sticks vary in size and turn through the grass system's own settings, and thin out with the leaves. The pull by distance halves the far band's gap and is the first fix that softens the field's end without flattening the near leaves.

**Not verified (part H second run):** any cost by the ab proof (each cost is one read over the floor); the default's and the low tile's cost with the sticks as their own variety; a stick count on any frame by a tool (they were counted by eye, about); whether the pale bare patches near the camera are the surface's lift or its scale (not measured); the pull by distance at any near and far other than 8 and 16 m, and on open 55; the far billboard's colour on a frame at its own distance (it only draws far out, the frames do not isolate it); a sheet from one session (open 55's panel is from session `open55b`, at the same held exposure).

### Block 2 part H, second run, the orchestrator's check (2026-12-06)

Gate on the committed head `d3b68fb`, bare in `.wt/gg`: `PASS gate all (135.7s) - 1118 tests, 15 skipped, lint clean`, exit 0. Merged to main. No Unreal process was left, and the pool's free space read 5.89 GB before and after.

Read by the orchestrator from the three results files, not from the builder's report: 14 lit pairs, every sky ratio 1.0, none unheld, and the cover, gap and mix of every row of the table. They match.

Looked at by the orchestrator: both thickness sheets and both pull sheets.

| Sheet | Verdict | Why |
|---|---|---|
| thickness, eye height | default: Works, as the thick end. low: Not yet. open 70: Works. open 55: Not yet | The low tile is the default again, so it is not a second thickness. Open 70 reads as fresh leaves on an old floor. Open 55 is a patchwork of two floors |
| thickness, 10 m back | open 70: Works. open 55: Not yet | The field's end softens as the cover drops, with no tint. The default's field still ends in a line |
| pull by distance, 10 m back | Works | The green band at the far end is gone on both tiles |
| pull by distance, eye height | Works, and hard to see | The far third turns a little browner. The near leaves do not change |

**Three readings.**
1. **Thickness is the part count.** Halving the pile and the parts (the low tile) changes nothing the eye sees. The dial that works is the count: 130, 11 and 6 parts give 99, 73 and 51 percent. So the thickness a site's data fills is the part count. A step between 11 and 130 is missing: about 20 to 30 parts for near 90 percent, not built.
2. **The sticks: better, not solved.** No two share a size and a turn, and the same fork still shows on each one, since it is one scan. About ten branch sized sticks in one view also reads as many. The density (5 per 100 m2) is the baked tile's rate carried over, a pick, not a measured value.
3. **The pale patches under the open tiles** are the lifted surface seen close. Near the camera its light pixels read near white, while the same surface far away reads tan. A guess, not measured: the lift is one gain of 8.1 on a dark scan, and a gain that large clips the scan's lightest pixels. If so, the cure is on the surface (a lift that keeps the top end), not on the leaves. To measure before the site step takes 0.154.

**Picks (D-067).** Open 70 (11 parts) with the pull by distance is the orchestrator's lead for the forest floor's default. The pick is the owner's (D-069), so `default_variant` stays `opaque_130` until the owner's look. The low tile (`opaque_thin`) adds nothing and can go once the pick is made.

### Block 3: the site

The forest floor and the lawn on the site level through the winning route, then colour from a runtime virtual texture tuned to the aerial ratios, then the far field in parallax ([[Parallax for the Far Field]]).

**Facts for the site step, read by a scout on 2026-12-06, nothing run.**
- The fixture and the site build place by the same engine system, the landscape grass system. The fixture: `probes/gg_probe.py:89-95`, where a map channel's value drives the density. The site: `step_grass.py:86-141`, one grass type per group, with cover textures wired to the grass output's pins.
- The build's steps: `site2sim_build/__init__.py:17-18` (terrain, light, start, ground material, trees, scatter, grass, wind). The switches are in `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/tuning.py`: `SCATTER_GRASS` off (`:310`), `GRASS_LEAF_LITTER` off (`:319`), `GROUND_PARALLAX` on (`:165`).
- **A gap:** the first site's `unreal/build.json` has no `ground_cover` block, and `step_grass` skips without one (`step_grass.py:87-90`). So the leaf tile needs its input named: the forest floor paint layer (`unreal/layer_forest_floor.png`, 2017 by 2017) or a new block in the package.
- The forest floor is 0.878 of the site (`validation/report.json`). Its area is not written down, about 3.6 km2 by the grid's size (inferred).
- A level of its own: `s2sue.py build <package> --level /Game/Sites/<id>/<id>` (`s2sue.py:376`), in a folder of its own, or its build clears another level's step assets ([[Known]]).
- Cost: `gg_probe.measure` (`gg_probe.py:395`) and `gg_cost.over` (`gg_cost.py:127`) against the same session's floor, budget 3 ms. No note records a frame cost on a site level with trees on. That is the step's first measure.
- The surface table: `tuning.py:191-199` (`LAYER_ALBEDO_TARGET`), forest floor 0.09, applied at `step_ground_material.py:538`. The measured 0.154 lives in `probes/gg_lift.json` only.
- Parallax: `tuning.py:165-168`, relief 4 cm, no distance limit found.

**To settle in the scope, before a builder:** the tile's input (the paint layer or a new package block, since the package is the only thing the Unreal step reads), where the tile's mesh lives once it leaves the probe folder, how the 0.154 lift reaches the build's table given reading 3 above, and the cost with trees on against the 3 ms.

### Block 3, the site step: scope (2026-12-07, D-072)

The owner's ask: open 70 with the pull is the default. Build the base on the site and expose its parameters, so it is easy to tweak later. Verifying can wait.

**Corrections to the facts above.** The package on disk in the main checkout was processed on 2026-11-30, before the cover maps, which is why it has no `ground_cover` block. The pipeline writes one today, with a `leaf_litter` group on the `grass_type` route (`pipeline/src/site2sim/rules/land_use.json:810`, and `fixtures/sites/hocking_hills_gorge/expected/unreal/build.json:820`). So the gap closes by processing the package again, not by a new block. The fetch cache is gone from the main checkout, so the site is fetched again too.

**The picks, each one edit away.**
1. **Input: the package's own leaf litter cover map.** It is already bound by the paint layers (D-022) and already reads light, wet and slope, so the leaf layer reads the site from its first build. No new package block, no map logic in the engine.
2. **A group of the grass step, not a step of its own.** A landscape material holds one grass output (`step_grass.py:101-103` deletes and remakes it), so a second step would fight the first. The leaf floor is the `leaf_litter` group behind its own switch, `GRASS_LEAF_LITTER` (off, `tuning.py:319`). Where its varieties come from is one swappable file: the scans (today's) or the leaf tile (new).
3. **The tile's home:** a shared folder under `/Game/Sites/` that no level's build clears, not `_probe`. The makers write there, named by variant. The build loads the tile and fails with the make command in its message when it is absent.
4. **The lift:** `LAYER_ALBEDO_TARGET["forest_floor"]` takes the measured 0.154, with 0.09 in its comment. It acts only where `GROUND_LAYER_CALIBRATE` is on, which the lane's level sets and the default build does not. If the calibration blackens canopy shade as it did before, the level is built with it off and the note says so.
5. **Parameters are tuning names**, each one settable for a single build by `--tuning`: the switch, the variety source, the tile variant, the tile's density and end cull, the sticks (a list of meshes, the size range, the density) and the pull (near, far, share). The tile recipe file stays the one home of a tile's own numbers. A tuning name picks or overrides, it never copies.
6. **The level:** `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`, in its own folder, with trees on. A lane that changes the plugin's Python builds from a local integration branch in the main checkout ([[Known]]).

**Prep, no Unreal.**
1. Fetch and process the first site into the lane worktree's own `sites/` and `cache/`, then validate it. `build.json` must hold `ground_cover` with a `leaf_litter` group.
2. `default_variant` in `gg_tile.json` becomes `opaque_open70_pulld`. The stick meshes become a list.
3. The grass step takes the leaf tile as the `leaf_litter` group's variety source, with the tuning names of pick 5. The pure parts (which source, the variety rows, the density from the recipe) have tests. The Unreal glue is written and marked as not run.
4. The table takes 0.154.

**Run, with Unreal, from the main checkout.**
5. The makers write the default variant's tile and its sticks into the shared folder.
6. Build the level with the switches on by `--tuning`. Run its `check`.
7. Frames at eye height under the canopy and from 10 m up, with the leaf floor off and on at one held exposure.
8. One cost read with trees on, the leaf floor off as the floor row. A number to report against the 3 ms, not a gate.

**Not in this step:** anything on in the default build, colour from a runtime virtual texture, the far field in parallax, the lawn, new scans, and the measures that only verify (D-072).

**Seams.** The variety source is one file. Every number is a tuning name or a recipe row. The switch off gives the build as it was.

**What the owner flies:** `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`.

**Stop:** the pool under 2 GB, the card over 7,800 MiB, the same proof failing three times, a fetch that would download over 1.5 GB.

### Block 3, the site step: prep (2026-12-07)

No Unreal in this part. Python, data and tests only.

**Built.**
- **The recipe has one home, in the build.** `gg_tile.json` moved from `tools/site2sim-ue/probes/` to `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/gg_tile.json`. The build runs in the editor and reads it beside its own code. The probes read it from there through `site2sim_build/leaf_tile.py` (pure). The other way, handing the build a path under `tools/`, was not taken: the build would then read a probe folder. `gg_lawn.json` and `gg_turf.json` stay beside the probes.
- **The default.** `default_variant` is `opaque_open70_pulld` (D-072), with the others named in `default_variant_why`, one edit away. The sticks' `mesh` is now `meshes`, a list with one entry. A variant's stick density is split over the list. The pulled variants name `sticks_like` (the unpulled tile whose stick density they take), as the fixture's routes did.
- **Where a group's varieties come from is one file each.** `grass_source_scans.py` is today's code moved, unchanged. `grass_source_leaf_tile.py` is new. `step_grass.grass_type` picks one by `cover_rules.grass_source` and imports it by name. Every group other than the leaf litter group stays on the scans.
- **The leaf tile source.** Its pure `plan()` gives the variant's tile rows (`placement.varieties`: seed, density, end cull), the stick rows (the variant's density, the size range, the turn), the shadow (`placement.dynamic_shadow`), the pull overrides and the make commands. A seed with a baked twig is swapped for the first seed without one, so the only sticks are the stick varieties'. With the defaults it gives exactly the fixture's route `pulld_open70` (block 2 part H second run), moved under the shared root.
- **The glue** (`grass_source_leaf_tile.varieties`) loads the tile and the sticks from the shared root and fails with the two make commands in its message when one is absent. A pull override is set on per level copies of the tile's slots (made in the level's own `step_grass` folder) as the variety's override materials, so the shared tile never changes. **Written, not run.**
- **The tile's home.** Both makers take env `GG_ROOT`, one folder under `/Game/Sites/`, default the probe folder, so the fixture works as before. `gg_patch_make.py` with `GG_LEAF_COPIES=1` takes its jobs from the recipe (`leaf_tile.copy_jobs`): the variant's leaf parts and its sticks, read from the probe folder and written under the root. The pulled copies' job is the one block 2H2's `make_jobs.py` wrote, now in the recipe's `copies` block. **Written, not run.**
- **The table.** `LAYER_ALBEDO_TARGET["forest_floor"]` is 0.154 (`gg_lift.json` `oak_litter_measured`), 0.09 in its comment. `test_gg_ground.py::test_the_lift_gain_is_the_builds_rule_target_over_measured` pinned 0.09 (gain 4.737). It now pins 0.154 (gain 8.105).
- **A correction to the scope.** The table acts where `GROUND_ALBEDO_CALIBRATE` is on (`step_ground_material.py:538`), not `GROUND_LAYER_CALIBRATE`. Both stay off. `LIGHT_PRESET` is worked out from `GROUND_ALBEDO_CALIBRATE` when tuning loads, so setting the switch by `--tuning` leaves the light preset at `clear_day`. That is for the Unreal step to note, not changed here.
- **Tests.** `test_leaf_tile.py` (new, 10 tests, five runs green). Each new check was also seen to fail: the default plan test on a closed carpet default, the scans test on a doubled density. Changed: `test_gg_tile_layout.py`, `test_gg_pull.py` (the recipe's new path), `test_gg_ground.py`.

**Tuning names** (`tuning.py`, each settable for one build by `--tuning`, each checked through `tuning_override.apply` by a test). None holds a recipe number.

| Name | Default | What it does | The alternative |
|---|---|---|---|
| `GRASS_LEAF_LITTER_SOURCE` | `"leaf_tile"` | where the leaf litter group's varieties come from, read only while `GRASS_LEAF_LITTER` is on | `"scans"`, the group's own scan rows |
| `LEAF_TILE_VARIANT` | `""` | the tile variant. `""` is the recipe's `default_variant` | any recipe variant, e.g. `"opaque_open70"` |
| `LEAF_TILE_ROOT` | `"/Game/Sites/_shared"` | where the makers write and the build loads | `"/Game/Sites/_probe"`, the fixture's |
| `LEAF_TILE_DENSITY_SCALE` | `1.0` | times every tile variety's density. 1.0 is the recipe's own | under 1 thins, over 1 thickens |
| `LEAF_TILE_END_CULL_SCALE` | `1.0` | times every tile variety's end cull. 1.0 is the recipe's spread | a longer field at more cost |
| `LEAF_STICKS_SCALE` | `()` | the sticks' size range. `()` is the recipe's own | any `[lo, hi]`, 0 < lo <= hi |
| `LEAF_STICKS_DENSITY_SCALE` | `1.0` | times the sticks' density. 1.0 is the recipe's own | 0 drops the sticks |
| `LEAF_PULL_NEAR_M` | `-1.0` | where the pull starts, m. Under 0 is the recipe's own | any m under the far |
| `LEAF_PULL_FAR_M` | `-1.0` | where the pull is full, m. Under 0 is the recipe's own | any m over the near |
| `LEAF_PULL_SHARE` | `-1.0` | the pull's share k at the far. Under 0 is the recipe's own | 0 to 1 |

`SCATTER_GRASS`, `GRASS_LEAF_LITTER`, `GROUND_LAYER_CALIBRATE` and `GROUND_ALBEDO_CALIBRATE` stay off. With the leaf litter switch on and the source set to the scans, the group's plan is the one from before (`test_leaf_tile.py::test_with_the_scans_picked_the_leaf_litter_plan_is_as_before`, on the fixture package's rows, worked by hand).

**The package.** **Not made.** The fetch got seven of eight slots into `.wt/gg/sites/hocking_hills/raw/` (16 MB, the fetch writes there, no `cache/` was made): biome, canopy (1.5 MB), elevation (13.1 MB), forest type, hydrography (170 s on its own), the reference elevation and the vectors. The imagery slot failed four times on the national map's NAIP image server, 504 Gateway Time-out: the first fetch (300 s for all slots), two retries of the slot alone (54 s, 86 s) on its query, and a third (268 s) that got past the query and failed on the image's info. The server's root answered meanwhile, so the fault is on its side. So `process` and `validate` did not run, there is no `build.json` and no `trees.csv`, and the `leaf_litter` row is not read from a fresh package yet. The expected fixture holds it (`unreal/cover_2.png`, channel `a`, classes `litter_leaves`, `litter_leaves_b`, `litter_leaves_c`). The pool read 5.89 GB free before and after. Logs and times in `.wt/gg/.runs/gg/block3prep/` (not in git). To finish: from `pipeline/`, `uv run python -m site2sim fetch --slot imagery ../examples/hocking_hills.json`, then `process` and `validate` as above.

**Next, for the Unreal builder, from the main checkout once this branch is merged into its local integration branch. Written, not run.**
1. Make the default variant's leaf copies and sticks, then its tiles, into the shared folder, one at a time:
   `python tools/ue-kit/uekit.py run tools/site2sim-ue/probes/gg_patch_make.py --env GG_LEAF_COPIES=1 --env GG_VARIANT=opaque_open70_pulld --env GG_ROOT=/Game/Sites/_shared`
   `python tools/ue-kit/uekit.py run tools/site2sim-ue/probes/gg_tile_make.py --ue-arg -EnablePlugins=NaniteAssemblyEditorUtils --env GG_VARIANT=opaque_open70_pulld --env GG_ROOT=/Game/Sites/_shared`
2. Build the level from this worktree's package with the switches on:
   `python tools/site2sim-ue/s2sue.py build .wt/gg/sites/hocking_hills --level /Game/Sites/hocking_hills_leaf/hocking_hills_leaf --tuning '{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true, "GROUND_ALBEDO_CALIBRATE": true}'`
3. Check it: `python tools/site2sim-ue/s2sue.py check .wt/gg/sites/hocking_hills --level /Game/Sites/hocking_hills_leaf/hocking_hills_leaf`

**Not verified:** anything in Unreal. The leaf tile source's glue, the override materials on a nanite assembly tile's slots, the makers with a root other than the probe folder, the copy job for the `_opq` stick (read from the recipe's words and the copies' names, its run record does not hold the job), and whether the plugin's own Python folder is on the path in a maker's commandlet (the makers add it by path to be safe). The fresh package: its imagery, `process`, `validate`, the tree count and the `leaf_litter` row, all blocked by the image server. The build commands above need that package first.

**The orchestrator's check of the prep (2026-12-07).** Gate on the committed head `f6ccb90`, bare in `.wt/gg`: `PASS gate all (156.9s) - 1128 tests, 15 skipped, lint clean`, exit 0. Merged to main: every new path sits behind a switch that is off.

**The package is made.** A fifth try at the imagery fetch failed the same way (504). The imagery slot fetched on 2026-11-27 for the same site was copied in from the main checkout's older package: its `site_sha256` equals the fresh slots', and it carries its own record of source and license, with its true fetch date. Then, run by the orchestrator in `.wt/gg`: `process` in 130 s (92,020 trees, forest floor 87.8 percent) and `PASS validate hocking_hills - 56 checks, 51 passed` (the five others are not gating or have no result, as before). The package is 224 MB. `build.json` holds `ground_cover` with the `leaf_litter` group on the `grass_type` route: `unreal/cover_2.png`, channel a, mean cover 0.58, over half on 75 percent of the site.

### Block 3, the site step: run (2026-12-07)

Run with Unreal from the main checkout on the local branch `integrate-leaf-floor`, the package in `.wt/gg/sites/hocking_hills` given by absolute path. Logs, frames and dumps in `.wt/gg/.runs/gg/block3/` (not in git). **Stopped early** on the brief's rule: the same proof (the tweak's grass-only rebuild) failed three times. The cost read was not run.

**Commands that worked** (from the repo root, Git Bash with `MSYS_NO_PATHCONV=1`):
1. `python tools/ue-kit/uekit.py run tools/site2sim-ue/probes/gg_patch_make.py --ue-arg -AllowCommandletRendering --env GG_LEAF_COPIES=1 --env GG_VARIANT=opaque_open70_pulld --env GG_ROOT=/Game/Sites/_shared`: 10 copies in 37.6 s. The prep's command lacked `-AllowCommandletRendering`: the plain commandlet cannot compile the pulled foliage copy (the same as part G's try 1).
2. `python tools/ue-kit/uekit.py run tools/site2sim-ue/probes/gg_tile_make.py --ue-arg -EnablePlugins=NaniteAssemblyEditorUtils --env GG_VARIANT=opaque_open70_pulld --env GG_ROOT=/Game/Sites/_shared`: 3 tiles in 26.6 s, after one fix (below).
3. `python tools/site2sim-ue/s2sue.py build <package> --level /Game/Sites/hocking_hills_leaf/hocking_hills_leaf --tuning '{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true, "GROUND_ALBEDO_CALIBRATE": true}'`: **407.5 s** (the build 250.8 s, the scatter graph 156.2 s). 92,020 trees, 13,620 scatter instances, grass groups lawn, rough grass and leaf litter. The leaf litter group's record is the plan with the defaults: six tile rows (10, 10, 10, 10, 5, 5 per 100 m2, ending at 12 to 20 m) and one stick row (3.5 per 100 m2, 0.6 to 1.3, 20 m), all under `/Game/Sites/_shared`.
4. `s2sue.py check` on it: FAIL only on the trees' and the scatter's repeat rules, "repeat not run", since no earlier build of this package exists to compare. Every other rule ok (trees: count, place, lean, crown, height, ground. scatter: weights, ground, counts. 100 heights, 20 weight points). Its dumps are kept in the run folder for a later `--trees-repeat` and `--scatter-repeat`.
5. Frames: `s2sue.py frames <package> --level ... --poses .wt/gg/.runs/gg/block3/poses_leaf.json --out ... --suffix __leaf_on --grass-wait-sec 120`, and the same with `--suffix __leaf_off --cvar "grass.Enable 0"`. The first off run failed once on "the editor is running a slow task", the retry passed.

**Fixes in the glue.**
- `gg_tile_make.py` loaded the base recipe's twig mesh for every variant. Open 70 pulled has no twig seed, so the patch maker makes no twig copy, and under `_shared` the load failed. Now the twig loads only when a seed lays one out (`needs_twig`, pure). The test `test_gg_tile_layout.py::test_the_tile_maker_loads_only_meshes_the_copy_jobs_make_under_the_shared_root` checks that every mesh the tile maker loads is one a copy job makes. Worked by hand, run five times green, and seen to fail under the old rule (it names the base twig `.../_shared/gg_patch/SM_gg_wd0pcgibw_nanite_pa`).
- The prep's first make command gains `-AllowCommandletRendering` (above). `leaf_tile.make_commands` still writes it without, so the build's "make it" message is one switch short. Not changed in this run.

**Frames**, at one held exposure (manual, ev100 12.5: with `GROUND_ALBEDO_CALIBRATE` set by `--tuning` the light preset stays `clear_day`, as the prep said). Off is `grass.Enable 0` on the same build, the cheapest honest off. It also turns off the lawn and rough grass groups, which show nothing at these forest floor poses in either frame.
- `frames/leaf_eye__leaf_on.png` against `__leaf_off.png`, 1.7 m up on the litter set's forest floor pose: **Works.** Near the camera the floor is single leaves with their own shading where off shows the flat surface's pebbly texture, and the leaves hand over to the surface by about 15 m with no visible line. The calibrated table (0.154) did not blacken the shade at this exposure: the shade is dark but reads, dark share (pixels under 10 of 255) 0.46 on, 0.53 off.
- `frames/leaf_up10__leaf_on.png` against `__leaf_off.png`, about 10 m up, 20 degrees down, in the widest canopy gap within 30 m (picked from the package's tree list, 2.5 m past the nearest crown): **Not yet.** On and off look nearly the same. The ground in view is 13 m and more away, where the tiles end (12 to 20 m) and the pull hands them to the surface, so little leaf shows. That is the end cull, a tuning matter (`LEAF_TILE_END_CULL_SCALE`), not chased. A first try at the eye spot itself sat inside a crown (`leaf_up10_in_crown__leaf_on.png`, kept).
- A pixel difference of on and off is not a clean read here: the wind step moves the crowns and their shadows between sessions, so even the top third, with no leaf floor, differs.

**Card.** Peaks by a 2 s poll: the build 5,935 MiB, the leaf on frames 7,265 and 7,061, the off frames 6,820. Before the runs 1,755 to 2,127 MiB were held by other apps. Under the 7,800 stop, by 535 MiB at worst.

**Cost.** Not read. `tools/site2sim-ue/probes/gg_site_cost.py` is written for it (the fixture driver's card watch and measure, the frames verb's level load, grass on against `grass.Enable 0` at one pose) and **not run**: `cd pipeline && uv run python ../tools/site2sim-ue/probes/gg_site_cost.py /Game/Sites/hocking_hills_leaf/hocking_hills_leaf <poses_leaf.json> leaf_eye <out>`.

**The tweak proof: not proven.** `s2sue.py build ... --steps step_grass --tuning '{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true, "GROUND_ALBEDO_CALIBRATE": true, "LEAF_TILE_DENSITY_SCALE": 0.5}'` failed three times.
- Try 1 (91.8 s): "could not create the grass type for lawn". The folder clear force deletes the step's five assets, but the three grass types stay on disk, still referenced by the level's ground material, and `create_asset` refuses a name that exists.
- Try 2 (116.5 s), with the grass step changed to reuse the old type when the create is refused: the build itself finished and saved (its record shows the tile rows at 5, 5, 5, 5, 2.5, 2.5, half the defaults, sticks unchanged at 3.5), but the refused create logs an error and the kit fails the run on it.
- Try 3 (95.5 s), with the step asking `unreal.find_object` first: not found (the type is on disk, not loaded), the create refused again.
- So the grass step cannot be rerun alone on a level that already has grass. The change was reverted, nothing of it is committed. The fix to try next: in `step_grass.grass_type`, load the type with `EditorAssetLibrary.load_asset` when `does_asset_exist` says it is there, and create it only when not. Its varieties are replaced anyway.
- **The level is left at the tweak.** Try 2 saved the grass types with the tile density at 0.5, and try 3 failed before changing them. To set it back, rebuild the level whole with the three switches (step 3 above, 407.5 s), or the grass step alone once the fix is in.
- `tools/site2sim-ue/probes/gg_grass_readback.py` reads a grass type back from the saved asset (env `GG_GRASS_TYPE`), for the read-back the proof needs. **Not run.**

**How to tweak** (each one build, by `--tuning` alone, no file edit):

| Name | What it changes | The command | Rebuild time |
|---|---|---|---|
| `LEAF_TILE_DENSITY_SCALE` | times every tile variety's density | the build of step 3 with `"LEAF_TILE_DENSITY_SCALE": 0.5` added | whole level 407.5 s (with the default 1.0). Grass step alone: fails today, see above |
| `LEAF_TILE_END_CULL_SCALE` | times every tile variety's end cull | the same, with `"LEAF_TILE_END_CULL_SCALE": 1.5` | not timed |
| `LEAF_TILE_VARIANT` | the tile variant (its tile must be made first, the two makers with its `GG_VARIANT`) | the same, with `"LEAF_TILE_VARIANT": "opaque_open70"` | not timed |
| `LEAF_STICKS_DENSITY_SCALE`, `LEAF_STICKS_SCALE` | the sticks' density, their size range | the same, with e.g. `"LEAF_STICKS_DENSITY_SCALE": 0` | not timed |
| `LEAF_PULL_NEAR_M`, `LEAF_PULL_FAR_M`, `LEAF_PULL_SHARE` | the pull's distances and share, set on per level copies of the tile's slots | the same, with e.g. `"LEAF_PULL_FAR_M": 20` | not timed, and the per level copies' create may hit the same rerun refusal |
| `GRASS_LEAF_LITTER` | the leaf floor on or off at build time | step 3 without it | whole level 407.5 s |

**Not verified:** the cost with trees on (not run). The tweak's read-back from the engine, and a grass-only rerun of any kind. The pull overrides on the tile's slots (`_pulled`, never reached with the defaults). The check's repeat rules. The 10 m pose's leaf floor at a longer end cull. Whether the lawn and rough grass groups draw anything on this site (not looked at). The calibrated surface on lit, open ground (the frames are forest floor only).

**The orchestrator's check of the run (2026-12-07).** Gate on the committed head `0ccef70`, bare in the main checkout: `PASS gate all (177.0s) - 1140 tests, 4 skipped, lint clean`, exit 0. Merged to main, and the local branch is gone. No Unreal process was left. The pool reads 5.64 GB free, 0.25 GB less than before the run.

Looked at by the orchestrator: the eye height pair. **Works:** with the leaf floor on, the near 15 m is single leaves with their own light, and off shows the flat surface. No line where they end. Two things to tune later, not faults: the floor under the canopy is very dark at this exposure, and the sunlit ground far out reads pale. The 10 m pair was not seen by the orchestrator.

The stop was the right call. The step's own clear leaves the grass types on disk while the level's material still points at them, so the fault is in the grass step and older than this lane: no level with grass could ever rerun that step alone. The fix is small and is the Board's first step.

### Block 3, the grass step reruns alone: run (2026-12-07)

The fix: `site2sim_build/asset_reuse.py` has one helper, `load_or_create`. It loads an asset when `does_asset_exist` says it is there, else creates it, and raises with the path when the create gives None. `step_grass.grass_type` and the pull's `_pulled` both use it, so the folder clear no longer breaks a rerun on a level whose ground material still points at the old grass types. `make_commands`' patch maker command now passes `--ue-arg -AllowCommandletRendering`. Tests: `tools/site2sim-ue/tests/test_asset_reuse.py`, five tests, run five times, all green, plus `test_leaf_tile.py` (15 passed in all). The patch maker test failed once under the old command. The helper tests failed by import before the module existed.

Run against the leaf level (all logs under `.wt/gg/.runs/gg/block3b/`):

- Proof A, the rerun at the defaults: `s2sue.py build <package> --level /Game/Sites/hocking_hills_leaf/hocking_hills_leaf --steps step_grass --tuning '{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true, "GROUND_ALBEDO_CALIBRATE": true}'`. PASS in 157 s (the whole build was 407 s). Read back with `gg_grass_readback.py`: seven varieties, tile rows 10, 10, 10, 10, 5, 5 per 100 m2 ending at 12, 14, 16, 18, 20, 20 m, one stick row 3.5 with size 0.6 to 1.3 ending at 20 m, total 53.5, no override materials. This restored the level to the default density.
- Proof B, the per level pulled copies: the same command with `"LEAF_PULL_FAR_M": 20`. First run PASS in 203 s, second run (the load path) PASS in 206 s. Both read backs were identical: total 53.5, and the six tile rows carry six override materials each, `MI_<mesh>_<i>_pull` under the level's `step_grass` folder, the stick row carries none. The path that had never run now works, rerun included.
- Restore: step A's command again, PASS in 121 s, read back equal to proof A (compared as data, same).
- Frame: `s2sue.py frames ... --suffix __rerun --grass-wait-sec 120`. First try failed on the slow task message, the retry made the frames but the checker failed: `leaf_eye` is 63.3% pure black, the limit is 20%. Looking at `leaf_eye__rerun.png` beside `leaf_eye__leaf_on.png`: the rerun frame has dark spiky shapes standing over the floor and the leaf litter does not read. The earlier frame shows leaves on the ground. Verdict: Not yet. So proofs A and B passed by read back only: the grass types were right and the picture was wrong. The cause and the fix are below.
- Cost read with trees on, `leaf_eye`: grass on 20.393 ms GPU, `grass.Enable 0` 15.408 ms, a gap of 4.985 ms. **Void:** it was read on the broken level, with tall grass drawn all over the floor. The good read is below. Profile graphics 20.18 vs 14.85 ms. The off row also turns off the lawn and rough grass groups. Card peak 6,972 MiB (the limit was 7,800). This read was taken on the frame that failed, so its black shapes may be in the number. Treat it as a number only.
- Storage pool 6.39 GB free before and after. No Unreal process left running.

**The broken frame: cause and fix (2026-12-07).**

- Read from the package by the orchestrator, no Unreal: at `leaf_eye` the cover maps give lawn 0.0, rough grass 0.0 and leaf litter 0.81 (5 by 5 texels at column 1045, row 428), and much the same 5, 10 and 20 m ahead. So nothing tall belongs there. `leaf_up10__rerun.png` shows tufts all over the floor that the whole build's frame does not have.
- Ruled out: the shared tile and patch assets (not written since the makers ran), and the cover textures' settings and the grass output's types and pins (read back in `diag/3_textures_material.json`, as the step sets them).
- Measured in one editor session by `tools/site2sim-ue/probes/gg_rerun_diag.py` (outputs in `.wt/gg/.runs/gg/block3b/diag/`): the eye frame before `grass.FlushCache` is broken and the frame after it is right. So after a rerun the landscape still draws from the grass maps of the earlier run. The rerun's own record also shows the folder clear deleting nothing (`folder_deleted: false`), so the cover textures import over the old ones. A whole build starts with no folder and never meets this.
- The fix: `step_grass.flush_grass`, at the end of the step, runs `grass.FlushCache` and marks every landscape actor changed so the save keeps it. It runs only where `SCATTER_GRASS` is on, so the default build is as it was.
- Proofs, each the grass step alone and then the frames verb with its own black check:
  - At the defaults, 110.0 s. `frames/leaf_eye__fix1.png`: **Works.** It matches `block3/frames/leaf_eye__leaf_on.png`: single leaves on the floor, no tufts.
  - With `"LEAF_TILE_DENSITY_SCALE": 0.5`, 109 s. `frames/leaf_eye__half.png`: **Works.** No tufts, and a thinner floor with more bare ground showing.
  - At the defaults again, 110 s, read back 7 varieties and 53.5 per 100 m2. `frames/leaf_eye__fix2.png`: **Works.**
  - All three eye frames were seen by the orchestrator. The frames verb read `leaf_eye` mean 34 to 35 and `leaf_up10` mean 44 on each run.
- So a tweak is one command of about 110 s, against 407.5 s for the whole build. With a frame it is about five and a half minutes.
- Cost with trees on at `leaf_eye`, on the final state (`block3b/cost2/cost.json`): grass on 15.652 ms on the card, `grass.Enable 0` 15.686 ms. No gap above the noise (profile graphics 15.38 against 15.57). The render thread reads 17.05 against 15.48 ms, 1.6 ms more with the grass on. The grass was drawn in the on row: 263,044 scene instances against 105,980. Against the 3 ms budget: met. It is one pair, so the noise is not measured, and the off row also turns off the lawn and rough grass groups.
- Card: 6,972 MiB at the highest over all the runs, under the 7,800 stop. The pool read 6.39 GB free before and after.
- The level is left at the defaults.

**What went wrong in the work, and its check.** The first proof took a read back of the saved grass type as proof of what is drawn. It was not. The frames verb's black check caught it (63.3 percent pure black against a limit of 20). No gate check can, since it needs Unreal. The rule is in [[Known]]: a grass rerun is proven by a frame. Both builders were cut short by a server fault, so the orchestrator ran the cost read and wrote this part from their logs.

Not verified: which mesh the tufts were (the probe's instance counts read 0 for every component, before and after the flush). The engine's own reason for keeping the old maps. A whole build with the flush in it (the three proofs are reruns). The check's repeat rules. The noise of the cost read. The 10 m frames were checked by the frames verb only, not by eye.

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

## Later: layers that read the site

Raised by the owner on 2026-12-06, during the turf pull, for later: how the grass and leaf layers are built should take context from the landscape that was picked, and from its data. No go yet.

The orchestrator's reading, not confirmed: the cover maps already say where a layer goes. The package should also say what it is made of.

- The leaf mix from the forest type and the tree species above.
- Litter depth and cover from the canopy, the slope and where leaves collect.
- Mown lawn, meadow or bare ground from the land use.
- The season from the site's date.

The seam is there: a tile's recipe is a data file, so a site's data can pick one or fill one. Weigh it with block 3.

Added on 2026-12-06 (D-069): the owner finds the leaf layer good and too thick, and wants its thickness to vary with conditions. So the first thing a site's data fills is how much leaf lies on the ground: the tile's part count, its pile height and its density, by canopy, slope, hollows and season. Part G frames one thinner tile beside the default as a first pair to point at.

Added on 2026-12-06 (D-071): the leaf mix follows the situation too. Fresh leaves and old litter are both wanted, picked by the site's season or condition. Today the hue pull's share k is that dial, from the scans' own green and yellow at 0 to the surface's brown at 1. Dead leaf scans are the better far end of it, later.

## Stop

- The same proof fails three times.
- The card passes 7,800 MiB.
- An Unreal process the lane did not start is still there after 15 minutes of waiting.
- No installed scan has real relief. That is a finding: report it.
