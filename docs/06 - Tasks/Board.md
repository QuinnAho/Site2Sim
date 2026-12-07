---
updated: 2026-12-06
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]]. Traps and what is not verified: [[Known]]. Queued experiments: [[Experiments]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## In progress

**State on 2026-12-06, late evening: part G of [[gg geometry ground]] is running its Unreal sessions in `.wt/gg` and holds the Unreal slot.** Its first try stopped on a full data drive, and space was freed (D-070). The lift itself is proven: the bare surface read 99 percent of the expected value, on a partial capture. The owner finds the leaf layer good and too thick (D-069), so part G also frames a thinner tile. Parts D, E and F, the three cost guards and part G's prep (the surface lift as a switch on the fixture, its targets in `gg_lift.json`) are on main, the code gated at `469605c` (`PASS gate all (142.2s) - 1071 tests, 15 skipped, lint clean`).

On main now:
- The surface, on by default: blending, anti-tiling, wet and moss, the one-tap parallax ([[gp ground plants]], step 2). Not yet: the grass from the air, the car park edges, lit bare soil, moss.
- The cover maps, and talus, stream stones and litter from two terrain fields.
- Grass through the landscape's grass system, behind `SCATTER_GRASS`, off. The lawn at 15 clumps per m2 reads as a rough meadow.
- Lane [[gg geometry ground]], blocks 1 and 2, on a fixture: a judge that tells geometry from a flat material, and the leaf floor as a 2 m Nanite assembly tile with Preserve Area. Inside the budget of 3 ms (D-066): 130 opaque parts ending over 12 to 20 m, 2.0 ms, the default (D-067), or 65 masked parts, 2.2 ms. The end breaks into patches. The colour is not yet: a colour distance of 23 to the forest floor surface against a target of 5, and the scans' own tint does not move it. The lawn, from three free turf scans over the grass surface: 1.9 ms at 15 m with no grass shadow, not a mown lawn yet, and not run in part F. Frames: `.wt/gg/.runs/gg/block2f/l2/sheets/` for the leaves, `.wt/gg/.runs/gg/block2e/g1/sheets/` for the lawn.
- Both calibrations, the albedo with its exposure and the grass layer, are built and off.
- The cost measure's three guards (D-068): one tag per cost row, a row void when its post processing state differs from its floor's, and the routes file checked before the editor starts. Not yet run in a live editor.

Next two steps:
1. **Running:** lift the surface, then tint what is left, on the fixture (part G, scope in the lane note). Measured since part F ([[Leaf Litter Albedo]]): dried oak litter reads 0.154, the forest floor scan 0.019 and the leaf tiles 0.135, so the surface is the side to move. The lift is tried at the table's 0.09 and at the measured 0.154. Then the lawn, where the pick between turf tiles and the grass surface alone is the orchestrator's (D-067).
2. The site step: the forest floor as leaf tiles behind a switch, on a level of its own, measured with trees on. Then colour against the aerial ratios, and parallax on bare ground inside 50 m ([[Parallax for the Far Field]]). The owner's later steer, layers that read the site, is near the end of [[gg geometry ground]].

**Frames for the owner (tc, merged on D-057):** fly `/Game/Sites/hocking_hills_crowns/hocking_hills_crowns` beside lane tl's `/Game/Sites/hocking_hills_trees/hocking_hills_trees`. Or open `.runs/tc-level/cmp_forest_above_300m.png` (tl left, tc right), then `.runs/tc-level/frames/`. The crown outlines on the aerial image: `.runs/tc-level/crowns/crowns_dense_canopy_x1.png`.

## Waiting on the owner

0. **Experimental features, where they are on (D-065).** Taken: each sits behind its own switch, on in the lane's levels and off in the default build until the owner's look. A word flips the defaults instead.
0. **Epic's PCG grass recipe on the GPU: now or later.** Taken as later, since a tile needs under one instance per m2.
0. **The sky fill, then the albedo and exposure correction: go or later.** The grass contrast measure found leaf litter and asphalt 4 to 5 times too dark and the exposure 2.5 stops over the sunny 16 value. The cure is built and off, since canopy shade went black with trees in. New on 2026-12-06: the leaf tiles measure 6 to 7 times the forest floor surface's base colour, which points the same way, and so does a measured value: dried oak litter reads 0.154 against the scan's 0.019 and the table's starting 0.09 ([[Leaf Litter Albedo]]). Part G tries it on the fixture only. The table's value for the forest floor is picked after its frames.
0. **Later: some trees still look unnatural** (the owner, 2026-11-30, after flying the trees level: it looks good, revisit later). Which trees is not said yet. Ask when it comes back.
0. **The ground layer, two picks left** ([[Realistic Ground - Approaches]]): picks 1 to 3 are taken (D-053, D-059). The downwash proof stays later (not asked). Who labels the check points is later, so rung V3 waits.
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
1. **Experiment x4, the rest of the second pass: go or later.** The memory measurement has its go (D-059). The frame cost and a clean wind proof wait.
3. **A lidar canopy for the trees: go or later.** Was x7, the lidar check on tree heights. Research of 2026-11-30 ([[Crown Delineation from Canopy Height]], section 4): the Ohio statewide lidar of 2021 (QL1, about 17 points per m2, leaf-off, public domain) covers the site and is in the public EPT bucket, about 750 MB for the site. Recommended: a second canopy module in the same slot, real heights and real crown positions in place of the model's estimate. One to two lanes, and it adds laspy and lazrs. Leaf-off returns may thin deciduous crowns, which the lane measures.
3. **The trees under the canopy: go or later.** Research of 2026-11-30 ([[Understory from Inventory]]): a stand table from FIA plots in 12 southeast Ohio counties by forest type, minus the crowns tc finds. About 1,300 stems per ha under the canopy, about 405,000 on the site, so the frame cost on the 8 GB card is the risk. About two days of work. Recommended after tc merges, with a cap on the count and a frame cost measure first.
4. **The remote branches `terrain`, `x10`, `ground`, `rock-b`, `world-anchor`, `nature-cliffs` and `land-use-rules`: delete them, yes or leave.** All seven are fully on main. The same question for the branches merged since: `tree-mix`, `tree-location`, `ground-scores`, `tree-crowns`, `nature-lean`, `ground-surface`, `ground-cover`, `ground-plants`, and the local `integrate-tc`, `integrate-n1u` and `integrate-ground`. The worktrees of 14 merged lanes were removed on 2026-12-06 to free the data drive (D-070). Four are left: `.wt/gg` (the lane in hand, with the fixture frames), `.wt/x4` (stays for x4's second pass), and `.wt/ap`, `.wt/tmem` and `.wt/v1` (all three merged, 6.8 GB together): remove those three, yes or leave.
4. **The data drive: a re-trim, and more room.** The pool behind the data drive has about 5 GB free after D-070, and the volume's own free figure overstates by about 93 GB. A re-trim as administrator hands the freed space back to the pool. The project's content is 44 GB and each lane's worktree 1 to 5 GB, so a larger pool is worth a thought.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table (D-018, tree density is in the first item), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## Next, not started

The Unreal queue, in order: the surface lift and the tint (part G, running), the site step.

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| n2 on | Turn rule n2 on by default (merged off, D-047). It changes only the species column, so it shows once species other than oak have assets ([[n2 nature species]]) | no | the owner's word, best with the species map |
| 2 | The rest of milestone 2: the georeference, the level's own checks and frames | yes | a lane note and the owner's go |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]). HLOD and distance proxies are the lead for the cost ([[Geo Plugin Prior Art]], last section) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Parked with the flight side (D-016)

Not dropped. They come back when the owner reopens the flight side.

- x9: PX4 on its own physics with Unreal drawing the pose ([[PX4 with Unreal]]). It also needs Linux or WSL2.
- Three more flight log readers: `px4_ulog`, `zurich_mav`, and `telemetry-parser` as one reader for several cameras.
- The replay rung of [[Validation]] (V6), and the runtime plugin for the drone and its sensors.
