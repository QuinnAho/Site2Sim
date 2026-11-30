---
updated: 2026-11-30
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]]. Traps and what is not verified: [[Known]]. Queued experiments: [[Experiments]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## In progress

On D-051 to D-056, the owner's calls of 2026-11-30: bring the layers together, trees that follow the location, and the ground layer.

**Handoff, 2026-11-30, night run (loop, 3:25 to 6:40 AM).** Done, on main and pushed: four research notes ([[Crown Delineation from Canopy Height]], [[Tree Crown Detectors]], [[Understory from Inventory]], [[Tree Memory Budget]]); gp step 1, the four ground score layers (`b8336ca`); lane tc, one tree per crown, with its level built, checked and framed (`c5bb212`, `PASS gate all (112.5s) - 718 tests, 3 skipped, lint clean`). Main's package was processed again and equals the tc level's. Details in the [[Devlog]].

**Running:** nothing. No Unreal process is open and no agent runs.

**Built, waiting on the owner's look:** lane n1u, the lean in the level, on branch `nature-lean` (`114d7be`, gate green), level `/Game/Sites/hocking_hills_lean/hocking_hills_lean`, frames in `.runs/tc-level/lean_frames/` ([[n1u nature lean]], result section). D-057's merge on the orchestrator's look covered only the night's first batch. To merge on the owner's OK: `git merge --no-ff nature-lean` on main, gate, push. The local branch `integrate-n1u` already holds that merge, tested.

**Frames for the owner (tc, merged on D-057):** fly `/Game/Sites/hocking_hills_crowns/hocking_hills_crowns` beside lane tl's `/Game/Sites/hocking_hills_trees/hocking_hills_trees`. Or open `.runs/tc-level/cmp_forest_above_300m.png` (tl left, tc right), then `.runs/tc-level/frames/`. The crown outlines on the aerial image: `.wt/tc/.runs/tc/crowns_dense_canopy_x1.png`.

**The next three steps:**
1. The owner's look at n1u, then merge it.
2. Measure what holds video memory on the tc level (the first measurement in [[Tree Memory Budget]], section 5): it peaked at 7,263 to 7,331 MiB of 8,192 in frames. This is part of x4's second pass, which waits on a go. Needed before any more trees or plants.
3. The ground's Unreal steps, once the owner answers the picks in [[Realistic Ground - Approaches]]. The blending pass (go D-041, D-043) is that note's option S1, so its lane note waits on pick 2.

## Waiting on the owner

0. **Later: some trees still look unnatural** (the owner, 2026-11-30, after flying the trees level: it looks good, revisit later). Which trees is not said yet. Ask when it comes back.
0. **The whole ground layer, four picks left** ([[Realistic Ground - Approaches]]): one lane is taken (D-053) and step 1 has its go (D-056). Open before any Unreal step: the surface stack, grass types plus a PCG plant branch, a later downwash proof, and who labels check points.
0. **Later: Substrate and fog screen space scattering where needed.** Raised by the owner on 2026-11-29. Substrate is already on in the project (`r.Substrate=True`). FSSS is real in 5.9: `r.Fog.ScreenSpaceScattering`, asked for by the height fog's own switch (`FogSeparateComposition.cpp:28-81`, read, not run). Where each earns its frame cost, such as leaves, wet rock or morning haze in the gorge, is a research note to write. Not started, and no go yet.
0. **Later: the owner's notes on the grown branches** (2026-11-29, after the v1 merge, not urgent). Some branch angles look odd, and branches should generally rise above 45 degrees. Part 4 now measures it: the share of order 1 limbs under 45 degrees runs 0.06 to 0.44 over V1 to V8, higher on the 70-cycle trees, with no band yet. The branch also does not blend into the trunk where it joins: no collar or smooth junction. Read the PVE mesher's junction settings first, then test. Best folded into v1 part 4 or the per-species rules.
0. **Later: drone video, other video and photos as an input.** Raised by the owner on 2026-11-29: once real footage is in the loop, how does it go into the pipeline? Ideas to weigh, nothing decided: a new fetch module that takes a user's video or photo set and records it in the manifest as user-supplied, with its source, date and license. Uses could include a reference for tree species and form, ground truth for validation (rung V3 labels, or frames of the level set beside real frames from the same pose), and terrain or objects by photogrammetry. The flight log readers and the two public flights in `data/` are the starting point. Related: the user-supplied heightmap or photo idea from [[NWIRO Prior Art]]. Not started, and no go yet.
0. **Later: growth and scaling rules per species.** Raised by the owner on 2026-11-29, after v1 merged: different trees grow and scale by different rules. The likely shape is one module per species, each with its own Grower settings row, its real width and height curves as the target ([[Oak Crown Reference]] for the oaks), and its own way to reach height, such as more cycles or the Scale node. Part 4's Scale step for the tall oaks is the first case. Not started, and no go yet.
0. **A lane that fits Grower settings to Quixel's trees: go or later.** A script grows, dumps and scores each try with lane tf's judge, and searches the settings until a grown tree sits inside a species band. About 40 tries an hour. The route to hemlock, hickory, tulip poplar and sycamore, which have no Quixel stand-in ([[PVE Craft]], last section). Best after v1 part 2 shows which settings matter.
0. **Open calls from the nature research.** Tree density: the fill targets 130 trees per hectare from an unsourced number, while Ohio field data says 378 at 10 cm and up, mostly the sub-canopy layer. Raise it and pay the frame cost on the 8 GB card, or later. What to build first among the new rules: the talus apron under cliffs (S8), standing dead trees (S6), the sub-canopy layer with gaps (S3, S10), or the gorge wall route. N2 already had its go and runs as lane n2 (D-047). Hemlock, hickory, tulip poplar and sycamore have no close Quixel stand-in, so growing them with PVE is the likely route once the diagnosis shows a Grower can make a natural tree.
0. **Three small ideas from [[NWIRO Prior Art]]: go or later, each.** A place name as the request, resolved to a box before the pipeline. A user's own heightmap or photo as a terrain module, marked user-supplied in the manifest. A thin chat route that runs the pipeline from a prompt.
0. **For a paid plugin (D-040):** bundling Quixel files is likely not allowed, and each user fetching their own copy fits the license text but is unconfirmed. Asking Epic in writing is the owner's call.
0. **Geometry detail added by hand (D-034): go or later.** The other two follow-ups from the look at the ground have their go (D-041, D-043) and are one lane under Next. The criteria are in [[Experiments]].
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
3. **A lidar canopy for the trees: go or later.** Was x7, the lidar check on tree heights. Research of 2026-11-30 ([[Crown Delineation from Canopy Height]], section 4): the Ohio statewide lidar of 2021 (QL1, about 17 points per m2, leaf-off, public domain) covers the site and is in the public EPT bucket, about 750 MB for the site. Recommended: a second canopy module in the same slot, real heights and real crown positions in place of the model's estimate. One to two lanes, and it adds laspy and lazrs. Leaf-off returns may thin deciduous crowns, which the lane measures.
3. **The trees under the canopy: go or later.** Research of 2026-11-30 ([[Understory from Inventory]]): a stand table from FIA plots in 12 southeast Ohio counties by forest type, minus the crowns tc finds. About 1,300 stems per ha under the canopy, about 405,000 on the site, so the frame cost on the 8 GB card is the risk. About two days of work. Recommended after tc merges, with a cap on the count and a frame cost measure first.
4. **The remote branches `terrain`, `x10`, `ground`, `rock-b`, `world-anchor`, `nature-cliffs` and `land-use-rules`: delete them, yes or leave.** All seven are fully on main. Locally, the worktrees of merged lanes `.wt/2c`, `.wt/2d`, `.wt/2e`, `.wt/tf`, `.wt/n2`, and since 2026-11-30 the merged `.wt/tm` and `.wt/tl` (each with a processed package), still hold their run records, frames and built levels (2c alone is 3.8 GB), and `.wt/2e` has the probe level `/Game/Sites/_probe/t2e_fixture`: remove them, yes or leave (`.wt/n2` holds the one package built with rule n2 on, with its `moisture.tif`). `pve-wind` with `.wt/x4` stays for x4's second pass. Since the night of 2026-11-30, also merged: `ground-scores` (`.wt/gp`) and `tree-crowns` (`.wt/tc`, which holds the DeepForest group's 2 GB environment and the crown overlays), and the local branch `integrate-tc`.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table (D-018, tree density is in the first item), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## Next, not started

The Unreal queue after D-045, in order: 2f, the blending pass, then n1's Unreal half. Re-process the owner's site package first: it predates n1, g1 and r1.

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 2f | Grass on by default, and more Fab assets for variety, free Quixel only (D-038, D-040). Proposed to fold into lane gp | yes | the owner's word on gp's pick 3 |
| blend | The blending pass with the displacement tuning, one lane (D-041, D-043). Recipes: [[Ground Blending State of the Art]], [[Nanite Displacement and Tessellation]] | yes | its lane note. Go given |
| n2 on | Turn rule n2 on by default (merged off, D-047). It changes only the species column, so it shows once species other than oak have assets ([[n2 nature species]]) | no | the owner's word, best with the species map |
| n1u | n1's Unreal half: each moved tree placed at its trunk with its lean, from build.json's trunk and lean columns ([[n1 nature cliffs]]) | yes | its lane note. Go given (D-041) |
| 2 | The rest of milestone 2: the georeference, the level's own checks and frames | yes | a lane note and the owner's go |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]). HLOD and distance proxies are the lead for the cost ([[Geo Plugin Prior Art]], last section) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Parked with the flight side (D-016)

Not dropped. They come back when the owner reopens the flight side.

- x9: PX4 on its own physics with Unreal drawing the pose ([[PX4 with Unreal]]). It also needs Linux or WSL2.
- Three more flight log readers: `px4_ulog`, `zurich_mav`, and `telemetry-parser` as one reader for several cameras.
- The replay rung of [[Validation]] (V6), and the runtime plugin for the drone and its sensors.
