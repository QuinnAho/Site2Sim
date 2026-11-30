---
updated: 2026-11-30
lane: tl
branch: tree-location
worktree: .wt/tl
status: lane note written 2026-11-30, go given (D-055)
---
# Lane tl: the tree mix follows the location

**The ask:** D-055. The tree mix is inferred from the location. A: each tree takes the asset whose form fits its own height and crown width. B: each tree takes an asset of its own species, where an honest stand-in exists. C, growing trees to fit the site, is a later lane.

## What exists

Read on 2026-11-30.

- **Lane tm is on main** ([[tm tree mix]]). The rule file's `trees` section holds asset rows, `species` (each species to a list of rows), `scale_band` 0.8 to 1.25 and `mix` (weights per row by height). The pick is `process/tree_place.py` `choose_variant`: candidates in the band, each row's weight split evenly over its candidates, the draw `u` from `draws(seed, n)` column 0, the nearest by `|log(scale)|` when none.
- **Each tree carries** (`unreal/trees.csv`): height (the canopy model's, for 15,963 detected trees), crown radius from a rule (`tree_tops.crowns`: 0.2 times height, capped at 0.6 times the distance to the nearest tree, clipped 1 to 8 m), and a species from the forest type map: oak 19,289, hickory 8,291, maple 7,117, beech 4,662, tulip poplar 4,286, pine 3,268, hemlock 565, ash and elm 28, sycamore 15. Crown width over height runs 0.29 to 0.40 on detected trees (p10 to p90), and 0.40 is the rule's cap.
- **Stand-ins** ([[Species by Landform]], section 5, judged by form): maple to Norway maple (good), beech to European beech (good), pine to Baltic pine (fair to good). Hickory, tulip poplar, hemlock, ash, elm and sycamore have none, so they stay oaks, and the note says so.
- **Installed** in the owner's project, Megaplants with skeletons, the oak pack's route: `/Game/Megaplant_Library/Tree_European_Beech/Tree_European_Beech_01/Tree_European_Beech_01_A` to `_D`, `Tree_Norway_Maple/Tree_Norway_Maple_Forest_01/Tree_Norway_Maple_Forest_01_A` to `_D`, `Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_A` to `_D`. Bone tops from [[Quixel Tree Library]]: maple up to 13.8 m with its saplings, beech up to 23.8, pine up to 28.7. Bounds with foliage are not measured.
- **Widths:** the grown oaks' bounds widths are in [[v1 pve variety]] (S3 6.71, S4 7.27, S7b 9.60, S8b 9.35 m, and bounds W/H times height for V1, V2, V5, V6). The pack oaks' widths are not measured.
- **The grown oaks** were copied into the owner's project and have not been loaded there yet.

## Scope

**Step 1, measure (Unreal, one session).** Load the 24 variants (oak A to D, the eight grown oaks, beech, maple and pine A to D) and read each one's bounds with foliage the way `step_trees.measured_bounds_m` does: height `box_extent.z * 2`, width the mean of `box_extent.x * 2` and `box_extent.y * 2`, in metres. Through `uekit.py run`, a script in `tools/site2sim-ue/`. Time one load before the loop, since a first load builds Nanite data (60 s to 12 minutes per tree, [[Known]]). Pass: every grown oak loads, and its height is within 1% of the table's.

**Step 2, the pipeline.**
1. Each variant row gains `width_m`. The new rows `european_beech`, `norway_maple`, `baltic_pine`, with source, listing, license and dates from their Fab listings, and heights and widths from step 1.
2. **Species in preference groups (B):** a species maps to a list of groups, tried in order. `maple: [[norway_maple], [english_oak, grown_oak]]`. A tree draws from the first group with a candidate in the band. With none in any group, the nearest by scale across all its groups, so size wins over species (D-022). The old plain list stays valid as one group.
3. **Form (A):** inside the chosen group, each candidate's share is multiplied by `exp(-(ln(r_v / r_t) / form_sigma)^2)`, where `r_v` is the variant's width over height and `r_t` the tree's crown width over height. `form_sigma` 0.25 in the rule file. With no `form_sigma`, no form term, so a pack-only file still gives the old build byte for byte.
4. **Measured on the real site:** trees per variant, per species the share drawn as its own stand-in and the share that fell back to oak, the nearest fallback share, scale p10, p50, p90 and max, and how variant shape follows tree shape (mean `r_v` per decile of `r_t`).

**Step 3, the level (Unreal).** Build the site from the branch's package into its own folder, `/Game/Sites/hocking_hills_trees/hocking_hills_trees`, so main's level stays to compare. Then `s2sue check` with a rebuild for the repeat rule, and frames from `poses/hocking_hills_trees.json`. Video memory once a second, stop over 7.8 GB. Frames go to the owner before the merge.

## Checks

- `python tools/gate.py` bare from `.wt/tl`, PASS line and exit 0. New tests five runs green.
- The pack-only fixture still equal to `fixtures/sites/hocking_hills_gorge/pack_only/`.
- Real site `validate` PASS.

## Later: C, growing trees to fit the site

Noted, not in this lane (D-055). Grow new variants so the set covers the site's own heights and widths, with lane v1's script and lane tf's judge. The first need is likely tall maples: the Norway maple tops out near 14 m and the site's maples run to 26 m, so most of them fall back to oak in this lane. Later still, shape trees from the imagery (D-051). The settings-fit idea on the [[Board]] is the same lane.

## Not in this lane

Measuring real crown widths from the canopy map (the crown width stays the rule's). Turning rule n2 on. Hemlock, hickory, tulip poplar and sycamore assets.
