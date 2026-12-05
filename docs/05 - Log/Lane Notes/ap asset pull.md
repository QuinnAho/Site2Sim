---
updated: 2026-12-05
lane: ap
branch: asset-pull
worktree: .wt/ap
status: part 2 run for real 2026-12-05 (steps 1 to 6). 30 listings installed, 1.26 GB. Stage level and five frames done, judged by eye
---
# Lane ap: the asset pull

**The ask:** D-060. The owner wants great improvements in how assets are pulled from Quixel to make the best scenes. Free Quixel only (D-040).

## What exists

Read on 2026-12-05. The recipe is [[Fab Asset Pull]].

- **Today's way:** an agent searches Fab by keyword, installs three per group by title, frames them on a flat plane and picks by eye ([[x2c megascans ground surfaces]], [[x2d megascans ground scatter]]). The scripts were one-offs under `.runs/` and are not in git. A title does not tell the look: three "forest" picks came out desert red.
- **Where a pick lives:** a row in `pipeline/src/site2sim/rules/land_use.json` (scan id, title, listing, published date). The build finds a scan by the folder its id ends in and fails with the listing's link when it is missing (`scatter_rules.missing_message`).
- **What a fresh project needs today:** someone to read those errors and install each listing by hand. No one command does it.
- **Known before any download** ([[Fab Asset Pull]], sections 1 and 7): category, tags, the scan area in the description, the license and AI flags, and from the first install call the scan id and the tiers. The 4K tier is the one with a height map.
- **Never measured:** any pick's albedo, tiling or colour fit.

## The shape

Two verbs in a new generic kit, `tools/fab-kit/`. Editor calls go only through `uekit mcp`. Site2Sim's own data sits in `tools/site2sim-ue/assets/`.

| Verb | What it does |
|---|---|
| `pull` | Reads the catalogue and the listings a rule file names, installs what the project lacks, waits for the editor's done line, saves twice, checks the folders, and reports any new top-level content folder. Run twice, the second run changes nothing |
| `scout` | For each need: search every page (free, Quixel sellers, type, category), read details of the survivors, rank by numbers, read the scan id and tiers from the first install call, install the top few, measure them, and write a ranked table with the reasons |

**Data files:**
- `needs_<site>_<topic>.json`: one row per need. The paint layer or plant group it serves, the listing type, query words, wanted and unwanted tags, the region family, the least scan size, an albedo band where a source gives one, the tier, and how many to install.
- `catalogue.json`: one row per pulled asset. Listing id, title, seller, scan id, folder name, tier, kind, license and the free flag, the AI flags, the published date, the pulled date, and the measures. No local paths. This is the record of source, date and license for every asset the default path uses.

**The rank, in order:** hard filters first (free on both tiers, not a limited-time offer, not AI generated, a Quixel seller, scan size at least the need's). Then a score: wanted tags and region family up, unwanted tags (desert, tropical, snow and the like) down, category match, texel density. After install the measures decide: mean albedo inside the need's band, colour distance between the layers of one set, and how visible the tiling is.

## Part 1: the offline core (no Unreal)

1. Pure functions with tests, one file per concern: `parse_scan_area`, `scan_id_from_filename`, `tier_files`, `hard_filter`, `score`, `rank`, `plan_installs(catalogue, on_disk)`, `batch(installs, 15, pause)`, `mean_albedo` (linear), `delta_e` (CIEDE2000), `tiling_score` (the highest autocorrelation peak outside a 5 percent window at zero lag).
2. Small fixture replies cut from `.runs/x2c` and `.runs/x2d` (a search page, 6 details, a first install call), under `tools/fab-kit/tests/fixtures/`. Public listing facts only.
3. The two verbs against a session object, with a fake session in the tests (the kit's `tests/fakes.py` pattern) and a `--dry` that prints the plan and touches nothing.
4. The catalogue seeded with every scan the rule file already names (7 surfaces, 13 scatter classes), so `pull --dry` on a project that has them all plans 0 installs.
5. The first needs file, `needs_hocking_hills_ground.json`: the plants of [[Ground Plants Library]] that are not installed (the ferns, wood sorrel, violet wood sorrel, sedge, moss clusters, wild grass), leaf and twig litter, sandstone talus in three sizes, stream cobbles, a mossy forest floor surface, a damp mud surface and a dirt trail surface.
6. The kit's tests join the gate (`tools/gate.json`). One true PASS and one true FAIL per measure: a flat grey image against a repeated square for the tiling score, a known Lab pair for the colour distance.

## Part 2: the real run (Unreal, after part 1 is merged)

1. `pull --dry`, then `pull`, in the owner's project: expects 0 installs.
2. Prove the texture read on one installed surface: export its base colour and height from the editor to a scratch folder and measure them.
3. `scout` on the needs file. Installs in batches of 15 with a pause. Caps: 40 details per need, 3 installs per need, 4 GB in all.
4. Measure every installed surface, the 7 picked ones too, and write the table here: mean albedo against the band, tiling score, colour distance to the forest floor pick.
5. Fill the scan ids into the cover rows of [[gp ground plants]] step 3 and the catalogue. A data change.
6. A stage level with each new plant, rock and litter piece in a row beside a 1 m cube, under the light preset, and one frame per group. If time allows.

## Checks

- The gate, with the kit's tests in it.
- `pull` twice changes nothing. A catalogue row without source, date or license fails.
- After any install: `git status` shows no untracked file under `ue/Content`.
- Video memory under 7.8 GB, and no editor left running.

## Not in this lane

Changing a pick the build already uses (a new pick goes to the owner with frames). Anything paid. Decals and atlases, which the research could not find a listing type for. Using the aerial image's colour as a score: the research says it keeps D-022 as a tie-break, and it is the owner's call. Packaging the kit for other projects.

## Reuse check

The Fab toolset does the search and the install. scikit-image has CIEDE2000 (`skimage.color.deltaE_ciede2000`) but is not a dependency: the formula is about 40 lines of numpy, and a test holds it to published pairs. No library function was found for the tiling score, so it is `numpy.fft`.

## Seams

A need is a row. The rank's weights are data in the needs file. Each measure is one pure function, so a better tiling measure replaces one file. The session object is the only thing that talks to the editor, so a later route (the Fab web API, another asset store) replaces it and keeps the verbs.

## Stop clause

Stop and report if the toolset asks for a sign-in, if an install needs a click, if Fab answers "too many requests" three times in a row, if a download passes 4 GB in all, or if video memory passes 7.8 GB.

## Part 1 result

Built 2026-12-05 on branch `asset-pull`, offline, no editor.

- **The kit:** `tools/fab-kit/`. One file per concern: `fkscan` (scan area, scan id, tier files), `fkrank` (hard filter, score, rank), `fkplan` (install plan, batches, folders on disk), `fkmeasure` (linear mean albedo, CIEDE2000 in numpy, tiling score), `fkverbs` (pull, scout), `fksession` (the real editor session, the only code that talks to the editor), `fabkit.py` (the command line). Weights, tier sizes, region words, caps and pauses are data in `tuning.json`.
- **Data:** `tools/site2sim-ue/assets/catalogue.json` (20 rows, every scan the rule file names, each with source, license and published date, no local paths) and `needs_hocking_hills_ground.json` (13 needs, 3 installs at most each, surfaces at the 4K tier for the height map).
- **Measures:** CIEDE2000 matches 15 published Sharma, Wu and Dalal pairs to 4 decimals. Tiling is the circular autocorrelation peak outside a 5 percent window (the 2 x 2 copy is implicit in the circular form). Flat grey scores 0, a repeated square 1, noise under 0.15. Albedo takes the sRGB curve off first (half black, half white reads 0.5).
- **Run it, dry** (from the worktree root, `--content` is the project's Content folder):
  - `python tools/fab-kit/fabkit.py pull --dry --content <Content>` prints the plan and changes nothing.
  - `python tools/fab-kit/fabkit.py scout --dry` lists each need's queries and install cap and makes no editor call.
  - Both end on `PASS|FAIL fabkit <verb> (time) - note` and leave a record under `.runs/`. `scout --no-install` searches, reads and ranks without installing.
- **Proof:** `pull --dry` against a Content folder that holds every pack plans 0 installs. With one surface folder removed from a copy it plans exactly 1. The catalogue check has a true FAIL for a missing source, license, date, a local path and a duplicate listing.
- **Gate:** `PASS gate all (136.7s) - 833 tests, 15 skipped, lint clean`, exit 0. A `fabkit` step joined the `all` verb. One of the skips is the fabkit test that reads a real Content folder: it runs when `S2S_PROJECT_CONTENT` is set, and was run once with it set and passed.

**Not verified** (all of it needs an editor): every Fab toolset call from the real session (tool names and argument shapes are copied from the old one-off scripts), the wait for an install by the asset registry or the `Fab workflow completed` log line, the save through `save_directory('/Game/Fab')` (a new top-level folder outside `/Game/Fab` would not be saved), the backoff against a real 429, the file names of plant and scan installs beyond the ones in the old run folders, and the texture export (`export_base_color` returns nothing yet, so scout measures nothing: that is part 2 step 2). The rank weights are first guesses, untested against real search results.


## Part 2 result

Run 2026-12-05 on branch `asset-pull`. The editor was the owner's project, joined over MCP and started and stopped with the main kit. No sign-in was asked for, no 429 came, video memory peaked at 5.2 GB.

**What ran**
- `pull --dry` and `pull` on the owner's Content folder: 0 installs planned, the real session joined. A second dry run after the installs: still 0.
- Texture export: an editor script (`AssetExportTask`, one png per map) wrote the base colour (`_B`) and height (`_H`) of a folder into `.runs/ap/tex/`. It worked first try. Numpy measures the png. The 7 build surfaces, then every new surface, were measured.
- Scout on all 13 needs, no installs (11 min): 2,351 search hits in all (listings repeat across needs), 40 details read per need, the first install call of each top pick for its scan id and tiers. Every raw reply is saved under `.runs/ap/raw` (and `raw_c1`, `raw_c2` for the install runs), and `scout --replay DIR` ranks from them with no editor.
- Installs in two editor sessions of 14 and 10 minutes: 30 picks, 29 new folders, 1.26 GB. Saved twice after each need. `git status ue/Content` in the main checkout shows nothing untracked, and no new top-level content folder appeared.

**What reality changed in the kit**
- The editor refuses editor tools while it runs a slow task (shaders after a start). The session now waits and asks again, up to 10 minutes.
- Megaplants (seller `o-ka9q9jay7xxv6ats7x2j89t7gskfk9`) is searched too, one pass per seller. All 44 Megaplants listings offer only the `unreal-engine` format (UE 5.8 packs), and a gltf install call on one answers "Not found". The rank now rejects a listing whose formats lack the kit's install format, so none of them is picked. Installing them is its own piece of work (a different folder layout and call, see [[Fab Asset Pull]] section 2).
- The pre-rank on the search reply (title words, category, rating) now runs before the 40-detail cut. Install folders are named from the listing title. A listing that will not download is a row in the table, not a stop. A later need sees what an earlier one installed, so no listing installs twice.
- Added a weight for a wanted word in the title (a wanted word only in the tags tied "Bilberry" with "Wood Sorrel"), and a few unwanted words on the grass and sandstone needs (kikuyu, african, shrubland, australian).
- One mistake in the first guess: a surface already on disk at Mid (Forest Path, scan `vl4lccvn`, folder `gravel_a_vl4lccvn`) did not get a High folder from the High install. Its row stays Mid and has no height measure.

**Ranked picks per need** (score, after the title weight; all reasons are in `.runs/20261205T203937565469Z-fabkit-scout/scout.md` and the two install runs)

| Need | Picks, best first | Why |
|---|---|---|
| ferns | Silvery Glade Fern 10.5, Fern 8.5 (Bracken Fern is in the catalogue already) | tags Temperate, Forest, Deciduous |
| wood_sorrel | Wood Sorrel 8.5, Bilberry 6.5 | a title match. Bilberry is a shrub, a stand-in |
| sedge | Swamp Grass 7.5 | the only one with a Sedge tag |
| moss_clusters | Nordic Forest Cluster Rock Moss 14.5, Mossy Forest Boulder x2 13.5 | Damp, Mossy, Forest tags |
| wild_grass | Rough Meadow Grass 9.5, Tall Grass, Tufted Grass 8.5 | Kikuyu Grass (a warm lawn grass) won the first rank and was pushed down by data |
| leaf_twig_litter | Dead Leaves x3 10.5 (one already in the catalogue) | Debris, Leaves, Forest |
| sandstone_talus_small / medium | Rock Sandstone x4 9.5 | the same four listings for both, scan size is not in a 3D description, so small and medium cannot be told apart by the rank |
| sandstone_talus_large | Sandstone Boulder 9.5, 8.5, 8.5 | two installed, the top one is already in the catalogue |
| stream_cobbles | Small Stone 10.5, Rounded Cobble x2 8.5 | River, Cobble, Pebble tags |
| mossy_forest_floor | three Mossy Forest Floor 14.5 | a tie on the words, the measures below decide |
| damp_mud | Gravel and Mud 12.5, Damp Mud Floor 11.5 (Soil Mud is in the catalogue) | |
| dirt_trail | Forest European Broadleaf Ground Dirt Fine and Rough 13.5, Forest Path 12 | |

Plainly wrong top picks: none came out desert, tropical or snow once the unwanted words were data. Two to watch: Wood Sorrel carries a Jungle tag, and Rounded Cobble `ulftfeeiw` measures near black (0.017), which may be a dark scan or a wrong map, so look at a frame first.

**Measures** (mean linear albedo of the base colour, tiling score 0 to 1, CIEDE2000 to the forest floor pick `forest_floor_a_ulzoadon`)

| surface | tier | mean albedo | tiling | dE | used by |
|---|---|---|---|---|---|
| forest_floor_a_ulzoadon | mid | 0.0186 | 0.029 | 0 | forest_floor |
| grass_b_oilpq0 | mid | 0.0759 | 0.016 | 24.1 | grass |
| bare_soil_c_sgekddoa | mid | 0.0555 | 0.323 | 12.7 | bare_soil |
| rock_b_wgoradh | mid | 0.083 | 0.028 | 14.5 | rock |
| gravel_b_tkbhfjyaw | mid | 0.1868 | 0.015 | 28.6 | gravel |
| asphalt_b_tkjlddjcw | mid | 0.0253 | 0.142 | 4.4 | asphalt |
| water_bed_b_peDhI20 | mid | 0.0279 | 0.251 | 5.8 | water_bed |
| mossy_forest_floor_umslfbsg | high | 0.0266 | 0.012 | 5.5 | new |
| mossy_forest_floor_vlsqeips | high | 0.0279 | 0.073 | 14.6 | new |
| mossy_forest_floor_vbijbhgg | high | 0.0361 | 0.023 | 7.2 | new |
| gravel_and_mud_sgeifaha | high | 0.0352 | 0.756 | 7.3 | new |
| damp_mud_floor_uhrnaellw | high | 0.0641 | 0.020 | 14.1 | new |
| forest_european_broadleaf_ground_dirt_xlpnffacc | high | 0.0443 | 0.013 | 9.0 | new |
| forest_european_broadleaf_ground_dirt_xlpiabx | high | 0.0518 | 0.017 | 10.8 | new |

- **The albedo band is the wrong yardstick.** The need's band (0.15 to 0.18, a forest canopy value from the albedo table) fails for all three mossy floors, and so does the forest floor already in use (0.019). Megascans base colour is de-lit, so a dark leaf-litter scan reads far below a measured scene albedo. Use the albedo only to compare scans with each other. The band should go, or be rebuilt from the picks the owner likes.
- **Tiling:** the repeat is visible in `gravel_and_mud_sgeifaha` (0.76), clearly in `bare_soil_c` (0.32) and `water_bed_b` (0.25). Everything else is under 0.15. Plant and scan textures score high (0.2 to 0.8) because they are atlases of leaves, so the tiling score means nothing for them and is only stored.
- **Which surface where:** mossy forest floor `umslfbsg` (closest to the floor already in use, flat in tiling, lowest repeat). Damp mud `uhrnaellw` (the other mud repeats). Dirt trail `xlpnffacc` (fine, closest in colour, widest height range 0.49 to 0.90, so the most relief for the height blend). `vlsqeips` is the greenest, a possible moss patch layer.

**Which piece for which group** (by measure, then checked against the frames below)
- Ferns and low cover: Silvery Glade Fern and Fern. Wood Sorrel for low forbs. Swamp Grass for the stream edge. Bilberry as a low shrub.
- Wild grass: Rough Meadow Grass and Tall Grass. Tufted Grass atlas reads bright (0.35), look before use.
- Litter: Dead Leaves `rbrka` and `rbtnz`.
- Talus: Sandstone Boulder (muted tan, Lab a 1.5) for medium and large, Rock Sandstone `rkwcX` and `rlbfO` (milder) for small. `rkvfG` and `rjEun` are the most orange (Lab a 23 to 27), a desert risk against the forest floor.
- Cobbles: Small Stone (neutral grey, 0.146). Rounded Cobble `ulfubbliw` is pale (0.36).
- Moss: Nordic Forest Cluster Rock Moss as the ground moss, Mossy Forest Boulder as moss on rock.

**New pieces for the ground lane** (type, scan id, folder under `Fab/Megascans/<Plants|3D|Surfaces>/`, listing prefix)

| Piece | Kind | Scan id | Folder | Listing |
|---|---|---|---|---|
| Silvery Glade Fern | plant | xf5lebcqx | silvery_glade_fern_xf5lebcqx | 981de672 |
| Fern | plant | rmasg | fern_rmAsg | bc67dbc4 |
| Wood Sorrel | plant | wcwmchzja | wood_sorrel_wcwmchzja | c30ed226 |
| Bilberry | plant | wmqlahuqx | bilberry_wmqlahuqx | 0fe0b0f0 |
| Swamp Grass | plant | tefocd1r | swamp_grass_tefocd1r | 528ba6d3 |
| Rough Meadow Grass | plant | skfjj | rough_meadow_grass_skFjJ | 82b4a272 |
| Tall Grass | plant | rbela | tall_grass_rbEla | cce05344 |
| Tufted Grass | plant | tdcnfcdr | tufted_grass_tdcnfcdr | 0b787346 |
| Dead Leaves | plant | rbrka | dead_leaves_rbrkA | 18413375 |
| Dead Leaves | plant | rbtnz | dead_leaves_rbtnZ | 8cc80963 |
| Rock Sandstone | 3d | rkvfg | rock_sandstone_rkvfG | 487c351c |
| Rock Sandstone | 3d | rjeun | rock_sandstone_rjEun | 66f241e5 |
| Rock Sandstone | 3d | rkwcx | rock_sandstone_rkwcX | df267342 |
| Rock Sandstone | 3d | rlbfo | rock_sandstone_rlbfO | c2c72033 |
| Sandstone Boulder | 3d | vmkicft | sandstone_boulder_vmkicft | 49944d4a |
| Sandstone Boulder | 3d | vmkicct | sandstone_boulder_vmkicct | 5cffab4f |
| Small Stone | 3d | ujjkdhwiw | small_stone_ujjkdhwiw | 22ca9859 |
| Rounded Cobble | 3d | ulfubbliw | rounded_cobble_ulfubbliw | 06b63e03 |
| Rounded Cobble | 3d | ulftfeeiw | rounded_cobble_ulftfeeiw | 12e6af12 |
| Nordic Forest Cluster Rock Moss | 3d | tixkdaafa | nordic_forest_cluster_rock_moss_tixkdaafa | d1d80f44 |
| Mossy Forest Boulder | 3d | we2rca0aw | mossy_forest_boulder_we2rca0aw | 0035d6b5 |
| Mossy Forest Boulder | 3d | wfstcdnaw | mossy_forest_boulder_wfstcdnaw | 8cf6b5fa |

Surfaces, each at High with a height map: the seven rows in the measure table marked new. The catalogue (`tools/site2sim-ue/assets/catalogue.json`) now has 50 rows: the 20 the build uses and 30 new ones with `used_by` empty, each with source, license, published and pulled dates, scan id, folder and measures.

**Frames** (step 7). Level `/Game/Sites/_stage/ap_pieces` (ignored by git with the other generated levels), a row of pieces beside a 1 m cube on a flat plane, sun and sky of the old frame runs (not the project's light preset). Frames: `.runs/ap/frames/{ferns_forbs,grasses,litter,rocks_small,rocks_large}.png`. A coarse look, one variant (VarA) per plant, left to right in the order of the catalogue:
- Ferns and forbs: Silvery Glade Fern fits (small, green). Fern fits in shape but its leaves read yellow-brown and scruffy, usable for autumn only. Wood Sorrel fits. Bilberry is a pale yellow sparse shrub, does not fit well.
- Grasses: Swamp Grass fits. Tall Grass fits (yellow-green clump, about 0.6 m). Rough Meadow Grass and Tufted Grass are small in frame and I could not tell them apart, so no verdict.
- Dead Leaves, both: fit, a flat scatter of yellow, green and brown leaves, thin enough to lay over a floor.
- Rock Sandstone `rkvfg` and `rjeun`: do not fit, saturated orange to red, a desert look. `rkwcx` (a 3 m wide tan mound) and `rlbfo` (tan block) are acceptable but `rkwcx` is large for a small class.
- Small Stone and the two Rounded Cobbles were off the edge of the frame: not judged.
- Sandstone Boulder `vmkicft` (3.2 m tall) and `vmkicct` (2 m): fit, muted tan. Nordic Forest Cluster Rock Moss fits. Mossy Forest Boulder `wfstcdnaw` fits (green moss). `we2rca0aw` sits on an orange soil skirt and only partly fits.
This matches the measures: the orange rocks are the two with Lab a above 23.

**Not verified:** the lighting was not the project's preset, and the frames are one angle each. Small Stone and the cobbles were not seen. Whether the exported plant and scan texture is the leaf or the bark map (the script takes the last `_B` by name). Whether any new mesh is the right size in metres. Whether a High install into a folder that holds the Mid tier of the same scan adds the tier (it did not for Forest Path). The 429 backoff (none came). Megaplants installs. The rule file was not changed.
