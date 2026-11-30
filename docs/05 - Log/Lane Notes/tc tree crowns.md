---
updated: 2026-11-30
lane: tc
branch: tree-crowns
worktree: .wt/tc
status: lane note written 2026-11-30, go given (D-056)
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
