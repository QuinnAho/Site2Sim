---
updated: 2026-11-30
lane: tl
branch: tree-location
worktree: .wt/tl
status: built 2026-11-30, steps 1 to 3 done, frames to the owner before the merge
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

## Result

Built 2026-11-30 in `.wt/tl` by an engineer agent, branch `tree-location`.

**Step 1, measured.** `tools/site2sim-ue/tl_measure.py` through `uekit.py run`, nothing saved. The first load (beech A) took 1.2 s, all 24 took 16 s, video memory stayed at 905 MiB. Every grown oak is within 0.03% of the table's height. Height / width with foliage, metres:

| Variant | A | B | C | D |
|---|---|---|---|---|
| pack oak | 17.79 / 4.23 | 15.01 / 5.43 | 13.09 / 6.09 | 8.45 / 3.21 |
| beech | 26.22 / 13.35 | 20.76 / 11.62 | 7.94 / 4.68 | 5.76 / 3.29 |
| maple | 12.91 / 7.06 | 15.30 / 6.71 | 6.16 / 3.41 | 2.58 / 1.56 |
| pine | 27.26 / 10.32 | 29.96 / 9.28 | 14.61 / 5.24 | 12.00 / 4.28 |

Grown oaks: V1 11.91 / 5.49, V2 13.92 / 4.74, S3 16.22 / 6.71, S4 17.55 / 7.27, V5 19.56 / 7.23, V6 21.59 / 7.19, S7b 24.82 / 9.60, S8b 27.75 / 9.35. The beech and maple run wider (0.44 to 0.61 width over height) than any crown the rule gives (0.40 at most).

**Step 2, the pipeline.** Preference groups and the form term as scoped, `form_sigma` 0.25. The pack-only fixture is still equal, and the golden fixture's expected trees, build and site.json were made again. `PASS gate all (85.3s) - 664 tests, 13 skipped, lint clean`. `test_tree_location.py` 12 tests, five runs green. Real site: `PASS validate hocking_hills - 42 checks, 37 passed`, 47,520 trees on 24 variants.

| Species | Trees | Own stand-in | Oak | Nearest |
|---|---|---|---|---|
| oak | 19,289 | | 100% | 1.6% |
| hickory | 8,291 | | 100% | 1.6% |
| maple | 7,116 | 38.1% | 61.9% | 0.7% |
| beech | 4,663 | 84.0% | 16.0% | 0.7% |
| tulip poplar | 4,285 | | 100% | 2.0% |
| pine | 3,268 | 64.7% | 35.3% | 1.5% |
| hemlock, ash and elm, sycamore | 608 | | 100% | 3.6% |

| | Nearest fallback | Scale p10 | p50 | p90 | max |
|---|---|---|---|---|---|
| tl | 1.43% | 0.839 | 1.028 | 1.204 | 1.532 |
| main (tm) | 1.69% | 0.854 | 1.061 | 1.214 | 1.250 |

Trees per variant: pack oak A 6,020, B 2,886, C 1,056, D 1,400. Grown V1 664, V2 1,169, S3 2,366, S4 3,189, V5 5,483, V6 6,327, S7b 5,093, S8b 3,124. Beech A 1,577, B 2,142, C 103, D 95. Maple A 270, B 2,291, C 117, D 35. Pine A 956, B 264, C 708, D 185.

The max scale 1.53 is 25 maples near 4 m that take maple D (2.58 m): no variant of maple or oak is in the band there, and maple D is the nearest by size.

**Shape follows the tree.** Mean variant width over height per decile of the tree's crown width over height (0.215 up to 0.410): tl 0.313, 0.320, 0.350, 0.377, 0.391, 0.407, 0.398, 0.390, 0.390, 0.411. Main 0.329 to 0.369 with no trend. Correlation 0.40 against 0.13, mean |ln(r_v / r_t)| 0.167 against 0.223. The top half of the deciles sit at the rule's cap of 0.40, so they cannot spread further.

**Step 3, the level.** From the main checkout, into `/Game/Sites/hocking_hills_trees/hocking_hills_trees`. Build 152 s, rebuild 147 s. `PASS s2sue check (78.7s) - PASS trees: 47520 instances in 24 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: ... repeat ok, PASS full weights ...`. Frames 124 s, 7 frames, first try. Video memory peak 5,088 MiB in the build, 6,208 MiB in frames.

**The look (agent's read, for the owner to judge).** At eye level pale smooth beech trunks now stand among the darker oak ones, so the forest reads less like one tree. From above the crowns vary in tone and shape, with a narrow pine crown among the broadleaves on the car-park island.

Not verified: the owner has not seen the frames. Crown widths are still the rule's, not measured (out of scope), so the form term only works below the 0.40 cap.
