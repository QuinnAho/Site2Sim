---
updated: 2026-11-29
lane: n2
branch: nature-species
worktree: .wt/n2
status: built 2026-11-29, pipeline half, switch off. no Unreal
---
# Lane n2: species follow the landform (rule N2)

**The ask:** the owner wants the trees to follow nature's rules (D-039, D-045). N2 is second in the order the owner took as recommended: N1 and N5, then N2 (D-041). Taken in loop on 2026-11-29 (D-047). The source it lacked is now [[Species by Landform]].

**What it is:** the pipeline half only. A moisture index layer made from the height map, and a second species picker that moves species inside each forest type group to the landform they favour, with each group's species counts kept exactly. Measured data never moves (D-022): only the species column changes. Every species still draws as the oak in Unreal (`process/tree_assets.py:38`), so nothing changes on screen until stand-ins are mapped.

## What exists

- **Picker 1:** `process/species.py`, `class_mix` version 1. `forest_group()` gives each cell its forest type group, `draw()` a seeded species per tree from `tree_tuning.MIX` (parts per thousand, `process/tree_tuning.py:42-57`). Called at `process/trees.py:114`.
- **A derived layer's pattern:** `process/slope.py` (`DerivedRule`, registered in `process/__init__.py:64`).
- **The rule switches:** `process/nature_tuning.py`, one block per rule. n1 and n5 are there, with the `nature` override in `trees.py` (`on = N.NATURE_CLIFFS_ON if nature is None else nature`).
- **Layers:** `height.tif` (1 m), `slope.tif`, `forest_type.tif`, `biome.tif`, `flowlines`.
- **Schemas:** `site.json` 0.9.0 (`package/__init__.py:14`), `build.json` 0.7.0 (`package/unreal.py:20`). The golden fixture is `fixtures/sites/hocking_hills_gorge`, compared by `tests/package/test_golden.py`.
- **Tree checks:** `validate/tree_checks.py`.
- **Dependencies:** numpy, scipy, rasterio, shapely. Nothing hydrological.

## Scope

1. **`process/moisture.py`, a derived layer `moisture`** (the Integrated Moisture Index, 0 to 100, higher is wetter) from `height`. Recipe in [[Species by Landform]], recipe and question 2:
   - resample to `cell_m` (10 m), fill sinks shallower than 2 m (priority flood),
   - hillshade at sun azimuth 22.5 and altitude 45 degrees, scored linearly from 139 (0) to 221 (100),
   - D8 flow accumulation, scored by a log scale and capped at 0.18 square km of upslope area (Peters' 200 cells of 30 m, scaled by area, not by cells),
   - curvature, scored by a logistic decay, its sign settled by the bowl and dome test in the checks,
   - weights 0.50 hillshade, 0.35 flow, 0.15 curvature (no soil layer), then back to the 1 m grid by bilinear.
   Each part a pure function. The layer's manifest entry names its method and that it is derived from `height`.
2. **Flags,** pure and in the same file or a sibling: ridge (low flow accumulation at a high topographic position), gorge (slope and local relief both over limits), stream (distance to `flowlines` under a buffer).
3. **`process/species_landform.py`, picker 2,** `landform_rank` version 1. The quota per species per group is picker 1's own count, so counts are equal by construction. Per group: score each tree as `lambda` times its IMI rank plus `(1 - lambda)` times a seeded random rank, plus a seeded jitter. Species take their quota down that order, sorted by their `optimum_imi`. Hemlock is placed by the gorge flag first and IMI second, sycamore by the stream buffer only, then the rest by rank. Draws come from a new random stream in `tree_tuning.py` (stream 4), so the fill, picker 1 and the placement draw what they always did.
4. **Columns:** `imi` and `species_rule` (`ruled` or `drawn`) in the tree table and the arrow file. The csv for Unreal keeps its columns as they are. Bump `site.json` and `build.json` only if a column or layer forces it, and say so.
5. **Tuning:** an N2 block in `nature_tuning.py` with every number of the note's question 4: `cell_m`, sun, weights, hillshade line, curvature clip, flow cap, class breaks 35 / 50.6 / 70, per species `optimum_imi` and its rule type, `lambda` 0.7, `jitter`, gorge slope and relief, stream buffer, ridge limit. The species optima are placeholders from the class statements (note, question 4, honest gap) and say so in a comment.
6. **The switch:** `NATURE_SPECIES_ON`, default `False`, so a package built today is unchanged. A way to turn it on for one run without editing code, following the existing `nature` override. Say which.
7. **A check, `trees.species`,** in `validate/tree_checks.py` or a sibling file, when the switch was on: the measured columns (position, height, crown) equal a rebuild with the switch off, species counts per group equal, Spearman of IMI against `optimum_imi` per group at or over a floor set from the real-site run, oak share falling from xeric to intermediate to mesic with at least 20 points between xeric and mesic, hemlock on ridge cells at most 5%, sycamore inside the stream buffer at least 90%.

## Checks

- `python tools/gate.py` from the worktree root, bare. Each new test file runs five times before it is called green.
- **Bowl and dome:** a synthetic bowl scores high and a dome low, which also fixes the curvature sign. Hand-worked values for hillshade on a flat plane (180 maps to 50) and on a north and a south 30 degree face.
- **True PASS and true FAIL for `trees.species`:** PASS on the real build. FAIL on three faults: a reversed `optimum_imi` table (Spearman negative), a random redraw (counts move), and one tree nudged 1 m (measured columns differ).
- **On our own data, before building the picker:** the median IMI under each `biome.tif` LANDFIRE type. Dry oak types (7317, 7303) must sit drier than the mesophytic and riparian types (7321, 9224). Peters found that order in 36 states. Report the medians.
- **The real site:** copy the main checkout's `sites/hocking_hills/raw` into the worktree's own `sites/hocking_hills/raw` (195 MB), then `process` with the switch on and `validate` from there. Never write the main checkout's `sites/`. Report species counts per group before and after, oak share per IMI class, hemlock share on ridges, sycamore share in the buffer, Spearman per group, the moisture layer's seconds, and the validate verdict line.
- With the switch off, the golden fixture and the real site's tree table are byte-identical to main's.

## Not in this lane

Any Unreal run, anything in `ue/` or `tools/site2sim-ue/`. The species to asset map (`process/tree_assets.py`) stays all oak. New species mixes in `tree_tuning.MIX`. A soil water layer. N3, N4 and the stand rules S1 to S10.

## Reuse check

Flow accumulation and sink fill are hand-rolled on numpy, D8 and priority flood (Barnes 2014), the textbook algorithms. Iverson's index was built on ARC/INFO's D8 flow accumulation. The libraries that do it (pysheds, richdem, whitebox) each add a heavy dependency or a downloaded binary for about 60 lines. If one is already a transitive dependency, use it and say so.

## Stop clause

Time box 120 minutes. Stop and report if: the LANDFIRE order check comes out reversed (oak types wetter than mesophytic), the moisture layer takes over 60 s on the real site, any measured column changes with the switch on, or the switch off changes any file of the golden fixture.

## Result

Built, switch `NATURE_SPECIES_ON` off by default. Turn it on for one run with `S2S_NATURE_SPECIES=1` in the environment (process builds the `moisture` layer and runs picker 2), or `species_rule=True` on `tree_table`. Validate reads the package, not the environment.

- **Files:** new `process/moisture.py`, `process/species_landform.py`, `tests/package/test_nature_species.py`. Changed `process/__init__.py` (layer registered, built only with the switch on), `nature_tuning.py` (N2 block), `tree_tuning.py` (`STREAM_LANDFORM = 4`), `trees.py`, `package/manifest.py` (the tuning snapshot skips the N2 and stream-4 keys while the switch is off, so site.json stays byte-identical), `validate/tree_checks.py`, `validate/complete_check.py` (the moisture layer is due only when the package says rule n2 ran), `tests/package/test_golden.py` and `test_site_checks.py` (the new check id, no result while the rule is off). No schema bump: the layer and the two parquet columns (`imi`, `species_rule`) exist only with the switch on, the csv is unchanged.
- **Switch off:** the real site's `trees.csv`, `trees.parquet`, `build.json` and `site.json` are byte-identical to a build of main at 49c1094.
- **LANDFIRE order (median index):** 7317 dry oak 19.4, 7303 dry-mesic oak 33.9, 7321 mesophytic 35.1, 9224 riparian 37.5. Oak types are drier, as Peters found. The gap 7303 to 7321 is small (1.2).
- **Species counts per group before and after:** equal in every group (100, 160, 400, 500, 700, 800). 32,739 of 47,497 trees changed species ("ruled").
- **Oak share of oak-group trees, xeric / intermediate / mesic:** 71 / 13 / 1 percent at the builder's `N2_LAMBDA` 0.7, much steeper than the field's 87 / 71 / 51 percent of basal area. Retuned by the orchestrator, below.
- **Hemlock on ridges:** 0.0 percent (565 trees). A first run with hemlock by gorge flag and index alone gave 18.6 percent, so hemlock now also avoids the ridge flag (ridge set to 3 cells and 6 m over its surroundings, about 17 percent of trees). **Sycamore in the buffer:** 100 percent, but only 15 trees (the site has little riparian group).
- **Spearman per group at 0.7:** 100 0.67, 160 0.64, 400 0.85, 500 0.87, 700 0.73, 800 0.85.
- **Layer time:** the moisture analysis takes 0.6 to 1.5 s on the 2017 x 2017 site (under the 60 s stop). Process total 62 to 65 s with the layer on, 53 s off.
- **Check `trees.species`** is stage `measured`, not gating: a gating check needs a fault on the golden package, which is built with the rule off. Promote it when a golden build with the switch on exists. One true PASS on the real build, and in `tests/package/test_nature_species.py` three true FAILs: reversed optimum table (rank agreement negative), random redraw (counts move), one tree nudged 1 m (measured columns differ).
- **Validate on the real site, switch on:** PASS, 42 checks, 38 passed, the four others the registration checks that were already weak.
- **Honest gaps:** species optima are placeholders. Every species still draws as the oak in Unreal. The edge of the flow grid is a rim (an edge cell drains in only).

### Orchestrator's retune, 2026-11-29

- **Why:** the group mixes hold far less oak than Iverson's plots, so the field's absolute shares cannot match. Their shape can. Divided by its mean, the field reads 1.25 / 1.02 / 0.73 and a xeric to mesic ratio of 1.71.
- **The sweep** (the validator's own rebuild and measure on the real site, 4 s a run): lambda 0.7 gives 2.52 / 0.45 / 0.03, 0.4 gives 1.52 / 0.94 / 0.54, **0.3 gives 1.30 / 0.96 / 0.74 and a ratio of 1.77** (oak 49.6 / 36.6 / 28.1 percent, a 21.5 point gap), 0.25 gives 1.23 / 0.97 / 0.81 with a 16 point gap, 0.15 is nearly flat.
- **Set:** `N2_LAMBDA` 0.3, and `N2_SPEARMAN_FLOOR` 0.2 (lowest group at 0.3 is 800 at 0.26). The picker test now holds the floor from the tuning instead of a fixed 0.6, with the expected value worked by hand in its comment. A reversed optimum table still goes negative, so that fault still fails.
- **Rerun on the real site, switch on:** `ok trees.species [measured]: 0.2638 rho`, oak share 0.4963 / 0.3658 / 0.2809, hemlock on ridge 0.0. `PASS validate hocking_hills - 42 checks, 38 passed` (the same four weak registration checks as main). Process 70 s. The new test file 5 of 5.
- **Not verified:** stems against basal area. The field shares are basal area, ours are stems, and oaks are bigger on dry ground, so the true stem curve may be flatter still. The species optima are still placeholders.

