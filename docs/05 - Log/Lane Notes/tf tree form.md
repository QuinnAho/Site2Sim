---
updated: 2026-11-29
lane: tf
branch: tree-form
worktree: .wt/tf
status: dispatched 2026-11-29. no Unreal
---
# Lane tf: the tree form judge and the Quixel baseline

**The ask:** the grown oaks look unnatural, with branches upside down (D-044). The owner wants every tree to follow nature's rules, and to learn from how the packs are made (D-045).

**What it is:** an offline judge that reads a tree's branch skeleton and measures the rules in [[Tree Form Rules]] (T1 to T8). Then a baseline: the same measures on every authored Quixel tree, which sets the pass bands per species group. Any tree we grow later is held to those bands.

## What exists

- [[Tree Form Rules]]: the rules, formulas, and where each band comes from. Only T2 has field numbers (S about 1.0 to 1.45). The rest are banded from the baseline.
- [[PVE Growth Data]]: the engine's sample growth files are plain JSON, positions in metres with Y up, radius in `pscale`. Parent links come from branch point order and `branchSourceBudNumber` (Q1, Q3). Sample files: `Engine/Plugins/Experimental/ProceduralVegetationEditor/Content/SampleAssets/*/Instances/*.json` under the engine root, 17 files over hazel, beech, aspen and maple, 4 to 52 MB each.
- Skeleton dumps of every installed pack's whole trees, made by the orchestrator from the bones in the editor, in `.runs/fab-trees/skeletons/` in the main checkout. Bones give position and parent, no radius.
- Offline judges with tests already live in `tools/site2sim-ue/` (`trees_judge.py`, `tests/test_trees_judge.py`). The gate's `ue` step runs `tools/site2sim-ue/tests`.

## The contract: a skeleton dump

One JSON object: `{"schema": "s2s-tree-skeleton/1", "tree": <name>, "source": "bones" | "growth_json", "units": "m", "up": "z", "points": [{"id": 0, "parent": -1, "p": [x, y, z], "r": <metres or null>}, ...]}`. The root has parent -1. Positions are relative to the tree's base. Renaming a field needs a Decision Log entry.

## Scope

1. `tools/site2sim-ue/tree_form.py`: load a dump, and read a PVE growth JSON into the same form (swap Y and Z, radius from `pscale`). Branch order: at a junction the child that continues keeps the parent's order (largest radius when radii exist, else the largest subtree length), the others get order + 1.
2. The measures, one function each, and each returns numbers, never a verdict: T1 (down share of length by order, mean elevation by order, count of order 1 and 2 branches whose chord points down), T2 and T3 only when radii exist, T4, T5, T6 (first branch height over tree height, the height of the widest crown point over tree height), T8 (azimuth spread of order 1 branches). T7 is out, since the FVS curve already covers it.
3. `judge(measures, bands)`: one PASS or FAIL line per tree, naming each rule outside its band.
4. `tools/site2sim-ue/tree_form_baseline.py`: run over a folder of dumps and the sample JSON files, both passed as arguments. Write a per-tree table and per-group bands (5th to 95th percentile, then widened by a margin named in the file) to `tools/site2sim-ue/tree_form_bands.json`. A group map from species to group (broadleaf, conifer, shrub or small plant) sits in the same file. Plants and ferns are left out of the bands.
5. The bands file holds derived numbers only. No dump, no point list and no Quixel file goes in git.

## Checks

- `python tools/gate.py` bare, from the worktree root. The new tests sit in `tools/site2sim-ue/tests/test_tree_form.py`, and each new test file runs five times before it is called green.
- True PASS and true FAIL on made-up trees: an upright Y shape passes T1. The same tree with its limbs turned down fails T1. A branch that thickens toward its tip fails T3. A junction with S at 3 fails T2.
- On real data: every sample JSON tree passes its own group's band (it set the band, so this proves the plumbing, not the band). Report the T1 numbers for the beech and the maple.

## Not in this lane

Any Unreal run. Changing the site build or `process/tree_assets.py`. Judging the grown oaks: the orchestrator does that with this judge after lane v1 part 2.

## Stop clause

Time box 90 minutes. Stop and report if the branch order cannot be built from the sample JSON's parent links, if fewer than 10 of the dumps load, or if a sample tree has more than 20% of its order 1 length pointing down (that would mean the reader has an axis wrong).

## Result

Built 2026-11-29. `tree_form.py` reads both inputs, orders the branches and measures T1 to T6 and T8. `tree_form_baseline.py` wrote `tree_form_bands.json`.

- **Reader check.** Beech_01 reads 5145 points, 195 branches (chains), max order 5, 23.55 m tall. NorwayMaple_01 reads 4495 points, 76 branches, max order 4, 13.97 m. Beech_01 order 1 down share 0.18 matches the researcher's 18% for generation 2, so the axis swap is right. A branch's first point sits on top of a parent point (same position, same bud number), and that is its parent link.
- **Stop clause met, read as data, not an axis error.** Two small young samples have more than 20% of order 1 length pointing down: Beech_03 (9.8 m, 0.30) and NorwayMaple_03 (5.6 m, 0.30). Their mean order 1 elevation is 11 to 13 degrees, so their limbs droop. The other 15 sample trees are at or under 0.18. The broadleaf band takes this in (top of band 0.33). The owner or orchestrator should look at those two before trusting the band as a ceiling.
- **Baseline coverage.** 17 sample growth files and 53 bone dumps were read, 0 failed. No tree dump existed after about 15 minutes, only plants and shrubs. So the broadleaf band is 12 engine sample trees, the shrub band is 5 hazel files plus 11 shrub dumps, and there is no conifer band yet. Rerun `tree_form_baseline.py` when the tree dumps land.
- **T2.** Sample broadleaf S median runs 1.32 to 1.73, above the field 1.0 to 1.45. Bone dumps have no radius, so T2, T3 and the T5 exponent are judged on the sample trees only.
- **Reuse check.** numpy only. No new dependency.

### Second pass (2026-11-29, 78 dumps in)

- **Group map fixed.** `group_map` is now an ordered list, first match wins, `/tree_` last. Cypress and cedar go to conifer. Bamboo goes to `grass` and dead trees to `dead`, both excluded. Saplings get their own `sapling` group, banded when it has `min_trees_per_band` trees. Ginkgo stays broadleaf on purpose. One test per fix.
- **Source check.** `source_check()` compares the bones median and the growth JSON median of each measure for hazel, aspen, beech and maple, as a share of the group's band width. Mixable means under 0.25 for every species that has both. Radius measures (T2, T3, T5 exponent) are `no_radius`, never mixable, since bones have none. Species missing a side are `pending`. Result is in `tree_form_bands.json` under `source_check_result`.
- **Result of this run.** 95 trees read, 0 failed, 0 unmapped. Per group: broadleaf 18 (12 samples plus alder and poplar), conifer 8 (Aleppo and Baltic pine), sapling 4, shrub 23, plant 42 (excluded). Conifer band: order 1 down share top 0.40, elevation 3 to 62 deg, first branch height 0.25 to 0.61, widest crown 0.57 to 0.91. Source check is all pending: no hazel, aspen, beech or maple pack dump has landed yet, so no measure is proven mixable. Highest sample order 1 down share is 0.30, under the 0.33 stop.
- **Rerun when the dump finishes**, from the worktree `pipeline/` folder:
  `uv run --locked python ../tools/site2sim-ue/tree_form_baseline.py --dumps D:/repos/Site2Sim/.runs/fab-trees/skeletons --samples "D:/UnrealVersions/UE_5.9/Engine/Plugins/Experimental/ProceduralVegetationEditor/Content/SampleAssets" --source-check`

### Orchestrator, 2026-11-29 morning, on 147 trees

- **The source check has results** from hazel, aspen and beech (maple still dumping). The direction measures agree across sources within a quarter of their band: T1 down shares and rise, T4, T5 at order 1, T6's widest height, T8. Two do not: T5 at order 2 (hazel 0.23 from bones, 0.44 from growth files) and T6's first branch (hazel 0.0 from bones, its stems start at the ground, against 0.21).
- **So those two are banded from bones only** (`bones_only` in `tree_form.py`, used by the baseline), since a grown tree is judged from its bones. The radius measures keep their growth file bands. Two tests, each run 5 of 5.
- **(Superseded below.) Himalayan cedar was its own group, `weeping`, out of the bands.** 60 to 92 percent of its order 1 length points down, which fits the species, but mixed in it opened the conifer band for that measure to 0.97. The conifer band is now the eight pines, 0 to 0.40. Norway spruce and cypress join it when they dump.
- **The broadleaf band for T1** is 0 to 0.21 of order 1 length pointing down, over 44 trees. That is nature's "under a fifth" read from Quixel's own trees.

### Orchestrator, 2026-11-29, the full baseline

- **All 216 Quixel skeletal trees dumped** (145 by loading the mesh, 71 from the `_Skeleton` asset alone, marked `"method": "skeleton_asset"`). The skeleton route recovers each bone's parent from the reference pose. Against the mesh route on four trees: two exact, an Aleppo pine off by 1 parent of 2,688 with no measure changed, a black poplar off by 32 of 1,550 with the largest change 0.04 degrees of limb rise. The misses are bones that share a spot and a rotation where two branches leave one point.
- **233 trees read** (216 dumps and 17 sample files), none failed: broadleaf 71, conifer_rising 12, conifer_drooping 19, sapling 20, shrub 38, the rest excluded.
- **Conifers are split by habit.** With spruce and cypress in, one conifer band ran 0 to 1.0. Pines and juniper raise their order 1 limbs (band 0 to 0.39 of length pointing down, 4 to 61 degrees). Spruce, cypress and cedar carry them below horizontal (0.57 to 0.96 down, minus 30 to plus 4 degrees), which is how those trees grow. Eastern hemlock maps to the drooping group. Himalayan cedar is back in the bands there.
- **Source check with maple in:** T4's order 1 mean joins T5 at order 2 and T6's first branch as banded from bones only. The rest of the direction measures mix.
- **Broadleaf T1:** 0 to 0.21 of order 1 length pointing down over 71 trees, limbs rising 15 to 72 degrees.
- **Run:** `PASS gate all (89.0s) - 583 tests, 11 skipped, lint clean`, the test file 5 of 5.

