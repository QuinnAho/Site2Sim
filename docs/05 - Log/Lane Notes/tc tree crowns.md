---
updated: 2026-11-30
lane: tc
branch: tree-crowns
worktree: .wt/tc
status: merged 2026-11-30 (c5bb212), level built, checked and framed by the orchestrator. Frames to the owner
---
# Lane tc: one tree per crown

**The ask:** D-056. Tree density and scale come from what the canopy map shows: one tree per crown, each with its measured height and crown width. Trees under the canopy are a later layer.

## What exists

Read and measured on 2026-11-30.

- **The tree table** (`process/trees.py:96` `tree_table`): detected tops as local maxima of the canopy smoothed by 1 cell, the window radius 0.1 times height clipped 2 to 5 m, at least 3 m tall (`tree_tops.py`). Then a blue-noise fill inside canopy cells, 4 m apart, to a target of 130 trees per hectare per forest group (`tree_fill.py`, `tree_tuning.TARGET_PER_HA`, an unsourced number). Crown radius is a rule: 0.2 times height, capped at 0.6 times the distance to the nearest tree, clipped 1 to 8 m (`tree_tops.crowns`).
- **Measured on the real site's table:** 15,963 detected trees (43.4 per ha) and 31,558 filled (85.7 per ha). Their crowns cover 25% and 25% of the 368 ha of canopy, **51% together**. At the detected mean crown radius of 4.22 m, a closed canopy needs about 179 crowns per hectare.
- **Checks tied to the fill:** `trees.density` (`validate/tree_checks.py:137`) and the fault `filled_trees_dropped` (`validate/faults.py:606`).
- **Tools on hand:** scipy has `ndimage.watershed_ift`. scikit-image is not installed. The canopy map is Meta's 1 m canopy height model, a model's estimate that reads tall canopy short ([[Known]], x7 on the [[Board]]).
- **Lane tl** (merged) picks a variant by height and by how its width over height fits the tree's crown width over height (`form_sigma`).

## Scope

1. **A crown module,** one file in the trees slot (`process/tree_crowns.py`): marker-controlled watershed on the canopy, markers at the detected tops, inside the mask of canopy cells at least `MIN_TREE_M`. Reuse check: scipy's `watershed_ift` against scikit-image's `watershed` on a fixture. Take scipy's if it is as good, since it adds no dependency, and say why either way.
2. **Missed tops:** a segment too wide for its height (crown width over height above a tuning value, start 0.6, from the widest real oaks in [[Oak Crown Reference]] and the beech measured in [[tl trees by location]]) gets split: new tops at local maxima with a smaller window inside it, then the watershed again. A canopy patch with no marker gets one at its highest cell.
3. **Each tree** gets height from the canopy at its top and crown radius `sqrt(area / pi)` from its own segment. The old crown rule and the 130 fill stay as the other module behind a switch, so the old table comes back with one setting.
4. **Checks:** a crown cover check (the segments' union covers at least 95% of canopy cells by construction, and the table's crown discs cover a share that is reported), crown width over height inside a band per tree, the count per hectare reported. `trees.density` and its fault follow the module in use.
5. **Measured on the real site:** trees per hectare, crown cover, crown radius and width over height p10, p50, p90, how many segments were split, the species and variant tables as lane tl gave them, scale p10 to max.
6. **The level:** as lane tl, into its own folder `/Game/Sites/hocking_hills_crowns/hocking_hills_crowns`, check with the repeat rule, frames from `poses/hocking_hills_trees.json`, video memory sampled, stop over 7.8 GB. It may merge on a green gate and the orchestrator's look at the frames, and the frames go to the owner after (D-057).

## Step 7, the count from the aerial image (go given, D-057)

An independent crown count from NAIP checks step 1. First a short comparison, written here with links: DeepForest (MIT, trained on aerial RGB of US forests) against the other open tree crown detectors (detectree2 and any newer one found), on licence, input bands and resolution, accuracy reported on broadleaf forest, install size and CPU-only speed. Then install the pick into the repo's environment as its own dependency group, kept out of the default path and out of the gate's needs. Run it on a few 200 m tiles of the site, and compare its count and crown sizes with the segments.

## Later

The layer under the canopy (378 trees per ha in Ohio field data, mostly sub-canopy), sized from inventory data: research on FIA and TreeMap runs beside this lane. Lidar canopy heights against Meta's (x7).

## Result, steps 1 to 5 (2026-11-30)

**Built.** `process/tree_crowns.py` is the crown module in the trees slot, numbers in `process/crown_tuning.py`, each marked a starting value. The switch is `crown_tuning.CROWNS_ON` (on), and `tree_table(..., crowns=False)` gives the tops plus the fill. Recipe as research section 5, with three changes found on the way:

- **Smoothing sigma 1.0, not 1.5.** At 1.5 the top of a lower crown beside a taller one was lost (a test caught it). 1.0 is today's value.
- **Leftover canopy.** After the cap, the leftover is one web between crowns, not a patch per gap, so "one tree per patch at its highest cell" gave 1 tree per round. A leftover tree is now a cell that is the highest leftover cell within its own crown cap, 16 rounds. A leftover tree whose crown comes out under 0.4 of its cap is dropped, and a cell cut for being low (under 0.45 of its tree) seeds no tree, since it is that crown's own edge.
- **Cover floor 0.90, not 95%.** The cap's low cut and the dropped slivers leave about 5% of canopy cells bare. 16 rounds gave 94.6%, 32 gave 94.7%. The check `trees.crowns` holds 0.90 as a floor that catches a broken step.

**Reuse check.** On a 240 x 240 grid of 220 made-up crowns with known truth, same markers: scikit-image `watershed` put 96.5% of canopy cells in their own crown, scipy `watershed_ift` 66.3% with one segment taking 25% of the canopy. scikit-image 0.26.0 is added as a dependency.

**Checks.** `trees.crowns` (gating): segments rebuilt from the package cover the floor, every radius inside min(0.25 h, 8 m), width over height in 0.02 to 0.5, and the discs' cover reported. `trees.density` and `trees.filled_clear` follow the module (crown count within 5%, no leftover tree on a ribbon, water or building). Fault `crown_radius_doubled` added, `filled_trees_dropped` and `filled_trees_on_road` work on a crown table too.

**Old side.** With the switch off, the real site's table is byte-equal to the package main built (47,520 rows, csv sha256 5c1a5018), and the golden gorge's to main's csv (202 rows, e33a8899, a test).

**Real site** (re-processed on main 08842dd plus this lane, `PASS validate hocking_hills - 48 checks, 43 passed`):

| | before (tops + fill) | after (crowns) |
|---|---|---|
| trees | 47,520 | 93,128 |
| per ha of canopy | 43.4 detected + 85.7 filled = 129.0 | 252.9 (15,620 canopy tops, 77,508 leftover) |
| crown discs' cover of canopy cells | 46.9% by a raster of the discs (51% in the note above, summed) | 75.1% |
| segments' cover | none | 94.4% |
| crown radius p10 / p50 / p90 | 2.35 / 3.32 / 4.69 m | 1.78 / 2.99 / 5.05 m |
| width over height p10 / p50 / p90 | 0.25 / 0.39 / 0.40 | 0.23 / 0.31 / 0.46 |
| scale p10 / p50 / p90 / max | 0.84 / 1.03 / 1.20 / 1.53 | 0.84 / 1.02 / 1.20 / 1.51 |

**Fix, leftover trees are filled (verifier find).** The 77,508 leftover-round trees were marked detected, so the cliff rules never dropped them and 467 trunks stood on faces over 60 degrees (main 36). They are now origin `filled`, the top finder's and split tops stay `detected`, and the cliff rules treat them as the old fill.
**Real site after the fix.** 92,020 trees (15,620 detected, 76,400 filled), 249.9 per ha, crown discs cover 74.6% and segments 94.4%. Cliff rules 888 moved, 25 unmoved, 1,108 dropped, and 20 trunks stand on slope over 60 degrees (25 over 45). `PASS validate hocking_hills`.
**Checks that followed.** `trees.density` is still the crown count within 5% with the drops added back. `trees.seeded` no longer asks the leftover trees to move with the seed. Fault `filled_trees_dropped` halves the table when dropping the filled alone would hide inside the density tolerance.

Steps: 15,963 tops, 494 merged by the saddle rule, 10,624 segments too wide, 137 split into 151 more tops, 77,508 leftover trees, 17,698 leftover slivers dropped. Species: oak 39.7%, hickory 17.5%, maple 15.3%, beech 9.9%, tulip poplar 9.0%, pine 7.0%, hemlock 1.4%, ash and elm 0.1%, sycamore 0.1%. All 24 variants in use, the top five english_oak_a 22.5%, grown_oak_v6 11.8%, s7b 11.0%, v5 9.7%, s8b 5.8%.

**Cap.** No table radius passes its cap, and no segment cell lies past the cap distance from its top. On a 1 m grid the cells inside a radius add up to a bit more than pi r^2, so 2,466 segments have sqrt(area / pi) over the cap by up to 0.34 m before the radius is clipped to it.

**Watch.** 93,128 trees is twice the 47,870 that lane 2e built at a 4.6 GB peak. Step 6 needs the 7.8 GB stop.

**Golden fixture.** `expected/layers/trees.parquet`, `unreal/trees.csv`, `unreal/build.json` and `site.json` were made again. Nothing else in it changed.

**Outside the lane.** `tests/package/test_tree_mix.py` popped `form_sigma` from the cached default rules, which leaked into later tests. It now pops from a copy. Its pack-only test runs with the crown module off, as main's table did.

## Result, step 7, the image count (2026-11-30)

**Install.** DeepForest 2.1.0 with torch 2.15.0+cpu, in the `uv` group `crowns` (`uv sync --group crowns`), out of the default path: a plain `uv sync` drops it and the gate passes without it. The environment grew to 1.7 GB. Weights and caches go to `cache/` in the repo. The comparison against the other detectors is [[Tree Crown Detectors]], so it is not repeated here.

**Run.** `uv run --group crowns python -m site2sim.checks.crown_count ../sites/hocking_hills ../.runs/tc`, 13.4 min on CPU. Four 200 m tiles picked from the canopy, slope and height layers, the raw 0.3 m NAIP warped onto the site grid, DeepForest's default model at the native 0.3 m and at a 3x upsample. Overlays in `.runs/tc/crowns_<tile>_x1.png` and `_x3.png`: segment outlines yellow, DeepForest boxes magenta.

| tile (site grid m, west south east north) | cover, slope, canopy | segments, median diameter | DeepForest x1 | DeepForest x3 |
|---|---|---|---|---|
| gorge slope (-608.5, -191.5, -408.5, 8.5) | 0.95, 24.7 deg, 19.7 m | 912, 5.9 m | 153, 10.2 m | 1,441, 2.4 m |
| ridge (791.5, 8.5, 991.5, 208.5) | 1.00, 8.6 deg, 21.5 m | 900, 6.5 m | 87, 8.7 m | 1,903, 2.4 m |
| mixed edge (-8.5, 808.5, 191.5, 1008.5) | 0.51, 8.7 deg, 17.1 m | 646, 5.0 m | 114, 9.3 m | 927, 2.4 m |
| dense canopy (591.5, 8.5, 791.5, 208.5) | 1.00, 9.6 deg, 24.3 m | 664, 7.8 m | 48, 8.3 m | 1,897, 2.4 m |

**Read.** Uncalibrated, with no hand count. At 0.3 m DeepForest finds 5 to 14 times fewer crowns than the segments, with boxes about 1.5 times wider, and covers only part of each tile. At 3x it boxes branch texture, 2.4 m boxes everywhere. Neither is a usable count here, as the research expected for a model trained near 10 cm. The segment outlines sit on the crowns seen in the image in the x1 overlays, which is the one useful thing this shows. A hand count of 30 crowns, or a finer image, is still the way to calibrate (research option 3 or 4).

**Step 6** did not run in the builder's session: an Unreal editor was open on the dev PC.

## Result, step 6 and the fixes (2026-11-30, the orchestrator)

- **A verifier with held-back checks** (sonnet, medium) found the leftover-round trees all marked `detected`, so the cliff rule never dropped them: 467 trunks on faces over 60 degrees against main's 36. Fixed in `3e21c54`: those trees are `filled` now. Real site: 92,020 trees (15,620 detected, 76,400 filled), 249.9 per ha of canopy, crown discs 74.6%. Cliff rules: 888 moved, 25 unmoved, 1,108 dropped. Trunks over 60 degrees: 20. The verifier's other checks passed: heights equal the raw canopy at the top, no two tops under 2 m, every crown inside the cap, two runs byte-identical, the switch off gives main's table byte for byte, 97.5% of 40 held-back synthetic crowns found.
- **The first level build** failed the scatter count: the forest floor copies a cluster onto every tree, so its plants doubled with the trees (lady fern 7,432 against a budget of 2,759). Fixed in `de70aee`: each class's cluster is sized from its budget over the trees in the patch, on a seeded subset of trees when the share is fractional.
- **The level,** from an integration branch in the main checkout, since the fix is plugin code: `/Game/Sites/hocking_hills_crowns/hocking_hills_crowns`. `PASS s2sue build (155.0s)`, rebuild `PASS s2sue build (149.3s)`, `PASS s2sue check (84.5s) - PASS trees: 92020 instances in 24 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 13620 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok, PASS full weights ...`. `PASS s2sue frames (128.6s)`, 7 frames in `.runs/tc-level/frames/`. Video memory peak 5,939 MiB in build and check, 7,263 MiB in frames (lane tl: 6,208), with about 1,840 MiB held by other apps before the run.
- **The look:** from 120 m and 300 m the forest is a closed canopy, as in the aerial image, where lane tl showed bare ground between trees (side by side in `.runs/tc-level/cmp_*.png`). Under the canopy at eye level it is dark: right for a closed summer forest, made darker by the fixed exposure for open sun. Verdict: works.
- **Gate on the merge:** `PASS gate all (112.5s) - 718 tests, 3 skipped, lint clean`.
- **Known limits:** a crown wider than 0.25 of its height is cut by the cap and its leftover filled by more trees, so a very wide crown becomes several (the verifier's synthetic set gave 79 trees for 40 crowns, every crown found). 233 detected tops stand on roads, gravel or buildings, as on main before this lane (236).
