---
updated: 2026-11-30
lane: tm
branch: tree-mix
worktree: .wt/tm
status: merged 2026-11-30 on the owner's word (D-054), bbe6ca2. Unreal half not run, paused on the owner's word
---
# Lane tm: the tree mix

**The ask:** D-051. The site build uses the four pack oaks and the eight grown oaks together, under a control: weights per source and by height, set per site, with pack only, grown only, or a mix. The default is a mix. Each tree takes an asset close to its own height, so its scale stays small (D-022).

## What exists

Read on 2026-11-30, nothing run for this lane yet.

- **The asset table** is Python: `process/tree_assets.py` (`ASSETS`, one pack, four variants A to D at 17.79, 15.01, 13.09, 8.45 m, and `SPECIES_ASSET`, every species to the oak).
- **The pick** is `process/tree_place.py:33` `choose_variant`: the variants whose scale is inside `tree_tuning.SCALE_MIN` 0.75 to `SCALE_MAX` 1.6 are the candidates, one is drawn by `u` from `draws(seed, n)` column 0 as `min(floor(u * count), count - 1)`, and with none, the nearest by `|log(scale)|`. Scale is height over bounds height, never clamped.
- **Readers of the table:** `process/trees.py:224` (build.json `trees.assets`), `package/manifest.py:209` (site.json `tree_assets`), `validate/tree_place_checks.py:29-43`, tests in `tests/package/test_tree_place.py`, and `tools/ue-kit/probes/make_trees_fixture.py:31`.
- **The rule file** of lane r1, `pipeline/src/site2sim/rules/land_use.json`, already holds the layer-to-asset tables for the ground and the scatter. A request names its own copy with `rules`, and the package keeps a copy as `land_use_rules.json`, so validate judges by the rules it was built with (schema 0.9.0).
- **The Unreal step** `step_trees.py` reads only build.json's `trees.assets` (variant, path, bounds height), checks each variant's bounds height in the engine first, and fails naming the path when one is missing. It needs no change for new assets.
- **The grown oaks** (lane v1, parts 3b to 4b, every one passes lane tf's judge), bounds heights with foliage as measured in `.wt/v1`:

| Case | Path in the project | Height m |
|---|---|---|
| V1 | `/Game/Sites/_grown/set2/V1` | 11.91 |
| V2 | `/Game/Sites/_grown/set2/V2` | 13.92 |
| S3 | `/Game/Sites/_grown/set3/S3` | 16.22 |
| S4 | `/Game/Sites/_grown/set3/S4` | 17.55 |
| V5 | `/Game/Sites/_grown/set2/V5` | 19.56 |
| V6 | `/Game/Sites/_grown/set2/V6` | 21.59 |
| S7b | `/Game/Sites/_grown/set3/S7b` | 24.82 |
| S8b | `/Game/Sites/_grown/set3/S8b` | 27.75 |

They exist only in `.wt/v1/ue/Content/Sites/_grown/` today, ignored by git.

## The call this lane makes

D-051 read "the asset whose height is closest". Nearest alone would put every tree from about 23 to 26 m on S7b, the repeat the owner flagged on the first trees (D-029). So the lane keeps the draw and tightens it: a tree draws among the assets whose scale is inside 0.8 to 1.25, shared by source weight, and only a tree with no candidate takes the nearest. With pack and grown at 1 to 1, a 15 m tree draws from both, and a 24 m tree only from the grown set, since the tallest pack oak would need times 1.35. Taken by the orchestrator, for the owner to overrule.

## Scope, the pipeline half

1. **A `trees` section in the rule file:** `assets` (today's pack row, and a `grown_oak` row for the eight above, with their full paths), `species` (each species to a list of asset rows, today all nine to both), `scale_band` `[0.8, 1.25]`, and `mix`: a list of `{below_m, weights}` rows, the last with `below_m` null, weights keyed by asset row. Default one row, `english_oak` 1, `grown_oak` 1. A rule file with no `trees` section takes the default file's.
2. **The grown row's record:** source "grown with PVE from the Megaplants English Oak pack's graph, `tools/site2sim-ue/v1`", the pack's listing, license and published date, date 2026-11-29.
3. **The pick:** for each tree, the candidates are the variants of its species' rows with a weight above 0 at its height and a scale inside the band. Each row with a candidate gets its weight's share, split evenly over its candidates, in table order, and `u` picks by the running sum. When only one row has candidates the pick is today's formula exactly. No candidate: the nearest by `|log(scale)|` among the rows with a weight above 0. Same `u`, no new random stream.
4. **build.json lists only the rows with a weight above 0,** so a pack-only file gives today's `trees.assets`.
5. **Checks** read the package's own rules. A bad mix fails at load with the file and key named: an unknown row, a negative weight, a mix row with every weight 0, `below_m` not rising, a band with min over max.
6. One schema bump at most, for the rule file's new section.

## The proof

- **Pack only is today, byte for byte.** A rule file with `english_oak` 1, `grown_oak` 0 and the band 0.75 to 1.6 gives `unreal/trees.csv` and `unreal/build.json` equal by sha256 to main's on the real site (main's today: `trees.csv` `4351f524ffbf`, `build.json` `c7c112bc5920`) and on the golden fixture.
- **The default mix, measured on the real site:** trees per variant, the share that fell back to the nearest, scale p10, p50, p90 and max, against pack only.
- **A true fail:** a mix that names an unknown row fails with that key named.
- `python tools/gate.py` bare, PASS line and exit 0. New tests five runs green.

## Scope, the Unreal half (the orchestrator, one Unreal process)

1. Copy the eight trees and their `_Skeleton` files from `.wt/v1/ue/Content/Sites/_grown/set2` and `set3` into the owner's `ue/Content/Sites/_grown/` at the same paths. A package names its own path inside the file, so the path cannot change in a plain copy. Cheaper and safer than eight PVE exports in the owner's project, which risk the pack ([[Known]]). Regrowing with the committed v1 script stays the route on any other machine.
2. Build the site level from the branch's package into a second level, `/Game/Sites/hocking_hills/hocking_hills_mix`, so the base level stays to compare. `step_trees`' bounds check is the proof that each asset loads at its height.
3. `s2sue check`, then frames from `poses/hocking_hills_trees.json`. Video memory by `nvidia-smi` once a second, stop over 7.8 GB.
4. Frames to the owner before the default merges.

## Not in this lane

Trees shaped from imagery per site (a later lane, D-051). n1's Unreal half. New species assets. A partial rule file that overrides only the trees.

## Result, the pipeline half

Built 2026-11-30 in `.wt/tm` by an engineer agent on opus, high, and checked by the orchestrator.

- `c23782c`: `PASS gate all (100.6s) - 654 tests, 11 skipped, lint clean`, rerun by the orchestrator on the committed head. `test_tree_mix.py` 21 tests, five runs green by the builder.
- **Pack only is today.** With a pack-only rule file as the default, `trees.csv` `4351f524ffbf` and `build.json` `c7c112bc5920`, equal to main's. Through a request's `rules` key, `trees.csv` is equal and `build.json` differs only in `request_sha256`, as the key is part of the request by design. The golden fixture keeps today's outputs in `pack_only/`.
- **The default mix on the real site**, processed and validated again by the orchestrator: `PASS validate hocking_hills - 42 checks, 37 passed`, 47,521 trees (47,497 pack only, since the cliff rules read the scale), 12 variants.

| Variant | Trees | Variant | Trees |
|---|---|---|---|
| oak A | 12,082 | grown V1 | 918 |
| oak B | 3,076 | grown V2 | 1,352 |
| oak C | 1,560 | grown S3 | 2,636 |
| oak D | 1,729 | grown S4 | 3,457 |
| | | grown V5 | 5,483 |
| | | grown V6 | 6,143 |
| | | grown S7b | 5,434 |
| | | grown S8b | 3,651 |

| | Nearest fallback | Scale p10 | p50 | p90 | max |
|---|---|---|---|---|---|
| Default mix | 1.69% | 0.854 | 1.061 | 1.214 | 1.250 |
| Pack only | 2.15% | 0.956 | 1.293 | 1.531 | 1.850 |

- **A bad mix fails by name:** a ghost row fails naming `trees.mix.0.weights.ghost_oak`.
- **An old package fails two checks under this code:** a copy of main's package gave `trees.seeded` (the rules give 47,521, the table has 47,497) and `unreal.trees` (the grown variants in the table, not in build.json). Processing again clears both. Goes in [[Known]] at merge.

## Where the Unreal half stopped

- The eight grown oaks and their skeletons (16 files) are copied from `.wt/v1` into the owner's `ue/Content/Sites/_grown/set2` and `set3`, ignored by git. Nothing has loaded them yet. Deleting the folder undoes it.
- A second level must sit in its own folder, since a step's assets go beside its level (`common.Context.folder`): `/Game/Sites/hocking_hills_mix/hocking_hills_mix`, not beside the base level.
- Not run: the mix level, its check and frames. The owner said no more Unreal for now (2026-11-30).

## Merged

On the owner's word, 2026-11-30 (D-054). Main after the merge at `bbe6ca2`: `PASS gate all (91.7s) - 662 tests, 3 skipped, lint clean`. Main's package processed again with the mix: `PASS validate hocking_hills - 42 checks, 37 passed`, `trees.csv` `6fb93b0140a8`, equal to the branch's. Not seen: any grown oak in a site level.
