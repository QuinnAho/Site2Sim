---
updated: 2026-11-30
lane: gp
branch: ground-plants
worktree: .wt/gp
status: lane note written 2026-11-30. Five picks wait on the owner. Nothing built
---
# Lane gp: the ground plants

**The ask:** D-052. Grass, weeds, ferns and low plants are a big fidelity layer that is missing. One layer, grown out of 2d's scatter and 2f's grass.

## What exists

Read on 2026-11-30, nothing run for this lane.

- **The scatter** ([[2d scatter]]) is our own PCG graph on one 256 m patch (`scatter_tuning.PATCHES`), four branches, one file each. Its plant classes today: lady fern and bracken on `forest_floor` at 0.1 per m2 each, copied onto tree points. Reeds on the water edge.
- **The grass step** `step_grass.py` makes one landscape grass type per paint layer from the scatter rows on the `grass` branch (grass clumps 3 per m2, tall grass 1 per m2), drawn by the engine near the camera, nothing stored. It sits behind `tuning.SCATTER_GRASS`, off since 2d, waiting on the owner's look (2f, D-038).
- **Grass types take static meshes.** The Megaplants plants are skeletal (PVE with wind), so they cannot go through grass types. They can go the way the trees go (`step_trees`, skinned instances on one wind provider).
- **Installed** in the owner's project ([[Quixel Tree Library]], [[x2d megascans ground scatter]]): Megaplants Bilberry, Wood Anemone, Small Balsam, Stinging Nettle, Bracken, Lingonberry, Dandelion and six shrubs, and the Megascans lady fern, bracken, clover, grass clumps, tall grass, leaf pile, mushroom.
- **Free on Fab, not installed** ([[Ground Plants Library]], about 70 listings): Silvery Glade Fern, Common Fern, Beech Fern, Violet Wood Sorrel, Wood Sorrel, Dense Flat Sedge, moss clusters and mounds, Wild Grass, English Ivy, Elder. Gaps with no close stand-in: Christmas and maidenhair fern, trillium, mayapple, wild ginger, spicebush, rhododendron, greenbrier.
- **What grows where** ([[Forest Structure Rules]], S4 and S9): blueberry on dry ridges (52% frequency there, 1% on mesic ground), ferns and spring forbs in mesic coves and lower slopes, the reverse. Light under a closed canopy is low, so gaps carry more.
- **The moisture index** exists (`process/moisture.py`, 0 to 100, from the terrain) but is made only when rule n2 is on, which it is not by default (D-047).
- **The frame cost** on the 8 GB card is not measured for any dense cover. Epic's docs give no number ([[Ground Plants Library]], engine routes).

## Picks for the owner

**1. The route.**

| | What | Read |
|---|---|---|
| A | Dense low cover (grass, clover, sedge, moss, small forbs) as grass types over the whole site. Bigger plants (ferns, low shrubs, seedlings) as a new PCG branch `ground_plants`, on the patch first | Grass types scale to the whole site and store nothing. The branch gives rules per plant. Two parts to keep in step |
| B | All of it in PCG, a new branch | Most control. Instances run to millions past the patch, so the whole site waits on runtime or hierarchical generation, not yet proven here |
| C | All of it as grass types | Cheapest and whole site at once. Only the paint layer decides where, unless the moisture goes into the material as a mask. Static meshes only, no wind on PVE plants |

**Recommendation: A.** It is the split the industry uses (grass types or GPU grass for blades, placed instances for anything you would walk around), and it reuses both seams we have.

**2. What decides where.** Recommendation: the paint layer sets bounds, as now (D-022). Inside them, the moisture index in three classes (dry, mesic, wet, from S4) sets the mix, and canopy height sets the density: more in gaps and at edges, less under closed canopy. The moisture layer is made by default, while n2's species rule stays off.

**3. 2f folds into this lane.** Grass on by default is half of this lane's part A. Recommendation: yes, one lane, and 2f closes.

**4. Installs.** About 8 new free Quixel listings: the four ferns and forbs above, the sedge, one moss, Wild Grass, Elder. Installed through the editor's Fab tool, nothing in git. The go for free Quixel installs is D-040. Recommendation: install these 8, and leave the gaps for a grown-plant route later.

**5. Widen to the whole ground layer.** The owner asked on 2026-11-30: rock, mud and the rest by terrain too, from Megascans. Today the ground has 7 Megascans surfaces by mask and a rocks branch (sandstone boulders, small stones, pebbles on `rock` and `bare_soil`). Missing, all set by the terrain: mud or wet soil in wet hollows and at stream and lake edges, talus under cliffs (S8), stones in stream beds, moss on wet rock. Recommendation: one lane. Plants, mud and debris read one set of terrain classes from the height layer (dry ridge, mesic slope, wet hollow, cliff foot, stream edge), so they agree where they meet. Mud as a new paint layer costs the ground material samplers (16 at most, `s2sue.json`), so measure it first. Megascans for every piece, free only.

## Step 1, the score layers (go given, D-056)

Pipeline only, no Unreal. Needed whatever picks 2 to 4 of [[Realistic Ground - Approaches]] become. Recipe: that note's score table and [[Ground Placement from Site Data]], section 4.

1. **Four score layers** in the package, each one module in its own slot file, on the site grid, 0 to 1 or classes, recorded in the manifest with source, method and module version:
   - `light`: gap, edge, closed from the canopy height (a gap is canopy under `MIN_TREE_M`, an edge within a tuning distance of one).
   - `wet`: the moisture index (`process/moisture.py`, made by default from now on, while rule n2's species stay off), raised within a stream buffer from the mapped flowlines and waterbodies.
   - `steep`: slope and roughness from the 1 m terrain, in classes: flat, slope, talus band (25 to 40 degrees), cliff (over 40).
   - `open_ground`: NAIP NDVI, only on gap cells, in classes grass, bare, rock.
2. **Thresholds in tuning,** each marked as a starting value, none sourced for Hocking Hills.
3. **Checks:** each layer on the grid, in range, with its share per class printed. A check that every class shows on the real site.
4. **Measured on the real site:** the share of each class, and the cross table of light against wet.
5. **Not touched:** the paint layers, the ground material, the scatter. Nothing reads the scores yet.

## Scope, if A is picked

1. **Pipeline:** a `ground_plants` section in the rule file (lane r1's pattern): rows of plant, asset, paint layers, moisture classes, density per m2, canopy response, scale range, slope limit, cull distance. The moisture layer in the default path. Checks: every row's asset is listed with source, date and license, and the densities add up per layer.
2. **Grass types:** `step_grass` reads the new rows, one grass type per paint layer, moisture as a weight input to the material. Switch on by default after the owner's look.
3. **PCG branch** `scatter_branch_ground_plants.py`: a surface sampler on `forest_floor` and `grass`, filtered by moisture class and canopy, on the patch.
4. **Measure** on the 8 GB card: video memory, and instances per patch. Stop over 7.8 GB.
5. **Frames** from `poses/hocking_hills_scatter.json` and two new close poses, one on a dry ridge, one in a mesic cove. To the owner before anything merges.

## Not in this lane

Shrubs over 2 m and the sub-canopy layer (S3, S10). Mosses on cliff walls and recess caves (the gorge wall route), unless pick 5 takes them. Plants grown with PVE for the gaps. Wind on grass types.
