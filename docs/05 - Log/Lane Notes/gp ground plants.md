---
updated: 2026-12-05
lane: gp
branch: ground-plants
worktree: .wt/gp
status: step 2 run on branch ground-surface 2026-12-05, S1 and S2 parts on, the albedo calibration built and off for the owner's pick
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
| trail brightness | the rule file | the gravel layer shows the fine forest dirt scan `xlpnffacc` (0.044) instead of Gravel Floor (0.183) | works near: the trail in `eye_gravel` is brown dirt, not a white ribbon (`sheets/eye_gravel.png`). Its far part still reads pale |
| soil and every layer's brightness | `GROUND_ALBEDO_CALIBRATE`, off | each scan brought to a published albedo, exposure back to sunny 16 (ev100 15) with it | not yet, an owner pick. Built and framed once with every layer on (`frames/after_calib_sunny16`): no surface is near white and the trail reads as dirt, but the shade under the trees goes pure black (8 of 25 poses over the 20% black limit, `cmp_after_a.png`). Off, the old exposure 12.5 is back and lit soil stays pale |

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

**Why the trail and the soil were white.** The old gravel scan sits at 0.183, about bare soil's 0.17, so its texture was not the fault. The trail centre in `eye_gravel` read sRGB (182, 176, 162), about 0.47 linear, 2.6 times its albedo. The exposure, ev100 12.5, is 2.5 stops over the sunny-16 rule (15). Lane 2c lowered it because the leaf scan, at 0.019, went near black at 15. So every scan is darker than real ground, and the exposure was raised to show the darkest one. The physical fix is one switch, `GROUND_ALBEDO_CALIBRATE`: each scan brought to a published albedo, and the exposure back to 15 (`LIGHT_PRESET` follows it, so off gives both old values back). It is built and left off: at 15 the shade under the canopy goes pure black, so the sky fill is too weak for a physical exposure, and that is the light lane's to fix before this goes on. What did ship is the trail: the gravel layer now shows the asset pull lane's dirt trail pick (`xlpnffacc`), a rule file row, 2 stops darker than the gravel scan at the same exposure. The layer keeps its name `gravel` and also paints unpaved roads and car parks, which now read as dirt too. The golden gorge package was updated to the new row.

**Open data behind each effect.** Nothing is painted by hand. Where each layer goes: the paint weights from the land cover, the map's roads and paths and the water (the pipeline's ground rules). Wet: the package's wet score (`unreal/wet.png`, the moisture index from the 1 m terrain, raised along mapped streams and water, step 1). Moss: the measured slope (the landscape's own normal) inside the rock weight. The noises (macro, band, anti-tiling) are the engine's tiling noise, values only. No map image is drawn on the ground.

**Every pair of layers, after** (`frames/after`, every layer on, trees in, ev100 12.5). The six new pair poses were picked from the paint images by a script before the trees were in, and four of them land in canopy shade or look into the canopy, so they give no verdict and need picking again with the trees.

| Pair | 2 m | 10 m | Air |
|---|---|---|---|
| grass and forest floor | works: leaves come through the grass by height (`blend_grass_leaves_2m`) | not yet: the edge is ragged and right, but the grass is one flat green | not yet: the car park lawns read flat from the air |
| grass and asphalt | works at 3 m: grass patches break into the asphalt edge (`blend_grass_asphalt`) | no pose | not yet: soft edges from the air (`terrain_car_parks`) |
| forest floor and trail | works: leaves and dirt mix (`blend_forest_floor_gravel_2m`) | no verdict, a tree fills the view | works: no white ribbon (`terrain_gorge` before, dirt now) |
| grass and trail | works: dirt shows through the grass (`blend_grass_gravel_2m`) | not yet: a soft brown smear 2 m wide, the mask's own ramp (`blend_grass_gravel_10m`) | as above |
| bare soil and rock | no verdict, canopy shade | no verdict, canopy shade | not seen |
| forest floor and water bed | no verdict, canopy shade | no verdict, canopy shade | not seen |
| forest floor and rock | no verdict, the pose looks into the canopy | no verdict, same | `rock_wall`: works, fewer black specks |

**The checks.**
- `s2sue check` on the handover level, with repeat dumps from an earlier build of the same seed: `PASS s2sue check (92.5s) - PASS trees: 92020 instances in 24 variants ... repeat ok, PASS scatter: 13620 instances in 11 classes ... repeat ok, PASS full weights: 4068289 vertices x 7 layers within 2 of 255 (worst 0), light: ... manual ev100 12.5, material M_s2s_ground compiled clean, 7/7 surfaces read their 4 textures plus T_Default_MacroVariation, T_s2s_wet, 30 textures on 0 own samplers, player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)`. The wet texture read back at 2017 x 2017, linear, grayscale.
- `s2sue frames` of the 25 after poses: `FAIL ... gorge_floor is 51.5% pure black, the limit is 20%`. The gorge floor now sits under the trees. The before frames had no trees, so it is not a ground change.
- The weight check (`tools/site2sim-ue/weights_frame.py`, pose `weights_top`): forest floor, grass and gravel drawn flat red, green and blue, unlit, with the contrast, band, bias and renormalise on, seen straight down from 45 m. `PASS weights_frame - forest_floor: 0 pixels on weight 0 of 96841 ... grass: 0 of 68980 ... gravel: 0 of 722812`, and 0 again with no margin. True fail: the same frame with two layers swapped, `FAIL weights_frame - grass: 66887 pixels on weight 0`. A lit try first leaked between channels (pure green read 169, 255, 108), hence unlit.
- Samplers: every read is on the shared wrap sampler, 0 own (limit 16).
- The physical rule: only shading changes. No height, vertex or collision moves, displacement stays off, parallax moves the texture lookup only.

**Parallax evidence (for the research on parallax and displacement).** Frame `.runs/gp2/frames/s1e_parallax/eye_gravel.png` against `s1d_antitile`, crop `crop_par.png`: at 1.7 m the 2 m gravel shows stones with depth and dark gaps. Grass (1 m) and leaves (4 m) barely change, their relief is small against their tile. Cost: one more height read per top layer, two on an anti-tiled one (7 reads over the five top layers with it), plus the BumpOffset's few maths. Instruction counts were not read: outside a landscape the layer blend compiles to nothing (Known), so the numbers would need the landscape's own component instances. Where it breaks: BumpOffset is one step, so at grazing angles the shift is wrong and swims; it does not occlude, so stones never hide each other; it shows nothing on walls (the rock layer is projected on three axes and has none). A parallax occlusion route would march the height several times per layer.

**Samples, counted from the graph.** Grass and forest floor 12 each (two copies of 4 maps, 2 parallax heights, 1 index noise, 1 far colour). Bare soil, gravel, water bed 6 each. Asphalt 5. Rock 10 (three axes). Material-wide 7 (3 macro, 1 hue, 1 band, 1 moss, 1 wet). 64 reads where all seven layers meet, fewer where the landscape's per-component material holds fewer layers. GPU time was not measured.

**Seams.** Data rows: every number above in `tuning.py`, each layer's surface in the rule file `land_use.json`, the albedo targets and measures in `LAYER_ALBEDO_TARGET` and `SCAN_ALBEDO_MEASURED`, the poses in `poses/`. Swappable files: the step `step_ground_material.py` (one function per part, each behind its switch), its pure rules `ground_rules.py` (tested), the weight check `weights_frame.py`. A new look for a part is a new function behind a switch, or a row.

**Handover.** Level `/Game/Sites/hocking_hills_ground/hocking_hills_ground`, built with every step (terrain, light, start, ground material, trees, scatter, grass), then light, ground material, trees and scatter built again for the repeat rule. Before frames `.runs/gp2/frames/before` (built without trees, so shade differs), after `.runs/gp2/frames/after`, the sunny 16 try `.runs/gp2/frames/after_calib_sunny16`, sheets (before left, after right) `.runs/gp2/sheets/`. Peak video memory in the after run stayed under 7,676 MiB, a peak set earlier by another app.

**What blocked time.** The Unreal slot was shared with two lanes, and a game held about 4 GB of the card for a while: two builds failed with the device hung (out of video memory at a resource create) and were run again once the card was free.

**Not verified:** GPU cost of the material (64 reads where all layers meet, instructions not read). The macro, band, anti-tiling and parallax numbers are tuned by eye on 9 to 15 poses, not measured against a photo. The leaf litter and sandstone albedo targets are starting values. The dirt scan's 2 m size is the listing's "Scan Area: 2x2" with no unit. The weight check covers forest floor, grass and gravel only, on one 42 m view. Moss does not read yet. Four pair poses need picking again with the trees. The wet streaks the note warned about were not looked for. Step 5 (a second forest floor surface) was not started. Whether the trees and plants look right at sunny 16 was not judged.

### Grass contrast (2026-12-05)

The owner saw the lawn with more contrast than real. Measured first, no Unreal. Code: `tools/fab-kit/fkmeasure.py` (`rms_contrast` = std over mean of linear luminance, `mean_saturation` = HSV on the sRGB codes, `box_blur`, `blur_size`). Viewing distance, 1920 px wide at 90 degrees: a pixel spans 2 * d / 1920 m, so 2.08 mm at 2 m, 10.4 mm at 10 m, 104 mm at 100 m. A 1 m scan of 2048 texels has 0.488 mm texels, so the box is 4.3, 21.3 and 213 texels, taken to the nearest odd: 5, 21, 213. (The frames are 1280 px at 60 degrees, a pixel of 1.3 mm at 2 m. Same order, not the same.)

| What | Mean linear Y | Saturation (HSV) | RMS contrast | Notes |
|---|---|---|---|---|
| Grass scan `oilpq0` (the grass layer) | 0.104 (rgb 0.086, 0.117, 0.025) | 0.564 | 0.35 native, 0.25 at 2 m, 0.15 at 10 m, 0.04 at 100 m | the other installed grass `sfklehwa`: Y 0.095, sat 0.652, 0.58 native, 0.20, 0.085, 0.02 |
| Other scans, for scale | soils 0.03 to 0.13, rock 0.05 to 0.15, asphalt `tkjlddjcw` 0.026 and `tj4ldgocw` 0.106 | soils 0.45 to 0.56, rock 0.2 to 0.7, asphalt 0.14 to 0.18 | | every earth scan is as saturated as the grass scan, so the scan is no outlier |
| Frame `blend_grass_leaves_10m`, lit grass | 0.380 (code 156, 173, 87) | 0.498 | 0.127 | leaf litter beside it: Y 0.045 (ratio 8.5), sat 0.408 (ratio 1.2) |
| Frame `blend_grass_asphalt`, 3 m | grass 0.384, asphalt 0.105 (ratio 3.7) | 0.317 against 0.253 (1.25) | 0.20 | |
| Frame `terrain_car_parks`, from the air | grass 0.266, asphalt 0.242 (ratio 1.10), canopy 0.045 (5.9) | 0.178 against 0.135 (1.32) | 0.25 | boxes picked by hand on clear patches, overlay checked |
| Frame `eye_grass` | no lit grass: 20 pixels, canopy shade | | | no measure, no verdict |
| Aerial lawn (paint over 0.9) | 0.178 | 0.139 | 0.19 at 1 m a pixel | NDVI 0.29. against asphalt 0.329 (lawn 0.54 of it, saturation 1.9 times), canopy over 15 m 0.129 (1.38, 0.62 times), bare soil 0.419 (0.42, 2.1 times), trail 0.331 |
| Published | grass 0.25 (broadband, a 2003 handbook of photovoltaics, via the albedo table on Wikipedia), grass colour 0.105, 0.133, 0.041 linear (physicallybased.info, luminance 0.120), deciduous forest 0.15 to 0.18, bare soil 0.17, worn asphalt 0.12 (a 1999 note on pavement albedo) | | | the visible band reflectance of grass in numbers was not found: a Purdue remote sensing text gives the shape only (a peak near 0.54 um, absorption in red and blue) |

**Aerial mask.** Lawn is the grass paint over 0.9 (229 of 255), inside canopy under 2 m (the canopy height layer), with shadow cut: pixels under 0.6 of the lawn's median luminance (0.172). Of 122,203 painted pixels 122,083 were open, 15,464 were cut as shadow, 106,619 kept. The aerial image is a NAIP product (stretched, one date, its own sun), a reference only: the ratios and the saturation against neighbours carry over, its absolute level does not.

**What is off.** The scan is not. Its mean luminance is 0.104 against the published 0.12, its colour sits near the published grass colour, its speckle at 2 and 10 m (0.25 and 0.15) is under the aerial lawn's 0.19 at 1 m, and the 10 m frame's lawn reads 0.127. So there is no measured excess of speckle inside the grass, and the macro variation and height band were not isolated (no off and on render, not verified). What is off is the lawn against what sits around it, by brightness and saturation. The neighbours are far too dark: leaf litter 0.019 against 0.09, asphalt 0.026 against 0.12 (the lane's own albedo table), while the exposure is 2.5 stops over sunny 16 and lights the one scan near its real value to Y 0.38 and saturation 0.50. Lawn to asphalt is 3.7 at 3 m and 1.10 from the air, in the image 0.54. Lawn to leaf litter is 8.5, and no aerial ratio exists for litter. An option with no tuning: the installed asphalt `tj4ldgocw` measures 0.106, near the published 0.12 and 4 times the one in use.

**The fix, behind `GROUND_LAYER_CALIBRATE`, off by default until framed and seen by the owner** (`tuning.py` `LAYER_CALIBRATION`, rules `layer_calibration` and `calibrate_colour` in `ground_rules.py`, nodes in `calibrated()` of the step; off gives the scan as it was). Grass: `saturation_scale` 0.84 (the scan's offsets from grey against the published colour's, 0.76 to 0.86), `brightness_target` 0.05 (0.102 * 0.54 / 1.10, the aerial lawn to asphalt ratio at the air frame, shown at the present exposure; skipped when `GROUND_ALBEDO_CALIBRATE` is on, which uses the published 0.12), `contrast_scale` 1.0 (starting value: no cut is measured, so it adds no node). A per-layer strength for the macro variation and the band was not built: nothing measured says they add contrast on the grass, and the macro runs after the blend on all ground.

**Frames: not done.** The before build (switch off, `step_ground_material`) failed three times with the same `DXGI_ERROR_DEVICE_HUNG` (186.7, 282.1 and 201.0 s) while another lane's editor was cycling on the card, so no frame was taken and no verdict is given. Poses for the retry: `.runs/gp2/poses_grass.json` (the four asked for and `eye_lawn_sun`, a sunlit lawn with 20 m of open grass around it, chosen from the paint, canopy and height layers).

**Not verified:** every frame number is from the old `after` set. The calibration in Unreal (the nodes, the look, `s2sue check`). The brightness target's value in a frame. The published visible-band reflectance. Whether the macro and the band add contrast. Frame masks are hand boxes, a few hundred to tens of thousands of pixels.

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

**Done, the cover maps (2026-12-05, run):** branch `ground-cover`. `ground_cover.py` is the model, `engine_cover.py` writes `unreal/cover_0.png` (lawn, rough_grass, floor_fern, floor_forb as R, G, B, A) and `cover_1.png` (ridge_heath, wet_edge, moss, and an A of 0 that step 4 later fills with talus_near), 8 bit on the paint layers' 2017 x 2017 grid. build.json is 0.9.0 and has the `ground_cover` block, site.json is 0.10.0 and records the module, version, method and the source, license and date of each class. Five checks (`unreal.cover`, `cover_bound`, `cover_shows`, `cover_classes`, `cover_cap`), each with a fault that turns it red once. On a copy of the real site: `PASS validate hocking_hills - 54 checks, 49 passed`.

**Lake fix (2026-12-05):** `score_wet.py` is version 2 and sets wet to exactly 1 inside a mapped waterbody polygon, since standing water is wet by definition. On the cells where the water_bed paint is over 0.9 the wet median went from 0.859 to 1.0, and the share at 0.9 or more from 33.1 to 94.1 percent (the rest are paint cells just outside the polygons).
The cover groups' means hardly moved (largest change wet_edge 0.0818 to 0.0822, litter 0.5819 to 0.5817, all under 1 percent), as nothing grows on the water bed.

Measured on the real site (one pixel is 1 m):

| Group | Route | Mean cover | Share over 0.5 |
|---|---|---|---|
| lawn | grass_type | 0.035 | 3.5% |
| rough_grass | grass_type | 0.007 | 0% |
| floor_fern | pcg | 0.568 | 58.4% |
| floor_forb | grass_type | 0.181 | 4.6% |
| ridge_heath | pcg | 0.278 | 12.1% |
| wet_edge | pcg | 0.077 | 1.3% |
| moss | grass_type | 0.310 | 21.2% |

| Class (enabled) | Density at cover 1 per m2 | On the 256 m patch | On the whole site |
|---|---|---|---|
| grass_clumps (grass type, not stored) | 3.0 | 41,161 | 431,627 |
| tall_grass (grass type, not stored) | 1.0 | 2,637 | 30,212 |
| lady_fern | 0.4 | 7,184 | 923,423 |
| wood_anemone (megaplant) | 0.5 | 4,826 | 367,589 |
| bracken_fern | 0.3 | 2,891 | 339,353 |
| bilberry (megaplant) | 0.3 | 2,891 | 339,353 |
| small_balsam (megaplant) | 0.5 | 2,078 | 156,347 |

The rows that are off give what-if counts on the patch: clover 41,161, wood_sorrel 19,306, violet_wood_sorrel 9,653, dense_flat_sedge 4,156, moss_clusters 18,910. Stored on the patch, the enabled `ground_plants` classes add up to 19,870, and the cap in tuning is 50,000. The grass types store nothing, but 44,000 grass tufts a patch is the number the engine's grass system has to grow near the camera. The patch is 65,536 m2 and the site's grass layer is only 4.7% of it, so lawn and rough_grass are thin on this site: tall grass has no cell over 0.5, its light factor being 0.25 in a gap, 0.5 under closed canopy and 1 only on an edge.

**What changed from the starting table:** `lawn` and `rough_grass` have an `open` factor (grass 1, bare 0.4, rock 0.2, water 0), so a gap cell the NDVI calls bare or rock does not get grass. The table had none. The wood anemone is a megaplant in a `grass_type` group, so its branch is `ground_plants` and it counts as a stored instance. A class row has no `layers` of its own, it takes its group's. Densities are my starting values: the table gave none for the new rows, and the grass rows copy the scatter section's. A group with under 0.1% paint on a site is left out of `cover_shows` (the 126 m gorge fixture has 0.03% grass).

**Moisture streaks and blocks (2026-12-05, run):** the wet score fed the cover maps with parallel downslope streaks (d8 flow) and 10 m blocks (bilinear from the 10 m grid, and the 10 m curvature and hillshade ripples). `moisture.py` is version 2. Recipe, read from abstracts and method names (full texts not reachable): multiple flow direction, a cell sends flow to every lower neighbour by tan(slope) to the power 1.1, flow width one cell (Freeman 1991, the other 1991 form weights by contour length). Kopecky, Macek and Wild 2021 (Science of the Total Environment 757, 143785) found d8 explained under half of the soil moisture that the multiple flow version did, best at an exponent near 1. D-infinity (Tarboton 1997) was not taken, two receivers leave narrower streaks. Routing alone left diagonal stripes, so the index also gets a gaussian of 0.7 cell on the 10 m grid, then a cubic spline back to 1 m. Three names in `nature_tuning` pick it (`N2_FLOW_METHOD`, `N2_UPSAMPLE`, `N2_SMOOTH_CELLS`), and `d8`, `bilinear`, 0 make the old layer. The ridge flag keeps reading d8, its threshold was set against it. The streak measure is `flow_streaks.py`: the mean absolute second difference of a field one cell either way across the fall line, on slopes of 5 degrees or more. Worked by hand (stripes down a plane read 1.75 across and 0 along, a 3 x 3 flow sums to 9), and d8 reads 2.59 against 0.10 for the new flow on a noisy plane.

| On the real site | Before | After |
|---|---|---|
| streak, log flow, across (nepers) | 1.301 | 0.471 (down 64%) |
| streak, moisture index, across (points) | 10.59 | 3.19 (down 70%) |
| block kink ratio (1 = none) | bilinear, over 1e9 | cubic 1.31 |
| moisture mean | 34.81 | 36.92 |
| wet score mean | 0.373 | 0.394 |
| xeric, intermediate, mesic, hydromesic share | 53.2, 25.0, 20.1, 1.7 | 48.8, 26.3, 23.8, 1.1 |
| group means: lawn, rough_grass, floor_fern, floor_forb | 0.035, 0.007, 0.568, 0.181 | 0.036, 0.008, 0.592, 0.187 |
| group means: ridge_heath, wet_edge, moss | 0.278, 0.077, 0.310 | 0.265, 0.082, 0.327 |

No group moved by a quarter, the most is floor_fern up 4% and ridge_heath down 5%. The wet score reads a little wetter because the multiple flow spreads water onto slopes that d8 left at one cell. The lake and the mapped streams stay the wettest cells. Pictures: `.runs/moisture/before_after_wet.png`, `before_after_fern.png`, `before_after_moss.png` (old left, new right, the whole site above and a 400 m crop at 1 m below). In them the blocks and most streaks are gone, a few faint long bands remain where the ground itself is ribbed. The expected files of the golden fixture were remade.

**Not verified (cover maps):** every factor and density is a starting value, none looked at in Unreal. The published dates of the three Megaplants rows (2026-11-06, copied from the other Megaplants listings, not read from their pages). Clover and the four rows with no scan id are off. Nothing was seen in a frame.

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

**Stopped, step 3 part 2 (2026-12-05, run):** branch `ground-plants`, worktree `.wt/gp3`. The fixture ran four times and has not proven the map drives the grass, so the lane stopped on the brief's three-tries clause. No site level was built and no site frame was taken. Two steers from the owner came during the run: leaves and grass first, then the lawn and rough grass only, the leaf litter as a switched experiment, the PCG groups and Megaplants parked. The code below follows them.

What ran, the fixture (`tools/site2sim-ue/probes/`, a flat 64 x 64 vertex landscape under `/Game/Sites/_probe/gp3_cover`, 1 m quads, 10 to 15 cm cubes as grass at 400 per 100 m2):

| Run | How | What the engine did |
|---|---|---|
| 1 | `uekit.py run --form editor` | No grass component in 240 s. Agent mode adds `-RenderOffScreen` (engine `AgentMode.cpp`), every window is hidden, so `UpdateSingleViewportClient` never reports a view and grass has no camera. PCG: 8 instances, 514 wanted |
| 2 | the kit's MCP editor (`uekit.py editor`, a real window), the probe over MCP | A `GrassInstancedStaticMeshComponent` appeared on the streaming proxy and `grass.DumpGrassData` listed grass data for 1 component, 1 grass type. Python read 0 instances. PCG: 0 instances on cover 0, but 33 and 70 kept against 514 wanted |
| 3 | as 2, with `keep_instance_buffer_cpu_copy` on | The grass phase timed out at 600 s still reading 0, then the editor crashed on `Assertion failed: CurrentWorld` while the Content Browser opened the probe level (the call stack is Content Browser and Slate input, the window was used from outside) |
| 4 | as 2, proven from a straight-down unlit frame (cubes as blobs) | The landscape covered only a quarter of the frame: `create_landscape` takes the landscape's centre, not its first vertex (`step_terrain.py` already says so). Everything else was placed a half landscape off, so no cube was in view |

Why Python cannot count grass: `UGrassInstancedStaticMeshComponent::AcceptPrebuiltTree` (`Runtime/Foliage/Private/InstancedGrass.cpp`) swaps the built instance buffer straight to the renderer and never fills `PerInstanceSMData`, so `get_instance_count()` is 0 whatever the variety says. The proof now reads frames: `cover_fixture_mcp.py` takes three straight-down frames (map a, map b before the flush, map b after `grass.FlushCache`), `cover_judge.py frames` finds each white cube as a blob, maps it to world cm and holds it to the map (no instance on cover 0, count within 30% of density times summed cover, the added texel shows only after the flush, and the same places read against the flipped map must fail). The landscape origin fix is in the probe, not run. Next try: `UEKIT_UPROJECT=<main>/ue/Site2Sim.uproject python tools/site2sim-ue/probes/cover_fixture_mcp.py .runs/gp3/fixture /Game/Sites/_probe/gp3_cover/gp3_cover`.

Python names, against [[Grass and Plants by Cover Map]]: every name the research gave took (`mapping_type` TCMT_XY, `custom_uv_type` LCCT_NONE, `mapping_scale`, `mapping_pan_u/v`, `mip_value_mode` TMVM_MIP_LEVEL, `const_mip_value`, `GrassInput` name and grass_type, the texture's `srgb`, TC_VECTOR_DISPLACEMENTMAP, TMGS_NO_MIPMAPS, TF_NEAREST, TA_CLAMP, `never_stream`; PCG `texture`, `use_absolute_transform`, `transform`, `color_channel`, `filter` BILINEAR, `PCGAttributeNoiseMode.ADD`, `point_extents`, `PCGSampleTextureSettings` with pins `Point` and `BaseTexture`). What differed:
- A plain `MaterialExpressionTextureSample`'s uv pin is `UVs`, not `Coordinates` (the ground step already wires `UVs`).
- The grass component sits on the `LandscapeStreamingProxy`, not the `Landscape` actor, and is a `GrassInstancedStaticMeshComponent` (a HISM subclass). Its instances cannot be read (above).
- "Use a running editor" is not enough: the kit's `run --form editor` is agent mode and grows no grass. The editor needs a window.
- `create_landscape` takes the centre.
- The surface sampler's default `point_extents` of 50 cm make its cells at least 1 m (`PCGSurfaceSampler.cpp`, the cell is at least twice the extents), so a rate over 1 per m2 is capped at 1 unless the extents shrink. The plant branch sets 5 cm (`PLANT_POINT_EXTENT_CM`). Runs 1 and 2's low PCG counts are explained mostly by the volume covering only the quarter of the landscape that the off-centre placement left, not proven.
- Wind: the pack drives it from its own parameter collection, read from the asset name tables: M_MS_Foliage calls `QMF_WindAnimation`, which reads `QMPC_GlobalFoliageActor` (Wind Direction, Wind Speed Plants, Wind Strength Plants, Wind Tiling Plants, Wind Noise Plants), plus a static switch `disable Wind Animation` and scalars `Local Primary Wind Strength`, `Local Secondary Wind Strength`. The pack's `BP_GlobalFoliageActor` (parent `/Fab/Actors/GlobalFoliageActor/BP_GlobalFoliageActor_UE5`) writes that collection. `step_wind.py` places one with the yaw and values in tuning and reads the collection back. Not run.
- `grass.FlushCache`: not proven either way (the fixture never saw grass to compare).

Built, all behind switches that are off (`tuning.py`):
- Rule rows (`land_use.json`, processed and validated on the package copy: `PASS validate hocking_hills - 56 checks, 51 passed`, 33,973 stored on the patch under the 62,500 cap): wood sorrel, swamp grass (the sedge stand-in), the Nordic rock moss cluster, the silvery glade fern, rough meadow grass, the new tall grass, two dead leaves, the two pale sandstone boulders and the mossy boulder `wfstcdnaw` for talus, the small stone and the pale rounded cobble for stream stones. Left out: the orange rock sandstones `rkvfg` and `rjeun`, the scruffy fern `rmasg`, the static bilberry, the near black cobble `ulftfeeiw`, and the mossy boulder on an orange skirt `we2rca0aw`.
- The steer's leaf litter: a twelfth group `leaf_litter`, grass type, on the forest floor, with the `litter` group's factors (closed canopy most, gaps least, thinner on steep and wet ground), packed into `cover_2.png`'s spare alpha. The three dead leaves scans moved to it, culled at 30 to 40 m. `litter` keeps the branches.
- Densities by footprint, starting values (in the rule file's `_about` too): a 60 cm clump covers about 0.3 m2, so one layer of full cover is about 3.3 per m2. The lawn clumps take 6 per m2 (1.8 layers, so no paint shows near the camera), the rough meadow tufts 4, the leaves 5 in all. Sizes stay at 0.8 to 1.2 of the scan, which is real size. `step_grass` records each mesh's measured size (`size_m_xyz`) so the numbers can be corrected from the real footprints. Not yet measured.
- `step_grass.py` reads `ground_cover`: one grass type per group in `GRASS_GROUPS` (lawn, rough_grass), plus `leaf_litter` when `GRASS_LEAF_LITTER` is on. The cover image is read through LayerCoords at the vertex count with a pan of half a texel, on the shared clamp sampler (the ground material's sampler count does not grow), channel alone into the pin. Varieties get WPO off past 20 m, rigid shadow cache, no dynamic shadow.
- The plant branch (`scatter_input_cover_maps.py`, `scatter_branch_ground_plants.py`, helpers in `scatter_graph.py`, `cover_rules.py` pure): parked, `SCATTER_PLANTS` off. When on it replaces `clusters_on_trees` and `rocks`.
- The judge: `cover_judge.py` (pure, tested) and `scatter_judge.py`'s cover rule (no instance on cover 0, count within 15% or 3 binomial spreads of rate times the map summed over the patch), used by `s2sue check` when the plant switch is on. `s2sue frames` takes `--settle-frames`, and the frames session sets two grass cvars.
- Poses: `poses/hocking_hills_plants.json` (the four scatter poses and eight new: lawn, dry ridge, mesic cove, cliff foot looking at the wall, stream bed, lawn edge, the lawn from 60 m, the patch from 60 m), `hocking_hills_lawn.json` (the steer's set), `hocking_hills_litter.json`. Made by `probes/make_plant_poses.py` from the cover maps.

Seams: the placement rule is the pure `cover_rules.py`, the map read is `cover_maps.py`, each route is one step or branch file, every number is in `tuning.py` or the rule file. A leaf litter made in the ground material (parallax) replaces the `leaf_litter` group by turning its switch off.

**Not verified:** that the cover map drives a grass pin, its place, its count, and `grass.FlushCache`. Every PCG count. Any site frame, colour agreement between grass meshes and the ground under them, video memory, wind on screen. The densities against measured footprints. Megaplants were not started.

**Run 2, the fixture and the lawn (2026-12-05, run):** branch `ground-plants`, worktree `.wt/gp3`, the main checkout's project. The owner's steer of the day: no random spread, each region covered by a landscape-level technique, so the lawn and rough grass go through the landscape grass system and everything else waits.

*The fixture, proven by frames.* `probes/cover_fixture_mcp.py` in the kit's windowed editor: the 64 x 64 landscape (first vertex now on the origin), unlit grey ground and unlit white 15 cm cubes as the grass, so a lit frame reads the same with no light. Map a has the block at rows 10 to 13, columns 40 to 43 (x 40 to 43 m, y 10 to 13 m). Map b moves it to rows 40 to 43, columns 12 to 15. `cover_judge.py frames` finds the grass pixels against the grey (brighter than halfway from the median to the brightest), takes their box in world metres and each cube's place.

| Proof (first try, run 2 of the driver, run 1 died on a shader compile blocking the tools) | Result |
|---|---|
| map a: 57 cubes, want 64 (4 per m2 x 16 vertices), 0 on cover 0, the grass box within 1.2 m of the block's | PASS |
| the same frame read against map a flipped (true FAIL) | fails: 57 of 57 on cover 0, box off by 40.6 m |
| the same frame read against map a moved 3 quads east (true FAIL) | fails: 35 of 57 on cover 0, box off by 3.8 m |
| map b imported, no flush, 30 s later | the 57 cubes still on the old block (the grass maps keep the old texture) |
| map b after `grass.FlushCache`: 53 cubes, want 64, 0 on cover 0, box ok | PASS |
| no cube left on the old block after the flush | PASS |

The box tolerance is one quad plus 20 cm of cube, not the half quad the brief named: the engine lerps the weight between the four vertices (`LandscapeGrass.cpp`, the bilinear sample), so cover reaches a full quad past the last vertex. `grass.DumpGrassData -full` printed 1 landscape actor, 1 proxy (`LandscapeStreamingProxy_0_0_0`), 1 component, 1 grass name (`probe`), 1 grass type (`LGT_probe`), height data 8 KB, weight data 4 KB. Grass after the flush: none at 6 s, all of it at 12 s, the same count at 19 s (60 run-up frames a shot). Frames: `.runs/gp3/frames/fixture_grass_map_a.png`, `fixture_grass_map_b_before_flush.png`, `fixture_grass_map_b_after_flush.png`, sheet `.runs/gp3/sheets/fixture_map_a_vs_map_b.png`.

*The working recipe for grass in the editor:*
1. The kit's windowed editor (`uekit.py editor`), never `run --form editor` (agent mode renders off screen). Its viewport draws only when asked, so `s2sue frames --grass-wait-sec` makes it realtime, sets it on the pose, and counts the landscape proxies' grass components every 5 s until three counts agree, then waits 45 s for the grass textures (`grass_stream_sec`). On the site the count held (112 to 195 components) within 11 to 73 s a pose.
2. A changed cover map needs `grass.FlushCache`: re-import alone leaves the old grass. After the flush the grass was back in 12 s on the fixture. No recompile or reload was needed (the driver's fallbacks never ran).
3. Take grass frames through the `view_state` route (a scene capture with Lumen and a set exposure). The `main_view` route drew the near grass as flat grey or black cards with no cut-out at the lawn pose in five runs, after waits of 20 s to 10 minutes and with a 2500 MB texture pool, while an unlit scene capture of the same pose drew it right. The cause was not found. The scans are not Nanite, masked two-sided foliage on LOD 0 and 1 and a billboard on LOD 2 (`probes/grass_mesh_facts.py`), and each session the engine sets their instanced mesh usage flag again, since the Fab content is not saved.

`s2sue build --tuning '{"SCATTER_GRASS": true}'` builds with a switch on while `tuning.py` keeps it off (`tuning_override.py`, a name tuning does not have or a value of another type fails the build). `s2sue frames --cvar 'grass.Enable 0'` takes the before frames on the same level. `--out` is now made absolute: the editor took a relative folder from the engine binaries (the first before frames landed there and were moved back).

*The lawn.* `/Game/Sites/hocking_hills_plants/hocking_hills_plants`, steps terrain, light, start, ground material and grass, no trees and no lane 2d scatter (the owner's steer is no random spread), the grass switch on for `lawn` and `rough_grass`. Build: `PASS s2sue build (82.0s)`, the grass step 4.5 s. Measured mesh sizes (`size_m_xyz`): the three grass clump scans 0.60 to 0.68 by 0.58 to 0.75 m, 0.21 to 0.26 m tall. Tall grass 0.6 to 1.7 m wide, 0.9 to 1.1 m tall. Meadow grass 0.5 to 1.1 m wide, 0.5 to 1.7 m tall. Wild tall grass 0.5 to 1.0 m wide, 0.6 m tall. On the grass paint (over 0.5), lawn cover reads 0.19, 0.53, 0.77, 0.93, 1.0 at the 5, 25, 50, 75 and 95th percentiles, rough grass 0.04 to 0.21.

| Round | Change | Eye height, the lawn | 60 m up | The lawn edge at 1.7 m |
|---|---|---|---|---|
| 1 | as the rule file had it: clumps 6 per m2 (2 a mesh, 3 meshes), rough grass 6 per m2 over three classes, all culled 50 to 100 m | not yet: the clumps stand apart and the paint shows between them within 20 m (grass pixels 51% of the lower half) | not yet: dark specks, and the grass stops at the 100 m cull in a visible line | not yet: same gaps, the grass stops cleanly at the paint edge |
| 2 | clumps 15 per m2, a starting value set by looking (the rule file's `_about` says why) | works for cover: no bare paint within 20 m that I can see, grass pixels 74% of the lower half. Not yet for colour (below) | not yet: unchanged, dark specks inside 100 m and nothing past it | works for cover, the grass stops at the forest floor's paint edge. Not yet for colour |

The golden gorge fixture's `expected/unreal/build.json` was remade for round 2: only the clumps' density and their expected count on the site (5 to 12) moved. Round 3 was not run, for time. Sizes stay the scans' own (0.8 to 1.2 of real size, the clumps 21 to 31 cm tall, the tall grasses up to 1.3 m). The cull stays 50 to 100 m (the scatter section's values, starting values): at eye height the end of the grass is past the field, from 60 m up it is a visible line, and the far grass reads as dark specks, which looks like the scans' billboard LOD, not checked. Frames: `.runs/gp3/frames/<pose>__before.png`, `__after_r1.png`, `__after_r2.png` for `plants_eye_lawn`, `plants_above_lawn_60m`, `plants_eye_lawn_edge`. Sheets, before left and after right: `.runs/gp3/sheets/r1/` and `.runs/gp3/sheets/r2/`.

*Colour, measured only* (`probes/grass_colour.py`, the grass pixels are the ones the grass changed in the lower half of a before and after pair, brightness the rec. 709 luma of the 8 bit values, saturation hsv). The meshes are not tinted: the ground layer is being calibrated on its own lane.

| Pose, round 2 | Grass meshes, brightness and saturation | Ground under them | Grass over ground | Forest floor beside |
|---|---|---|---|---|
| lawn at eye height | 139.6, 0.574 (rgb 150, 144, 67) | 98.9, 0.771 (rgb 90, 109, 26) | brightness 1.41, saturation 0.74 | (no forest floor in the box) |
| lawn edge | 137.2, 0.574 (rgb 149, 141, 66) | 89.9, 0.784 (rgb 84, 99, 22) | brightness 1.53, saturation 0.73 | 23.7, 0.737: the grass is 5.8 times as bright, saturation 0.78 |

Round 1 read the same (brightness 1.36 and 1.48, saturation 0.77 and 0.74). So the meshes are brighter, yellower and less saturated than today's green ground: they do not add saturation, but they add brightness, and the step from the lawn to the dark forest floor grows from about 3.8 to 5.8 times. The scans are dry grass. Nothing was tinted.

*Video memory* (nvidia-smi every 2 s over each frames run, the whole card, the editor included): peak 6,080 MiB with the grass on (round 1, view_state, three lawn poses), 5,947 MiB in round 2, 5,998 MiB with `grass.Enable 0` on the same level and poses. About 1,300 MiB with no editor. So the lawn grass costs under 100 MiB on the card at these poses, and the whole run stays under the 7,800 MiB stop. The poll covers the whole run, the lawn pose is inside it, not measured alone.

*The leaf litter, one pair, not tuned.* Built with `{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true}` (`PASS s2sue build (77.6s)`), frames through `view_state` at the two forest floor poses of `poses/hocking_hills_litter.json` against the grass-off frames of the same level. The grass components held at 195 within 73 s. Not yet: the leaves cover the floor near the camera and give it relief, but they stop in a visible line at the 30 to 40 m cull, some lie on the gravel path (the forest floor paint reaches under its edge), and they read far brighter than the ground under them.

| Pose | Leaves, brightness and saturation | Ground under them | Leaves over ground |
|---|---|---|---|
| forest floor | 116.7, 0.655 | 20.2, 0.722 | brightness 5.78, saturation 0.91 |
| mesic cove | 115.1, 0.579 | 41.6, 0.517 | brightness 2.77, saturation 1.12 |

Video memory over the litter run: peak 6,105 MiB. Frames `.runs/gp3/frames/scatter_eye_forest_floor__after_litter.png`, `plants_eye_mesic_cove__after_litter.png`, sheets `.runs/gp3/sheets/litter/`. The level was then built again with the lawn and rough grass only, so it is left with the litter off.

**Not verified (run 2):** the main view route's black and grey cards (cause not found). The grass in a packaged game (the grass maps would need baking). The far grass as billboards (the dark specks are a guess). Density 15 at other lawns than the two poses, and any count of grass instances (python cannot read them). Video memory at the lawn pose alone. Round 3 and the cull distance tuning. Wind on screen. The `s2sue check` read-back of this level (not run, the grass is not stored).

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

**Done, step 4 part 1 (2026-12-05, run):** branch `ground-cover`, pipeline only. `score_cliff_foot.py` and `score_channel.py` are two new derived layers, `layers/cliff_foot.tif` and `layers/channel.tif` (0 to 1, float32, recorded in site.json like the four scores). The cliff foot is 1 minus the distance to the nearest cliff cell over 25 m, kept only on cells lower than that cliff cell. The channel reuses `moisture.py`'s sink fill and multiple flow direction on a 2 m grid, a cell is channel from 2 ha of catchment, 1 falling to 0 over 4 m, held to 0 beyond 40 m of a mapped flowline or waterbody (no lines, no channel). The model takes `fields` on a group: three factors at the field's 0, 0.5 and 1, linear between, `ground_cover.py` is version 2. The four groups and nine class rows are in the rule file with the numbers of the table above (a group with no `light` or `wet` in the table has 1, 1, 1). The classes reuse the installed scans of the scatter rows under new names (`talus_boulder`, `talus_rubble`, `apron_rubble`, `apron_mossy_stones`, `apron_pebbles`, `stream_pebbles`, `stream_mossy_stones`, `litter_leaves`, `litter_branches`), branch `ground_plants` so they count as stored. build.json is 0.10.0: each group has a `fields` object, and the schema's version pattern takes two digits. `unreal/cover_2.png` holds talus_apron, stream_stones, litter and a spare. Two checks (`scores.cliff_foot`, `scores.channel`), each with a fault that fails once. The 7 old groups' maps are unchanged to the step, tested on random inputs and on the real site (old and new `cover_0` and `cover_1` differ by 0). On the real site: `PASS gate all - 899 tests`, and `PASS validate hocking_hills - 56 checks, 51 passed`.

Measured on the real site (one pixel is 1 m):

| Field | Over 0 | Over 0.5 |
|---|---|---|
| cliff_foot | 7.30% | 4.55% |
| channel | 2.40% | 1.36% (cells of value 1: 0.78%) |

The channel's mean offset from the mapped flowlines: the channel's centre cells lie 21.5 m from the nearest mapped line on average (median 15.3 m), and the mapped lines lie 43.2 m from the nearest channel on average (median 12.2 m). A few of the 20 mapped lines run on ground with under 2 ha of catchment, so the second mean is pulled out by them. The lines and the lidar terrain disagree by tens of metres, as [[Known]] says.

| Group | Mean cover | Share over 0.5 |
|---|---|---|
| talus_near | 0.028 | 2.7% |
| talus_apron | 0.040 | 4.1% |
| stream_stones | 0.010 | 1.0% |
| litter | 0.582 | 75.2% |

| Class (all enabled) | Density at cover 1 per m2 | On the 256 m patch | On the whole site |
|---|---|---|---|
| talus_boulder | 0.02 | 26 | 2,262 |
| talus_rubble | 0.15 | 192 | 16,963 |
| apron_rubble | 0.1 | 122 | 16,206 |
| apron_mossy_stones | 0.1 | 122 | 16,206 |
| apron_pebbles | 0.3 | 367 | 48,617 |
| stream_pebbles | 0.5 | 575 | 20,239 |
| stream_mossy_stones | 0.15 | 172 | 6,072 |
| litter_leaves | 0.15 | 2,618 | 355,081 |
| litter_branches | 0.05 | 873 | 118,360 |

The four groups add 5,067 stored instances on the patch, 3,491 of them litter. All enabled classes now put 25,459 on the patch (the step 3 classes read 20,392 against 19,870 before, since the moisture change). The cap rose from 50,000 to 62,500, which is 2.5 times what the four add, the same headroom the first cap had.

**Looking at it:** pictures are `.runs/lying/fields_and_groups.png` (the whole site, six panels) and `.runs/lying/crop_cliff_meets_stream.png` (a 300 m crop at 1 m where a long cliff meets a stream, 8,510 cliff cells and 2,838 channel cells in it). The talus sits on the floor side of every wall and falls off with distance. Not one cell of cover for `talus_near` or `talus_apron` is on ground that is not lower than its nearest cliff cell (the sum is 0.0000 of the total). The channel runs down the valley floors and the gorge, and it is thin along the gorge and wider on the lake's flat. The mapped blue lines sit beside it, 15 m or more in most of the crop, and one runs over the cliff face. Cliff foot also lights a few hollows near a wall (a round bowl in the crop), since the floor of a hollow is lower than the cliff cell beside it. Litter covers three quarters of the site over 0.5, that is the forest floor at its default, so it is the biggest count of the four and its density is the one to look at first in Unreal.

**What changed from the table:** the starting numbers were kept. The class densities are mine (the scatter rows' densities are for the old scatter graph, 0.0005 boulders per m2 would put nothing under a wall), starting values, none looked at in Unreal. `unreal.cover_shows` leaves out a group whose named field is 0 over the whole site: the 126 m gorge fixture is smaller than a 2 ha catchment and has no channel. The fixture's expected files, `site.json`, `build.json` and `ATTRIBUTION.md` were remade and the two new layers added. The size limit on the fixture went from 1.2 to 1.3 MB.

**Not verified (step 4 part 1):** nothing seen in Unreal. Every number is a starting value. The channel reads 2 ha of catchment on one site only, and the fixture is too small to test the channel on a real stream. The class densities are guesses. The pre-push hook was not run.

## Scope, if A is picked

1. **Pipeline:** a `ground_plants` section in the rule file (lane r1's pattern): rows of plant, asset, paint layers, moisture classes, density per m2, canopy response, scale range, slope limit, cull distance. The moisture layer in the default path. Checks: every row's asset is listed with source, date and license, and the densities add up per layer.
2. **Grass types:** `step_grass` reads the new rows, one grass type per paint layer, moisture as a weight input to the material. Switch on by default after the owner's look.
3. **PCG branch** `scatter_branch_ground_plants.py`: a surface sampler on `forest_floor` and `grass`, filtered by moisture class and canopy, on the patch.
4. **Measure** on the 8 GB card: video memory, and instances per patch. Stop over 7.8 GB.
5. **Frames** from `poses/hocking_hills_scatter.json` and two new close poses, one on a dry ridge, one in a mesic cove. To the owner before anything merges.

## Not in this lane

Shrubs over 2 m and the sub-canopy layer (S3, S10). Mosses on cliff walls and recess caves (the gorge wall route), unless pick 5 takes them. Plants grown with PVE for the gaps. Wind on grass types.
