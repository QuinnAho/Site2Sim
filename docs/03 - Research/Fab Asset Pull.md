---
updated: 2026-12-05
type: research
source: FabToolset source in the engine root (5.9, Plugins/Fab/Source/FabToolset/Private), the run folders .runs/x2-fab to x2d, fab-trees, mcp-fab-1 and 2, lane notes x2 to x2d, installed folder listings, and a few web pages. The web was reachable. Nothing was run, no editor started, nothing installed.
---
# Fab asset pull: what a scout and pull tool needs

## Answer first

Two verbs. `scout` ranks by search fields, then details, then installs the top few and measures them. `pull` installs what a catalogue names and disk lacks. Search cannot rank by look, but scan id, real size and tiers are known before any download.

## 1. The toolset contract

Source: the engine root's `Plugins/Fab/Source/FabToolset/Private/FabToolset.h` (tools at lines 104, 168, 229, 282, 399), `FabToolsetJson.cpp`. Over MCP the argument names start lowercase (`keywords`, `listingTypes`, `sellers`, `count`, `cursor`; `.runs/x2c/search.py`).

Search tools take: Keywords, SortBy (relevance, newest, oldest, rating, title, last-updated; no price sort), bFreeOnly, AssetFormats, Count 1 to 24 (default 12), Cursor, ListingTypes (3d-model, material, decal, hdri, vfx, sprites-and-flipbooks), Categories (slug), Sellers and ExcludedSellers (sellerId), Licenses, MinAverageRating (whole 1 to 5), Tags (all must match). `SearchFabMyLibrary` adds AddedSince. `SearchFabSellers` takes SellerName, Count, Cursor. `GetFabListingDetails` takes ListingId. `InstallFabListing` takes ListingId, AssetFormat, EngineVersion, DistributionMethod, Title, FileId. `FabSignIn` takes none.

No total count exists. Paging is by opaque `nextCursor`. Megascans sellerId: `o-cbf5bbfdb340d6a839b5520cb31328` (`FabCatalogParser.cpp:353`).

**Search reply per result:** listingId, title, seller, sellerId, listingType, category (surfaces: Soil, Gravel, Asphalt, Mud, Rock, Vegetation), fabUrl, free, rating and ratingCount (absent if unrated), licenses (name and id only), assetFormats, engineVersions, thumbnailUrl, installOptions. No tags, no description, no date, no AI flag, no price.

**Details reply adds:** description (cut at 1500 chars, `descriptionTruncated`), tags, license `free` flags and prices, publishedAt, aiTrainingForbidden, aiGenerated, limitedTimeFree. Rank fields before install: category, tags (for example Forest, Temperate, Damp, Leaves), scan area from the description, publishedAt, licenses, AI flags. All 194 surface descriptions in x2c held a `Scan Area:` line; 3D ones hold Texel density, Physical size and Maps.

**Pre-install facts from `choose-file`:** the first install call downloads nothing and lists four files, for example `fallen_oak_leaves_ulzoadon_4k_ue_high.zip`. The name carries the scan id (`ulzoadon`) and the tier (8k raw, 4k high, 2k mid, 1k low; `.runs/x2c/raw/install_forest_floor_a_1.json`). Byte sizes are not given. Tier names: [Epic forum post](https://forums.unrealengine.com/t/updates-new-in-megascans/2067776.md).

**Thumbnails.** One `thumbnailUrl`, a small image (`FabToolsetJson.cpp:262-285`). A plain curl today got a 160x90 JPEG of 2.6 KB: a colour swatch (x2b: "blurred spheres", 18 files in `.runs/x2b/thumbs/`, method not recorded). x2c's `thumbs/` is empty: its Python fetch got 403 (`.runs/x2c/result.md:16`). No larger image is exposed.

## 2. What lands on disk

Listing: `ue/Content/Fab/Megascans/`. The `Title` passed to install becomes the folder prefix, then the scan id is appended (`forest_floor_a_ulzoadon`). The engine side finds a scan by that suffix (`tuning.py:75-105`).

| Kind | Layout and state |
|---|---|
| Tiling surface (material, gltf) | `Surfaces/<name>_<id>/<Tier>/<id>_tier_N/{Materials/MI_<id>, Textures/T_<id>_2K_B, _N, _ORM}`. High (4K) adds `_H` and is 90 to 120 MB; Mid has no usable height (points at the engine default, `2b ground material.md` step 1). Parent `M_MS_Srf`. 28 MB at Mid. One Mid folder had `_H` (`rock_tile`): check per scan |
| 3D scan (rock, debris) | `3D/<name>_<id>/Medium/SM_<id>_tier_2/{StaticMeshes, Materials, Textures}`. One mesh, Nanite on (x2d `info.json`). Parent `M_MS_Base` |
| Plant, Megascans (category Plants) | `Plants/<name>_<id>/Medium/{FoliageTypes/FT_<id>_VarA..., <id>_tier_2/StaticMeshes/SM_<id>_VarA...}`, two MIs (leaf and Billboard), textures B, N, ORT, Billboard B-O and N-T. Not Nanite, 2 to 3 LODs, 88 to 3660 triangles, 3 to 12 variants. Parent `M_MS_Foliage`.  |
| Megaplants pack (unreal-engine, asset_pack, EngineVersion UE_5.8 installs in 5.9) | New top-level `Megaplant_Library/<Kind>_<Name>/` with Instances, Materials, Textures, a PVE graph, skeletal trees with wind; some also a preset and growth data. |
| Older tree packs, shared | Five top-level folders (`BlackAlder`, `CommonHazel`, `EuropeanBeech`, `EuropeanHornbeam`, `MSPresets`). First install adds `Fab/Materials`, `MaterialFunctions`, `Textures` (68 files, 10 MB) |

Not seen on disk: decal, atlas, imperfection, blend surface.

## 3. Numbers that can rank a pick

Nothing is measured today; picks came from frames on a flat plane (x2c). Measure the `_B` and `_H` files with numpy and Pillow, outside the engine.

- Mean albedo: mean linear base colour, 0 to 1. Bands from Wikipedia [Albedo](https://en.wikipedia.org/wiki/Albedo) (citing Markvart and Castaner 2003, Pon 1999, Betts and Ball 1997): bare soil 0.17, green grass 0.25, deciduous forest 0.15 to 0.18, fresh asphalt 0.04, worn asphalt 0.12, desert sand 0.40, new concrete 0.55. None found for gravel, leaf litter, sandstone.
- Colour distance: CIELAB Delta E 2000 (`skimage.color.deltaE_ciede2000`) of the mean against a target.
- Tiling visibility: FFT autocorrelation (`numpy.fft`) of luminance on a 2 x 2 tiled copy, score the highest peak outside a 5 percent window at zero lag. This is the usual method in the periodicity papers ([Liu et al.](https://www.ri.cmu.edu/pub_files/pub2/liu_yanxi_2000_2/liu_yanxi_2000_2.pdf)). No ready library function found.
- Height range: `_H` min, max, p5 to p95, High tier only.
- Real size and texel density: scan area and px/m from the description.
- Triangles, bounds: editor script as x2d `info.py`. Nanite counts were not read.

## 4. How shipped scenes pick a set

Epic describes Electric Dreams as built from a small set of Quixel assets with PCG ([docs](https://dev.epicgames.com/documentation/unreal-engine/electric-dreams-environment-in-unreal-engine)); see also `Electric Dreams PCG Graphs.md`. Megascans are said to be colour calibrated against a Macbeth chart (secondary web sources only). No talk on choosing a biome set was found. Titles share a region prefix (Forest Nordic), tags hold a climate word, titles a wetness word. x2c showed a region word does not guarantee the look (three "forest" picks came out desert red). Inference: one region family and one moisture state per site, then compare mean albedo across layers.

## 5. Other free kinds

Fab listingTypes include decal, material, 3d-model, hdri, sprites-and-flipbooks. No type or tag for atlas or imperfection was found. A free Fab damaged-plaster listing (read today) is a small 0.5 m scan with an Opacity map, so a decal is a small scan with opacity. Wet patches: no listing found; use a wetness mask in the material (`Ground Surface Realism.md`). Mesh decals do not work on Nanite meshes. Blend surfaces: not seen.

## 6. Aerial image as a target

A mean colour used only as a score keeps D-022 (the image sets bounds and is never the material). Score a candidate by distance to the aerial mean over cells the land cover calls open grass, soil and so on. Caveats: sun angle and shadow darken it, season sets the hue, camera processing and gamma shift it, mixed pixels and tree edges bias it, and it is a top-down view. Use it as a tie-break. The owner's call.

## 7. Limits and failures

- One "Too many requests" (429, `FabCatalogClient.cpp:430`) after about 20 installs in a row; 30 s fixed it (x2d).
- Install answers `handed-to-editor`, never "installed". Disk shows nothing until saved. Watch the asset registry, or the editor log line `LogFab: Fab workflow completed for asset <id>` (12 to 60 s a pack, one 906 s timeout, `.runs/fab-trees/install_status.json`).
- Save runs twice: material instances stay dirty after the first (x2b).
- Surfaces and scans need a second call with a `fileId`. Free listings install unowned; limited-time-free ones do not. A first EULA is accepted in the editor.
- New top-level folders can appear: run `git status` for untracked `ue/Content` (`Known.md:60`).

## Proposed shape

Files: `tools/fab-kit/{scout,pull}.py` (editor calls only through `uekit mcp`); `needs.json` (per need: layer or class, query words, category, tags, region family, min scan m, albedo band, target colour, tier, max installs); `catalogue.json` (per asset: listing id, title, scan id, folder, tier, source, date, license, AI flags, measures, bytes).
Verbs:
1. `scout <needs> [--top 3]`: search (category, tags, free, Megascans sellerId, all pages), detail on survivors, rank, call install step 1 to read the scan id and tier, install top N at the tier, save twice, measure, frame, write a ranked table.
2. `pull <site>`: read the catalogue entries the site's build names, install those missing from disk, wait for the log line, save twice, verify folders, report new top-level folders.

Pure functions: `parse_scan_area`, `scan_id_from_filename`, `rank`, `plan_installs(catalogue, on_disk)`, `mean_albedo`, `delta_e`, `tiling_score`, `batch(installs, 15, pause)`.

Checks: fixture replies from `.runs/x2c` copied small into `fixtures/`; one true PASS and FAIL per measure (flat grey against a repeated square for tiling); every catalogue row has source, date, license; pull twice changes nothing; the gate stays editor-free.

## Not verified

- Any tool call in this pass: replies come from old run files.
- Source of the x2b thumbnails, and whether larger images can be fetched.
- Atlas, imperfection and decal listing types on Fab, and whether the search can tell them apart.
- Real plausible albedo for gravel, leaf litter and sandstone.
- Quixel's own calibration statement, any biome talk.
