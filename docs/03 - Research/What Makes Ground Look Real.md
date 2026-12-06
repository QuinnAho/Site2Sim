---
updated: 2026-12-05
type: research
source: a research agent read the pages linked below on 2026-12-05. The only thing run was one read-only tally of public Ohio inventory tables (section 3), none in Unreal. "Snippet" means only a search summary was read.
---
# What makes ground look real

Premise from the owner: up close, ground is mostly geometry, and the amounts should be physical and come from open data. Builds on [[Forest Structure Rules]] (S9), [[Ground Surface Realism]], [[Landscape Level Ground Cover (Practice)]], [[Dynamic Grass and Ground Cover]], [[Understory from Inventory]], [[Electric Dreams PCG Graphs]]. Tags: **M** measured, **T** textbook, **E** estimate.

**Answer first.** Today's ground (about 0.8 tufts per m2, a few branches) is two to four orders under the real count. A closed oak-hickory floor holds about 100 to 250 readable leaves and 40 twigs per m2. A lawn holds thousands of blades per m2. Shipped work does not use one instance per piece. It uses patch meshes (one instance holds 0.25 to 1 m2 of leaves or blades) near the camera and a colour-matched material far away.

## 1. The real thing

**Mown lawn**
- Tillers: 2,000 to 5,000 per m2 for ryegrass and fescue lawns, up to about 29,000 for dense bluegrass. Sources disagree tenfold. Low end: 200 to 400 per ft2, a [sod grower page](https://ctsod.com/everything-sod-blog/f/tall-fescue-sod-complete-guide-and-comparison-to-bluegrass/), converted by me. Ryegrass pasture 2,000 to 4,500 ([NZ study](https://mro.massey.ac.nz/bitstreams/c0319ce4-7461-447a-be71-033657a316f7/download), snippet). High end: 18.8 per in2 at 3.2 cm cut from a plant variety filing, low trust. No clean count by mowing height found.
- Blades: about 3 leaves per tiller (E), so 6,000 to 15,000 per m2. Bluegrass 2 to 4 mm wide ([NC State](https://content.ces.ncsu.edu/publication/kentucky-bluegrass/), T). Length is the cut height, 3 to 8 cm (E). Tall fescue is coarser, no width found.
- LAI: an industry rule gives about 0.375 per 3.2 mm of cut, so 5 cm is about 6 ([MSU 1994](https://archive.lib.msu.edu/tic/stnew/article/1994dec2.pdf), snippet, rough).
- Soil seen from above: exp(-k x LAI), k 0.5 to 0.7. LAI 6 gives 1% to 5%. Thin or shaded turf (LAI 2 to 3) gives 15% to 35% (T formula, E inputs). Low angle: none.
- Rough grass: no measured stems per m2 found. Use 1,000 to 3,000 stems per m2, 0.4 to 1.2 m tall, in tufts 10 to 30 cm across (E).

**Hardwood floor, oak and hickory**
- Canopy LAI 5 to 6 is the usual textbook figure (E, not opened). Field compilation: [ORNL DAAC](https://daac.ornl.gov/VEGETATION/guides/LAI_guide.html).
- Leaf fall: southern Ohio leaf litter averaged 438 g/m2, "about 1.5 fold" the yearly fall in Hocking County oak forest ([forest floor chapter](https://research.fs.usda.gov/download/treesearch/11585.pdf), M), so yearly fall is about 290 g/m2 (derived). West Virginia hardwoods 1.92 to 5.57 Mg/ha ([Fernow paper](https://www.as.wvu.edu/fernow/Assests/Fernow%20Papers/Adams%202008%20Leaf%20fall%20mass.pdf), snippet). Use 300 to 450.
- Leaf size: red oak 13 to 25 cm long, 10 to 15 cm broad, 7 to 11 lobes, acorn 1.3 to 3 cm ([red oak](https://en.wikipedia.org/wiki/Quercus_rubra), T). Area about 100 to 150 cm2, dry mass 1.0 to 1.4 g (E, assumes 80 to 120 g/m2 leaf mass per area). So yearly fall is about 250 to 450 oak leaves per m2, or 3 to 5 m2 of leaf per m2 of ground. Maple and beech leaves are 30 to 80 cm2 (E).
- Depth: the Ohio litter (L) layer held 0.31 kg/m2 at 16.3 kg/m3 in spring, so 1.9 cm ([oak-hickory fuel bed study](https://research.fs.usda.gov/download/treesearch/52394.pdf), M). Fall input there was 0.5 kg/m2, so about 60% of last fall's leaves were still L layer in spring. That is about 3 leaf-areas in 1.9 cm, 6 mm each: leaves curl and stand off each other.
- Visible pieces: one flat layer is 70 to 100 leaves per m2. With overlap and curl, about 100 to 250 pieces for oak and hickory, 200 to 500 for maple and beech floors (E).
- Season: fresh fall is deepest, 3 to 6 cm (E). Late summer: old flat leaves, about half the load (E). Oak leaf mass left was 54 to 64% in central Kentucky litter bags, slowest species (snippet), so whole oak leaves last 1 to 2 years (E).

**Fine woody debris and mast.** Crews count twigs on a line, three classes: under 0.6 cm, 0.6 to 2.5 cm, 2.5 to 7.6 cm ([FIA field guide 2005](https://www.uvm.edu/femc/attachments/project/999/reports/related/17__pdf_DWMp3_3_0_sec14_10_2005.pdf), [data descriptor 2019](https://www.fs.usda.gov/nrs/pubs/jrnl/2019/nrs_2019_woodall_001.pdf)). Small and medium go on a 1.83 m line, large on 3.05 m, one line per subplot. My tally is in section 3. Acorn and bark counts: not found.

**Stones, roots, bare soil (trails, cliff foot).** No measured cover or counts found. Trail studies were rating scales or soil loss (snippet). Cliff foot: [[Forest Structure Rules]] S8.

**Moss and low plants.** Ohio oak-hickory, lowest layer (under 2 ft), summer cover from the FIA structure table (721 subplots): shrubs 24%, forbs 20%, grasses and sedges 14%, tree seedlings 10%, ferns 3.5%. Groups overlap. No moss number found.

## 2. Why geometry reads as real

- No perception paper found that tests flat texture against geometry for ground. This is rendering practice and arithmetic.
- What geometry gives: outline, self-shadow in gaps, parallax between layers, contact shading at stems, a ragged low-angle horizon. Masked cards stay flat and cost overdraw ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage)).
- Eye and screen. 20/20 is 1 arcminute, newer work says about 94 pixels per degree ([2025 paper](https://arxiv.org/html/2410.06068v1), [overview](https://webvision.med.utah.edu/?p=156)). A 1920 pixel, 90 degree view is 90/1920 = 0.047 degrees = 2.8 arcminutes a pixel at the centre, so the screen sets the limit.
- Pixel footprint p = 2 d tan(45) / 1920 = d / 960, so **1.04 mm at 1 m**. The brief's 0.3 mm at 1 m needs a 32 degree view (2 atan(0.5 x 1920 x 0.0003)), so I used the 90 degree figure.
- A piece of size s is 2 pixels at d = 480 s (4 pixels at 240 s). Blade 3 mm: 1.4 m. Twig 5 mm: 2.4 m. Acorn 2 cm: 9.6 m. Stone 5 cm: 24 m. Leaf 10 cm: 48 m. Tuft 20 cm: 96 m. For the ragged edge use height: 5 cm lawn 24 m, 60 cm meadow 288 m. Straight down from 2 m the pixel is 2.1 mm, under 2 pixels per blade.
- So blades matter inside about 1.5 m, leaves and stones out to 25 to 50 m, tall grass edges to 300 m. Beyond that only mean colour and noise show.

## 3. Open data that sets the amounts

**FIA tables** (public CSV, `https://apps.fs.usda.gov/fia/datamart/CSV/OH_<table>.csv`, "used by anyone", no licence line, plot coordinates withheld):
- `DWM_FINE_WOODY_DEBRIS`: `SMALLCT`, `MEDIUMCT`, `LARGECT` per subplot line, with `COUNTYCD`, `CONDID`.
- `DWM_DUFF_LITTER_FUEL`: `LITTDEP`, `DUFFDEP` (inches), `FUELDEP` (feet), 2 points per subplot.
- `COND`: `FORTYPCD`. Join on `PLT_CN`, `CONDID`. `REF_FOREST_TYPE_GROUP`: oak-hickory twig mean diameters 0.087, 0.484, 1.67 in.
- `P2VEG_SUBP_STRUCTURE`: cover by growth habit and layer. The Ohio `P2VEG_SUBPLOT_SPP` file had a header only.

**My tally** (Ohio, live forest, type 500 to 599, 1,048 twig lines, 2,393 depth points; southeast subset: 25 county codes I picked, 700 lines, 1,583 points). Mean, then 10th to 90th percentile:

| FIA item | Oak-hickory, Ohio | Southeast subset |
|---|---|---|
| small twigs per 1.83 m | 10.0 (2 to 20), 5.5 per m | 10.1 |
| medium per 1.83 m | 2.5 (0 to 6), 1.4 per m | 2.2 |
| large per 3.05 m | 1.4 (0 to 3), 0.47 per m | 1.3 |
| litter depth, cm | mean 2.4, median 1.8, 10th 0.25, 90th 5.3 | mean 2.7, median 2.0, 90th 5.6 |
| duff depth, cm | mean 0.5, 90th 1.3 | mean 0.5 |

Line to area: N = (pi/2)(n/L)/l, l the mean piece length. For l = 0.25, 0.5, 1.0 m: **about 35 small, 4 medium, 0.7 large twigs per m2** (E, l assumed). Depth is read to 0.1 in, all seasons mixed.

**Canopy layers**

| Product | Resolution | Licence | Note |
|---|---|---|---|
| [MODIS MCD15A3H](https://www.earthdata.nasa.gov/data/catalog/lpcloud-mcd15a3h-061) LAI | 500 m, 4 day | NASA open (E, page blocked) | seasonal curve only. VIIRS VNP15A2H (500 m, 8 day, not opened) and Copernicus 300 m (licence not found) are coarser still |
| [Sentinel-2 SNAP LAI](https://step.esa.int/main/wp-content/help/versions/13.0.0/snap-toolboxes/eu.esa.opt.opttbx.biophysical/BiophysicalOpProcessorDescription.html) | 10 or 20 m | Sentinel open (E) | R2 0.6 to 0.7 against field, high error, high bias in dense canopy (snippet) |
| [GEDI L2B](https://LPDAAC.USGS.GOV/documents/998/GEDI02_UserGuide_V21.pdf) PAI, cover | 25 m footprints, sparse | US government works ([record](https://data.nasa.gov/dataset/gedi-l2b-canopy-cover-and-vertical-profile-metrics-data-global-footprint-level-v002-512be)) | a sample, not a map: calibrate with it |

Cover to LAI: LAI = -ln(1 - cover) / k, k about 0.5 (T, not opened). Cover 90% gives 4.6, 95% gives 6.0. 

**Lawn condition.** Greenness stands in: Sentinel-2 at 10 m, national aerial imagery at about 0.6 to 1 m (E). No public turf density or mowing data found.

## 4. How shipped work gets there

- **Geometry over cards.** Epic: alpha masks suit Nanite badly, an assembly holds up to 65,000 instances, the Witcher 4 demo tree is 41 million triangles from 12 unique parts, the scene has 500,000 trees of 1 to 10 million polygons ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage), M). Far trees fall to voxels. Nothing on the floor ([[Landscape Level Ground Cover (Practice)]]).
- **Shipped floor density is low.** Electric Dreams stores 0.32 dead-leaf instances per m2 and 2.18 instances per m2 over all 164 meshes ([[Electric Dreams PCG Graphs]]). Two orders under the real count, so each instance must be a clump or the material carries it.
- **Blade counts.** Ghost of Tsushima (GDC 2021) builds clumped blades on the GPU ([vault](https://gdcvault.com/play/1027214/contactUs), slides not read). A blog says 83,000 on screen, unverified.
- **Patch mesh.** One mesh holds many pieces. A 1 m2 patch of 150 leaves at 8 triangles plus 40 twigs at 6 is about 1,500 triangles. Out to 100 m flat that is 31,400 patches, about 47 million triangles (E), near the Witcher tree. Keep instances under the PCG limit one forum thread hit, 20.5 million against a 16 million buffer ([thread](https://forums.unrealengine.com/t/pcg-achieving-parity-with-landscape-grass-keep-getting-too-many-instaces/1960549), snippet).
- **Hand-off.** Earlier notes: Horizon scales cards down at range, Call of Duty fades a second UV set by distance, Electric Dreams steps cull distance by plant size (dead leaves 64 to 128 m). My pick: set the far material's mean colour to the geometry's average with its shadow, so the cull edge shows nothing. Not measured.

## 5. What the ground needs

Pieces a viewer can tell apart per m2. Reach = 2 pixels (d = 480 s).

| Region | Pieces per m2 | Size | Relief | Reach | Data layer |
|---|---|---|---|---|---|
| Mown lawn | 6,000 to 15,000 blades (E) | 3 mm x 3 to 8 cm | 0.5 to 1 cm | blade 1.4 m, 5 cm edge 24 m | NDVI, land cover, OSM grass |
| Rough grass | 1,000 to 3,000 stems (E) | 5 to 10 mm x 40 to 120 cm | 40 to 120 cm | tuft 96 m, height 290 m | land cover, NDVI peak, canopy height under 1.5 m |
| Forest floor, closed | 100 to 250 leaves (maple 200 to 500), 35 small, 4 medium, 0.7 large twigs | leaf 10 to 25 cm, twig 3 mm to 7 cm | 2 cm median, 5 cm 90th | leaf 48 m, twig 1 to 3 m | FIA depth and twigs by type and county, cover and LAI, forest type |
| Forest floor, gap | 50 to 150 leaves plus low plants (shrub 24 to 60%, forb 20 to 50% cover) | leaves 1 to 5 cm | 10 to 60 cm | 48 m | canopy height gap mask, FIA understory cover |
| Trail | 0 to 30 leaves (E), roots and stones, no count found | stones 2 to 10 cm, roots 3 to 10 cm | 1 to 10 cm | stone 24 m | OSM path, lidar terrain |
| Cliff foot | 10 cm blocks as a pavement is 100 (E) | 5 to 50 cm | 10 to 50 cm | 10 cm 48 m, 40 cm 190 m | slope and shadow angle (S8) |
| Stream bed | 5 cm cobble pavement is 400, 10 cm is 100 (E, packing) | 2 to 20 cm | 3 to 10 cm | 5 cm 24 m | stream lines, terrain |

## Not verified

- E figures: blades per tiller and per m2, gap fractions, oak leaf area and mass, visible leaf counts, maple and beech, rough grass stems, late summer load, leaf persistence, trail, cliff and stream counts, the patch triangle arithmetic.
- Snippet only: Fernow range, MSU studies, NZ tillers, 18.8 per in2, Kentucky decay, GEDI licence, Sentinel-2 validation, 83,000 blades, PCG limit, trail studies.
- Not opened: MODIS, VIIRS, Copernicus licences, ORNL LAI values, k = 0.5, LAI 5 to 6, aerial program resolution, FIA layer codes (layer 1 as under 2 ft, from memory), forest type table units.
- Not found: stone, root and bare soil cover on trails, moss cover, acorn and bark per m2, tillers by cut height, any perception study of geometry versus texture, any primary blade count for a shipped game.
