---
updated: 2026-12-08
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]]. Traps and what is not verified: [[Known]]. Queued experiments: [[Experiments]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## In progress

**Night run of 2026-12-08, lane [[rl realism look]] (D-073). Report: [[2026-12-08 Night Run]].** The owner flew the leaf level and asked what it still lacks. Measured beside real photos, the site's own July ones included: pure black is 0.41 against 0.01, the ground's saturation 0.52 against 0.24, green at trunk height 0.057 against 0.36. So, in order: the light is one exposure set for open ground, the floor is too saturated and too green, and the understory is missing. On main (`23ae624`, `PASS gate all (307.7s) - 1212 tests, 4 skipped, lint clean`), all behind names with the defaults unchanged, and **none of it run in Unreal** (an editor the lane did not start held the slot all night): the realism read (`rl_read.py`), an auto exposure mode with local exposure and the fix of the calibrate switch's exposure trap, any cover group through the whole-site grass route, `--tuning` on `check`, and the understory in the pipeline ([[us understory]]: 318,608 stems at the inventory's count, packages at 10, 30 and 100 percent in `.wt/us/sites/`). Not merged: the read's own fixes on `geometry-ground` (`4dcee4e`), whose gate by the orchestrator was stopped when the machine ran short of memory. Stopped with a finding: the filled trees' even spacing. Next, once the slot is free: "The Unreal queue" in the lane note, step by step.

**State before the night, 2026-12-08: lane [[gg geometry ground]], the grass step reruns alone and is on main (`332821d`, `PASS gate all (171.1s) - 1145 tests, 4 skipped, lint clean`).** The leaf floor is on a level of its own, `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`, with 92,020 trees: the open 70 tile with the pull by distance (D-072), placed by the grass step from the package's leaf litter cover map, behind switches that are off in the default build. The level is at the defaults. A tweak is one command of about 110 s (the whole build is 407 s): the build with `--steps step_grass` and a `--tuning` name, then a frame. A read back alone passed on a broken level, so the frame is the proof ([[Known]]). The cost with trees on at eye height is inside the 3 ms: no gap on the card above the noise and 1.6 ms on the render thread, from one pair. Not run: a whole build with the grass flush in it, the pull copies by a frame, the check's repeat rules. The package is in `.wt/gg/sites/hocking_hills` and the frames in `.wt/gg/.runs/gg/block3b/frames/`. The branch `geometry-ground` is behind main by this fix. Details: "Block 3, the grass step reruns alone" in the lane note. The lane's earlier parts (the fixture, the colour work, D-071) are in the lane note and the [[Devlog]].

On main now:
- The surface, on by default: blending, anti-tiling, wet and moss, the one-tap parallax ([[gp ground plants]], step 2). Not yet: the grass from the air, the car park edges, lit bare soil, moss.
- The cover maps, and talus, stream stones and litter from two terrain fields.
- Grass through the landscape's grass system, behind `SCATTER_GRASS`, off. The lawn at 15 clumps per m2 reads as a rough meadow.
- Lane [[gg geometry ground]], blocks 1 and 2, on a fixture: a judge that tells geometry from a flat material, and the leaf floor as a 2 m Nanite assembly tile with Preserve Area. Inside the budget of 3 ms (D-066): 130 opaque parts ending over 12 to 20 m, 2.0 ms, the default (D-067). A low tile (65 parts, half the pile) is 1.5 ms and no more open. The colour is not yet. The lawn stays the grass surface alone (D-067). Frames: `.wt/gg/.runs/gg/block2h/a_pull/sheets/leaf_pull/` (the hue pull), `block2g/e_tint/sheets/` (the multiply), `block2g/d_thin/sheets/` (low beside default), `block2g/c_lawn/sheets/` (the lawn). Only block2g's session a shares one exposure across before and after.
- Both calibrations, the albedo with its exposure and the grass layer, are built and off.
- The fixture's checks (D-068), all run live: one tag per cost row, a void row when the post processing state differs, the routes file checked before the editor starts, a write probe for a full drive, a steady colour read, the exposure hold check (it caught an unheld pair live), the median cost floor, and the colour mix measure beside the mean gap.

Next steps:
1. **The owner's look at the level.** Fly `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`. Or open `.wt/gg/.runs/gg/block3b/frames/leaf_eye__fix2.png` (the defaults) beside `leaf_eye__half.png` (half the tile density).
2. **Tuning, after the look,** each a grass step alone and a frame: a longer end cull for the view from above (`LEAF_TILE_END_CULL_SCALE`), the exposure under the canopy. The names are in the lane note's "How to tweak" table.
3. **After the base (D-072):** a pull of one or two free stick scans, on the owner's soft yes. Later, the measures that only verify: whether the lift's gain clips the surface's light pixels (the pale patches under the open tiles), one tile near 90 percent cover (about 20 to 30 parts), costs by the ab proof. Then colour against the aerial ratios, and parallax on bare ground inside 50 m ([[Parallax for the Far Field]]). The owner's later steer, layers that read the site, is near the end of [[gg geometry ground]].

**Frames for the owner (tc, merged on D-057):** fly `/Game/Sites/hocking_hills_crowns/hocking_hills_crowns` beside lane tl's `/Game/Sites/hocking_hills_trees/hocking_hills_trees`. Or open `.runs/tc-level/cmp_forest_above_300m.png` (tl left, tc right), then `.runs/tc-level/frames/`. The crown outlines on the aerial image: `.runs/tc-level/crowns/crowns_dense_canopy_x1.png`.

## Waiting on the owner

0. **The night run of 2026-12-08 (D-073).** Close the editor, so the Unreal queue can run. A word runs the gate on the read's fixes again and merges them. Taken in loop, each one switch from gone: the understory as a trial, and the herb layer's route through the grass system.
0. **The leaf layer (D-069, D-071, D-072).** The pick is made: open 70 with the pull by distance. Two readings wait for a word: the leaf floor's switch stays off in the default build, and the stick scan pull comes after the base. Dead leaf scans: agreed and later, a word starts it. "Merging is fine" is read as the leaf layer going to the site step behind its switch, not as anything on in the default build: a word corrects that. Stick scans: the project holds one, so a pull of one or two free stick or twig scans is asked, yes or later, and taken as later.
0. **Experimental features, where they are on (D-065).** Taken: each sits behind its own switch, on in the lane's levels and off in the default build until the owner's look. A word flips the defaults instead.
0. **Epic's PCG grass recipe on the GPU: now or later.** Taken as later, since a tile needs under one instance per m2.
0. **The sky fill, then the albedo and exposure correction: go or later.** The grass contrast measure found leaf litter and asphalt 4 to 5 times too dark and the exposure 2.5 stops over the sunny 16 value. The cure is built and off, since canopy shade went black with trees in. New on 2026-12-06: the leaf tiles measure 6 to 7 times the forest floor surface's base colour, which points the same way, and so does a measured value: dried oak litter reads 0.154 against the scan's 0.019 and the table's starting 0.09 ([[Leaf Litter Albedo]]). Part G lifted the fixture's surface to the measured 0.154 and its lightness then sits beside the leaves' (D-067: the build's table takes 0.154 at the site step, 0.09 one edit away). Whether the correction goes on in the default build is still the owner's.
0. **Later: some trees still look unnatural** (the owner, 2026-11-30, after flying the trees level: it looks good, revisit later). Which trees is not said yet. Ask when it comes back.
0. **Later ideas the owner raised, none with a go:** Substrate and fog scattering, the grown branches, the whole Quixel library searched by look, video and photos as an input, growth rules per species. They are in [[Later]].
0. **The ground layer, two picks left** ([[Realistic Ground - Approaches]]): picks 1 to 3 are taken (D-053, D-059). The downwash proof stays later (not asked). Who labels the check points is later, so rung V3 waits.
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

The Unreal queue, in order: the site step.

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
