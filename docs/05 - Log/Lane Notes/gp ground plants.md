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

## Step 2, the surface (picked D-059)

Plan only, nothing built. Read on 2026-11-30, nothing run. Edits go in `step_ground_material.py` and `tuning.py` (the build plugin's `site2sim_build/`). This is also the blending pass of D-041 and D-043.

**S1, in order, from [[Ground Blending State of the Art]] (Recipe):**
1. Macro variation: `T_Default_MacroVariation` at 40 m and 7 m per tile, 2 samples for the whole material. Base colour times lerp(0.8, 1.2, n), roughness times lerp(0.9, 1.1, n). Values only, so the mask rule holds (Recipe step 1, Q3).
2. Distance blend: one shared far overlay faded in by camera distance, the way Rural Australia does it (Q2). No fade distance is given in any source. It is tuned from frames.
3. Height blending: per-layer `CheapContrast` 1.5 to 3, then a noisy band `w' = w + (n - 0.5) * k * 4 * w * (1 - w)`, k about 0.5 (Recipe step 2). The band is the least certain edit.
4. Anti-tiling on grass and forest floor only: `Texture_Bombing` in `top_layer` (Recipe step 3). The 2-sample figure is the approaches note's S1 row. The research gives bombing as about 1 sample plus a custom node.

**S2:**
- Wet: darker and shinier where `wet` is high. The values come from a published wet surface model (the porosity and water level model of Lagarde's 2013 wet surface write-ups), read and cited by the builder before the build. 0.7 colour and 0.6 roughness are placeholders only.
- Moss on rock: a green tint by slope, rock layer only, over 40 degrees ([[Realistic Ground - Approaches]], score table). Value change, no new layer.
- The `wet` score is a package COG today (`process/score_wet.py`). The material needs a texture. New file `unreal/wet.png`, 8 bit, written with `write_png8` (`package/unreal.py`) by a new module `process/engine_wet.py` called beside `make_engine_files`. `build.json` gets a `wet` field.

**Samplers** (limit `max_samplers` 16 in `tools/site2sim-ue/s2sue.json`, own samplers only):
- Before: 28 textures on 0 own samplers, 7 surfaces by 4 (lane 2b, owner's project).
- After: 31 textures (macro, far overlay, wet) on 0 own samplers, if all use the shared wrap source as `step_ground_material.py:77` does. Worst case 3, still under 16.

**Checks:**
- `s2sue check` unchanged for heights and weights. The material line reads the new textures. `judge.py` and `readback.py` need the wet texture added.
- One true FAIL: a missing `wet.png` fails the build.
- The weight check from the research: render with flat debug colours, count pixels where a colour sits on weight 0. Must be 0.
- Frames, before and after each of S1 and S2: `eye_forest_floor`, `eye_grass`, `eye_gravel`, `eye_rock`, `rock_wall`, `blend_grass_asphalt`, `terrain_gorge`. Two new poses, grass against leaves at 2 m and 10 m.
- Trail brightness: the trail's base colour against the measured albedo of dry soil from a published PBR value chart, picked and cited by the builder before the build. The approaches note names no reference.

**One lane or two:** one Unreal lane, two commits, frames after each. Both edit the one step file, and one Unreal process runs at a time. The `wet.png` module needs no Unreal and can go first.

**Done, the wet texture (2026-11-30, run):** `unreal/wet.png` is on branch `ground-surface` (`e919307`), named in build.json 0.8.0 and held by the check `unreal.wet`. The Unreal plugin reads no version, so the new field is safe there. On a copy of the real site: 2017 x 2017 like the paint layers, mean 95 of 255, `PASS validate hocking_hills - 49 checks, 44 passed`. The lake sits where `layer_water_bed.png` puts it. It stays on the branch until the owner sees step 2's frames (D-059).

**Watch in S2's frames:** the wet map shows blocks about 10 m across and parallel flow streaks. They come from the moisture index of step 1, not the new module, which copies the layer within 1 step. If they print on the ground, the fix goes in the pipeline's moisture module (smoothing, or a flow index that splits flow between neighbours), not in the material.

**Not verified (the plan, 2026-11-30):** the 40 m and 7 m tiles, the 0.8 to 1.2 and 0.9 to 1.1 ranges, contrast 1.5 to 3 and k 0.5 (research, Unreal not run). Bombing's sample count (unmeasured). The 0.7 and 0.6 wet values and the 40 degree moss (unsourced). The 31 texture count and "worst case 3" (my sum). What was then run is below.

### Step 2, run (2026-12-05, branch `ground-surface`)

**What was run.** Level `/Game/Sites/hocking_hills_ground/hocking_hills_ground` in the main checkout's project, built from the worktree (`s2sue ... --project`, env `UEKIT_UPROJECT`, the build fails when the steps that ran are not the worktree's own). One tuning round per part: rebuild `step_ground_material` (about 100 s), then frames (about 130 s). Frames in `.runs/gp2/frames/<round>/`, sheets `.runs/gp2/cmp_*.png`. Poses: the 10 ground poses, grass against leaves at 2 m and 10 m, five more pairs at 2 m and 10 m (`poses/hocking_hills_ground.json`), `terrain_car_parks`, `terrain_gorge`, `scatter_eye_forest_floor`. Every number is in `tuning.py` beside its switch. Every switch off gives the material as it was.

**The parts, in order, with what the frames showed.**

| Part | Switch | Numbers | Verdict |
|---|---|---|---|
| S1.1 macro variation | `GROUND_MACRO` | three reads of the engine noise at 600, 160, 35 m (mips 6, 6, 5) plus a hue read at 300 m; colour x 0.55 to 1.15, roughness x 0.9 to 1.1 | works, subtle. The research's 40 m and 7 m at full mip changed pixels by under 5% and could not be seen (`cmp_macro.png`, `cmp_macro2.png`): the engine noise is a stain pattern, so a read needs a high mip and a big tile. Visible patches in `terrain_gorge` and `blend_grass_leaves_10m` (`cmp_macro3.png`). A range to 1.5 washed sunlit soil white, so it is now darker than lighter |
| S1.2 distance blend | `GROUND_DISTANCE_BLEND` | the layer's own base colour 8x larger, mixed 0.5 past 20 to 150 m; roughness toward 0.95 by 0.7 past the fade | works from the air. The car parks and the forest read darker and less washed (`terrain_car_parks` mean 136 to 118): far off, a normal map's mips are flat and a rough scan shone like a smooth one. No change at 10 m and nearer, by design |
| S1.3 height contrast and noisy band | `GROUND_HEIGHT_CONTRAST`, `GROUND_NOISY_BAND` | contrast 2, band k 0.5 on a 3 m noise; hard surfaces lifted by `HEIGHT_BIAS` (asphalt 0.35, gravel 0.2, rock 0.1) | works, the clearest gain. Grass against leaves at 2 m: the leaves now come through the grass by their own height instead of a see-through cross fade (`cmp_band.png`). The bias came after the leaves took a 3 m asphalt road in `eye_asphalt` |
| S1.4 anti-tiling | `GROUND_ANTI_TILE` | grass and forest floor, two reads at offsets (sin 3i, sin 7i) stepped by a noise index (8 steps, a 6 tile noise at mip 6), blended 0.2 to 0.8, mips from the plain uv | works, subtle. The 4 m leaf scan's repeating dark blotches are gone in the middle distance of `eye_forest_floor` (`crop_anti.png`); mixing two copies softens the scan's contrast a little |
| S1.5 parallax | `GROUND_PARALLAX` | BumpOffset by each scan's own height, ratio = 4 cm relief / scan size (0.04 for grass, 0.02 for 2 m scans, 0.01 for leaves) | works at eye level on stones: the gravel shows depth and dark gaps (`crop_par.png`). Little change on leaves and grass. See the parallax evidence below |
| S1.6 renormalised blend | `GROUND_RENORMALISE` | blend / clamp(sum of shares, 0.01, 1) | works. Black specks at rock and leaf edges (`eye_rock`, `rock_wall` in `s2_wet`) mostly gone (`cmp_renorm.png`). The engine divides by the sum only when it is over 1, so with contrast, where every share is low at once, the ground went dark (Epic's black spots) |
| S2 wet | `GROUND_WET` | Lagarde 2013: factor lerp(1, 0.2, porosity), albedo x lerp(1, factor, level), roughness x lerp(1, factor, level / 2); level = 0 below a score of 0.4, ramping to 1 at 1; porosity 0.5 soils and leaves, 0.25 grass, 0.4 rock and asphalt | works on the water bed (darker, patchy, `eye_water_bed`). Elsewhere the median score 0.34 stays dry by design. A missing `wet.png` fails the build: `FAIL ... the package has no unreal/wet.png, process it again` (true fail, run) |
| S2 moss | `GROUND_MOSS` | rock layer, slope from 40 deg over 15 deg, tint (0.45, 0.7, 0.3) x cover 0.8 in noise patches | not yet. A faint green on `rock_wall`, too weak to read as moss |
| trail and soil brightness | `GROUND_ALBEDO_CALIBRATE`, the rule file | see the albedo table; exposure back to sunny 16 with it; the gravel layer shows the fine forest dirt scan | not seen in frames yet (see below) |

**Albedo, measured against published** (linear luminance of each scan's base colour texture, exported and read; targets as set in `LAYER_ALBEDO_TARGET`):

| Layer | Scan | Measured | Target | Source |
|---|---|---|---|---|
| forest_floor | Fallen Oak Leaves `ulzoadon` | 0.019 | 0.09 | starting value, no published leaf litter albedo found (charcoal is 0.04) |
| grass | Uncut Grass `oilpq0` | 0.102 | 0.12 | physicallybased.info grass (spectraldb 01110, 00633) |
| bare_soil | Soil Mud `sgekddoa` | 0.058 | 0.17 | bare soil, Lagarde 2011 table (from Wikipedia's albedo article) |
| rock | Rock Cliff `wgoradh` | 0.081 | 0.15 | starting value, tan sandstone, none found |
| gravel (trail) | was Gravel Floor `tkbhfjyaw` 0.183, now Forest Broadleaf Ground Dirt Fine 01 `xlpnffacc` | 0.044 | 0.17 | bare soil, Lagarde 2011 |
| asphalt | Fine Asphalt `tkjlddjcw` | 0.025 | 0.12 | worn asphalt, Lagarde 2011 (fresh 0.04, physicallybased.info asphalt fresh 0.043) |
| water_bed | Soil Mud `peDhI20` | 0.030 | 0.17 | bare soil, then darkened by the wet score |

**Why the trail and the soil were white.** The old gravel scan sits at 0.183, about bare soil's 0.17, so its texture was not the fault. The trail centre in `eye_gravel` read sRGB (182, 176, 162), about 0.47 linear, 2.6 times its albedo. The exposure, ev100 12.5, is 2.5 stops over the sunny-16 rule (15). Lane 2c lowered it because the leaf scan, at 0.019, went near black at 15. So every scan is darker than real ground, and the exposure was raised to show the darkest one. The fix here is the physical one, as one switch: each scan brought to a published albedo, and the exposure back to 15 (`LIGHT_PRESET` follows `GROUND_ALBEDO_CALIBRATE`, so off gives both old values back). The trail also moved to a dirt scan from the asset pull lane (`xlpnffacc`, its pick for a dirt trail), a rule file row. This changes the light preset for every level built from this branch, so trees and plants render 2.5 stops darker against the sky than in earlier frames, which is right for their own albedo but has not been looked at.

**Open data behind each effect.** Nothing is painted by hand. Where each layer goes: the paint weights from the land cover, the map's roads and paths and the water (the pipeline's ground rules). Wet: the package's wet score (`unreal/wet.png`, the moisture index from the 1 m terrain, raised along mapped streams and water, step 1). Moss: the measured slope (the landscape's own normal) inside the rock weight. The noises (macro, band, anti-tiling) are the engine's tiling noise, values only. No map image is drawn on the ground.

**The checks.**
- The weight check (`tools/site2sim-ue/weights_frame.py`, pose `weights_top`): forest floor, grass and gravel drawn flat red, green and blue, unlit, with the contrast, band, bias and renormalise on, seen straight down from 45 m. `PASS weights_frame - forest_floor: 0 pixels on weight 0 of 96841 ... grass: 0 of 68980 ... gravel: 0 of 722812`, and 0 again with no margin. True fail: the same frame with two layers swapped, `FAIL weights_frame - grass: 66887 pixels on weight 0`. A lit try first leaked between channels (pure green read 169, 255, 108), hence unlit.
- Samplers: every read is on the shared wrap sampler, 0 own (limit 16).
- The physical rule: only shading changes. No height, vertex or collision moves, displacement stays off, parallax moves the texture lookup only.

**Parallax evidence (for the research on parallax and displacement).** Frame `.runs/gp2/frames/s1e_parallax/eye_gravel.png` against `s1d_antitile`, crop `crop_par.png`: at 1.7 m the 2 m gravel shows stones with depth and dark gaps. Grass (1 m) and leaves (4 m) barely change, their relief is small against their tile. Cost: one more height read per top layer, two on an anti-tiled one (7 reads over the five top layers with it), plus the BumpOffset's few maths. Instruction counts were not read: outside a landscape the layer blend compiles to nothing (Known), so the numbers would need the landscape's own component instances. Where it breaks: BumpOffset is one step, so at grazing angles the shift is wrong and swims; it does not occlude, so stones never hide each other; it shows nothing on walls (the rock layer is projected on three axes and has none). A parallax occlusion route would march the height several times per layer.

**Samples, counted from the graph.** Grass and forest floor 12 each (two copies of 4 maps, 2 parallax heights, 1 index noise, 1 far colour). Bare soil, gravel, water bed 6 each. Asphalt 5. Rock 10 (three axes). Material-wide 7 (3 macro, 1 hue, 1 band, 1 moss, 1 wet). 64 reads where all seven layers meet, fewer where the landscape's per-component material holds fewer layers. GPU time was not measured.

**Seams.** Data rows: every number above in `tuning.py`, each layer's surface in the rule file `land_use.json`, the albedo targets and measures in `LAYER_ALBEDO_TARGET` and `SCAN_ALBEDO_MEASURED`, the poses in `poses/`. Swappable files: the step `step_ground_material.py` (one function per part, each behind its switch), its pure rules `ground_rules.py` (tested), the weight check `weights_frame.py`. A new look for a part is a new function behind a switch, or a row.

**Not verified:** see the end of this section.

## Step 3, part 1: the cover maps (go D-059, written 2026-12-05)

Pipeline only, no Unreal. Branch `ground-cover`, worktree `.wt/gc`, cut from `ground-surface` so build.json 0.8.0 and `wet.png` are under it.

**Why a map per group:** the hard rule says no map-data logic inside the engine. So the pipeline turns the four scores and the paint layers into one density map per plant group. The grass types and the PCG branch only multiply by it.

**The model.** For each group and each landscape vertex:

`cover = bound * light[class] * wet(w) * steep[class] * open[class]`

- `bound` is the sum of the group's paint layers' weights, 0 to 1. Cover is exactly 0 where bound is 0 (D-022: the paint layers set the bounds).
- `light` and `steep` are one factor per class of the score. `wet` is three factors at wet 0, 0.5 and 1, linear between. `open` is optional, one factor per open ground class, used only on cells that have one.
- Every factor is 0 to 1 and lives in the rule file. A class's density per m2 is its density at cover 1.

**The contract:**

1. A `ground_cover` section in `pipeline/src/site2sim/rules/land_use.json`, in lane r1's pattern, with its schema. `groups`: name, `route` (`grass_type` or `pcg`), `layers`, and the factor tables. `classes`: the scatter row's fields plus `group`, `kind` (`static` or `megaplant`) and `enabled`. A row for a listing that is not installed yet has no scan id and is not enabled. The pull tool fills it later ([[ap asset pull]]).
2. Module `process/ground_cover.py` (pure) and `process/engine_cover.py` (the files), one file each. Maps are 8 bit on the paint layers' vertex grid, packed four groups to an RGBA image: `unreal/cover_0.png`, `cover_1.png`.
3. build.json 0.9.0 gets a `ground_cover` block: the map files with hash and size, each group with its file and channel, route, layers and its measured mean cover, and the class rows with source, license and date. No block when the scores are off.
4. Checks in the validator, each with one true FAIL in `validate/faults.py`: maps on the grid and in range, cover 0 wherever bound is 0, every group shows on the site, each enabled class names a listing, a published date, a source and a license, and the stored count of the `pcg` groups on the 256 m patch stays under a cap in tuning.
5. Measured on the real site and written here: mean cover and the share over 0.5 per group, and the expected instance count per class on the patch and on the whole site.

**Starting groups.** All starting values, from [[Ground Placement from Site Data]] section 4 and [[Forest Structure Rules]] S4 and S9. The builder may change them and says why.

| Group | Route | Layers | Light gap, edge, closed | Wet 0, 0.5, 1 | Steep flat, slope, talus, cliff | Installed classes |
|---|---|---|---|---|---|---|
| `lawn` | grass_type | grass | 1, 1, 0.5 | 0.8, 1, 1 | 1, 0.8, 0.2, 0 | grass clumps, clover (off until its black leaves are explained) |
| `rough_grass` | grass_type | grass | 0.25, 1, 0.5 | 0.3, 0.7, 1 | 1, 1, 0.3, 0 | tall grass |
| `floor_fern` | pcg | forest_floor | 0.3, 0.8, 1 | 0.1, 1, 1 | 1, 1, 0.5, 0 | lady fern |
| `floor_forb` | grass_type | forest_floor | 1, 0.8, 0.3 | 0.2, 1, 0.8 | 1, 0.8, 0.2, 0 | none yet (wood sorrel, violet wood sorrel to pull). Megaplants wood anemone as `megaplant` |
| `ridge_heath` | pcg | forest_floor | 0.8, 1, 0.6 | 1, 0.3, 0 | 1, 1, 0.5, 0 | bracken fern. Megaplants bilberry as `megaplant` |
| `wet_edge` | pcg | forest_floor, bare_soil | 1, 1, 0.7 | 0, 0.2, 1 | 1, 0.5, 0, 0 | none yet (sedge to pull). Megaplants small balsam as `megaplant` |
| `moss` | grass_type | forest_floor, rock | 0.2, 0.6, 1 | 0, 0.5, 1 | 1, 1, 1, 1 | none yet (moss clusters to pull) |

**Not in this part:** anything Unreal, the grass types, the PCG branch, the litter and talus of step 4, and a fix to the moisture blocks (only if step 2's frames show them on the ground).

**Seams:** a group is a row, a class is a row, the model is one pure file, and the packing is one file. A different placement idea, such as a learned map, replaces `ground_cover.py` and keeps the contract.

## Step 3, part 2: grass types and the plant branch (go D-059, planned 2026-12-05)

Unreal. It starts when step 2 hands over. Branch `ground-plants`, worktree `.wt/gp3`, cut from `ground-surface` with `ground-cover` merged in. The recipe, read from the engine source and not run: [[Grass and Plants by Cover Map]].

1. **Prove the map on a fixture first** (the recipe's lines 1 to 8), in an editor process, since grass needs ticks: a 64 x 64 landscape, a map with one 4 x 4 block set, one grass type. PASS is about 4 per m2 on the block and none outside it. Then change one texel and prove `grass.FlushCache` picks it up. A shifted or flipped block is the true FAIL.
2. **`step_grass.py` reads build.json's `ground_cover`.** It imports `cover_0.png` and `cover_1.png` (no sRGB, no mips, nearest, clamp), and makes one grass type per `grass_type` group with one variety per enabled static class. The pin takes the map's channel alone, since the bound is already in the map. Density is the row's per m2 times 100 (the engine's unit is per 100 m2). Shadows rigid, world position offset off past 20 m.
3. **Wind in the material.** List the Megascans foliage instance's parameters and its parent's function calls from Python first. Use the pack's own wind switch if there is one. One wind direction and speed in `tuning.py`.
4. **The plant branch:** `scatter_input_cover_maps.py` and `scatter_branch_ground_plants.py`, one file each. Get Texture Data on one channel as the surface sampler's bounding shape, attribute noise, a density filter, then the existing place and spawn chain. One pass per `pcg` group, on the patch.
5. **Megaplants** (the `megaplant` rows: bilberry, wood anemone, small balsam) as skinned instance tiles in the trees' way, end cull 60 m. Only if 1 to 4 are green, since the pack ships no static meshes.
6. **Checks:** the scatter judge learns the cover rule: no stored instance of a group where its cover is 0, and the count within the tolerance of density times summed cover. Grass is not stored, so its check is the fixture's count plus the grass component count at two poses.
7. **Measure** video memory before and after each of 2, 4 and 5 on the level with every layer on. Stop over 7.8 GB.
8. **Frames:** the scatter poses, a lawn pose, a dry ridge and a mesic cove at eye height, and one from 60 m up. Before and after, to the owner before any merge. The grass switch stays off by default until the owner's look, and the handover level is built with it on.

## Step 4, part 1: the things lying on the ground (read as inside D-060, written 2026-12-05)

Pipeline only, on `ground-cover` after the cover maps. Talus under cliffs, stones in stream beds and leaf and twig litter become more cover groups, placed by two new fields. The recipe for talus is [[Gorge Walls and Recess Caves]].

1. **Two new fields**, one pure module each, on the site grid, 0 to 1, recorded in the manifest:
   - `cliff_foot`: 1 on a cell right under a cliff cell (steep class cliff), falling to 0 at a reach in tuning (start 25 m), and 0 on any cell that is not lower than its nearest cliff cell. A cell above the wall gets nothing.
   - `channel`: where water really runs on the measured terrain. Flow accumulation by the moisture module's multiple flow direction on a finer grid (start 2 m), a cell is channel over a catchment area in tuning (start 2 ha), then a falloff over a few metres. Kept only within a bound of the mapped flowlines and waterbodies (start 40 m), so no stream is invented. Measure and print the mean distance between the derived channel and the mapped line: [[Known]] says the mapped lines sit tens of metres off the lidar terrain.
2. **The model gets named field factors.** A group may name any field with three factors at 0, 0.5 and 1, linear between, the way `wet` works. `cover = bound * light * wet * steep * open * each named field`.
3. **Four groups**, all `pcg`, starting values:

| Group | Layers | Field | Other factors | Installed classes |
|---|---|---|---|---|
| `talus_near` | rock, bare_soil, forest_floor | cliff_foot 0, 0.3, 1 | steep 0.3, 1, 1, 0.2 | sandstone boulder, small sandstone |
| `talus_apron` | rock, bare_soil, forest_floor | cliff_foot 0, 1, 0.6 | steep 0.5, 1, 1, 0 | small sandstone, mossy stones, pebbles |
| `stream_stones` | water_bed, bare_soil, forest_floor | channel 0, 0.6, 1 | steep 0.6, 1, 1, 0.3 | pebbles, mossy stones |
| `litter` | forest_floor | none | light 0.2, 0.7, 1. wet 1, 0.8, 0.4. steep 1, 0.8, 0.3, 0 | leaf pile, oak branch |

4. **Checks** as for the cover maps, plus: `cliff_foot` is 0 above every cliff, `channel` is 0 outside the bound, and each with one fault that fails once.
5. **Measured on the real site:** the area of each field over 0.5, the channel's offset from the mapped lines, each group's mean cover, and the stored count per class on the patch. The patch cap rises only by what these four add.

**Not in this part:** anything Unreal. Rocks sunk into the ground and sized by the field are the Unreal half's job (the row's `sink_cm` and `scale`). A water surface on the streams is its own lane.

## Scope, if A is picked

1. **Pipeline:** a `ground_plants` section in the rule file (lane r1's pattern): rows of plant, asset, paint layers, moisture classes, density per m2, canopy response, scale range, slope limit, cull distance. The moisture layer in the default path. Checks: every row's asset is listed with source, date and license, and the densities add up per layer.
2. **Grass types:** `step_grass` reads the new rows, one grass type per paint layer, moisture as a weight input to the material. Switch on by default after the owner's look.
3. **PCG branch** `scatter_branch_ground_plants.py`: a surface sampler on `forest_floor` and `grass`, filtered by moisture class and canopy, on the patch.
4. **Measure** on the 8 GB card: video memory, and instances per patch. Stop over 7.8 GB.
5. **Frames** from `poses/hocking_hills_scatter.json` and two new close poses, one on a dry ridge, one in a mesic cove. To the owner before anything merges.

## Not in this lane

Shrubs over 2 m and the sub-canopy layer (S3, S10). Mosses on cliff walls and recess caves (the gorge wall route), unless pick 5 takes them. Plants grown with PVE for the gaps. Wind on grass types.
