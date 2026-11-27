---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Surface masks, trees and species at about 1 m for US natural landscapes

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator, except that the three keyless requests it lists were run by the agent and returned real pixel values.
> - The rule thresholds are the agent's starting values with no published per-class accuracy behind them. Measure before trusting them.


Date checked: 2026-11-27. "opened" = I opened the page or ran the request. "mentioned" = seen only in a search result.

## Recommended route (8 lines)
1. Default is rules, not a model: NAIP 4-band (NDVI) + Meta canopy height (CHM) + 3DEP slope. No pretrained open model labels grass/shrub/rock/scree/wetland at 1 m with a licence you can ship.
2. Use LANDFIRE EVT (30 m, keyless) as the biome and species-group prior. It picks which weights apply (oak forest, wet meadow, rock outcrop), not where each pixel sits.
3. Trees: smooth the CHM, find tops with local maxima (scikit-image), grow crowns with marker watershed. Expect to miss 20 to 40 percent of small trees under dense canopy.
4. Species per tree is not obtainable at 1 m from open data. Draw species from the LANDFIRE EVT group (and the USFS BIGMAP forest type group, keyless) with a seeded random pick.
5. Skip: NOAA C-CAP high-res (licence bans ML use), SAM 2 (no class labels), Prithvi (30 m), Clay (embeddings only), detectree2 (tropical, no species), OpenEarthMap tree-cover weights (non-commercial).
6. One experiment decides if a model is worth it: hand-label points on 3 test tiles, score rules vs a small U-Net fine-tuned on NAIP (section 6).
7. Everything in the default route is public domain or CC BY 4.0, runs on CPU, and fits 8 GB easily.
8. Keep rules output as the baseline forever: it is the fallback and the model's training-label cleaner.

## 1. Rules-only recipe (NAIP + CHM + terrain)
Inputs per 1 m cell: R,G,B,NIR (NAIP resampled to the 1 m grid), CHM (m), slope (deg, from 3DEP 1 m), optional NDWI.

| Class | Rule (start values, tune on the test tiles) | Status |
|---|---|---|
| Vegetation vs not | NDVI = (NIR-R)/(NIR+R). Cut 0.20 for "canopy vs gap" (Denver urban canopy study); 0.10 for "any vegetation" (San Diego product). | cut values mentioned only |
| Shadow | Low brightness (mean of RGB below roughly the 10th percentile of the tile) AND low NIR. Do not call shadow "not vegetation": fill from the nearest lit neighbour, or from CHM > 2 m = tree. A higher NDVI cut turns shadow into gap. | rule is my own, failure is mentioned |
| Water | NDWI = (G-NIR)/(G+NIR) > 0.1 with NIR low and slope < 2 deg and CHM < 0.5. Use the NHD or 3DEP flow lines as a cross-check. | my own start values |
| Bare soil | NDVI < 0.10, brightness mid, slope < 25 deg. | my own |
| Rock and scree | NDVI < 0.10, very bright or grey (low R-B spread), slope > 25 deg = rock; 25 to 40 deg and rough (local slope variance high) = scree. Needs 3DEP. | my own |
| Grass | NDVI >= 0.20 and CHM < 0.5 m | height bands are common practice; the grass/shrub/tree study ranked CHM as the top predictor (mentioned) |
| Shrub | NDVI >= 0.20 and 0.5 to 3 m | same |
| Tree | NDVI >= 0.20 (or shadow) and CHM > 3 m (some studies use 5 m) | same |
| Wetland | Not separable by NDVI. Use low slope + near water + NLCD/NWI polygon + low CHM. | my own |

Known failure cases (all mentioned only, from the search results):
- Season: leaf-off NAIP loses deciduous NDVI. NAIP is leaf-on in most states, but check the capture date.
- NAIP often calls bright green lawn or crop "canopy". CHM fixes this.
- Dry or senescent grass has NDVI near bare soil. Expect confusion of dry meadow with bare soil.
- Evergreens: a NAIP-vs-NEON study reported 52 to 78 percent accuracy for evergreen trees from NAIP.
- Meta CHM at 1 m is a model estimate (MAE 2.8 m on v1, opened Meta blog). Heights below about 3 m are unreliable, so the 0.5 m grass/shrub split is weak. Use NDVI texture as a tie-breaker.
- Published accuracy: no fully rule-based NAIP+CHM paper with per-class numbers found. Closest: an ML classification on NAIP reported 89 percent overall (2022, mentioned); NAIP+NEON ML gave 97.7 percent. Treat rules as unmeasured until the section 6 test.

## 2. Pretrained open models
Speed for 4 km2 at 0.6 m: about 11 M pixels, roughly 42 tiles of 512x512. A small U-Net or Swin-B head should take minutes on the GPU and tens of minutes on CPU. My estimate, not measured.

| Model | Output | Code licence | Weights licence | 8 GB / Windows | Verdict | Status |
|---|---|---|---|---|---|---|
| torchgeo (library) | Trainer + weights zoo | MIT | per weight | pip, runs on Windows (not stated on page) | good harness for training | opened (GitHub, docs) |
| torchgeo Unet_Weights.NAIP_RGBN_RESNET18_CHESAPEAKERSC | 4-band NAIP U-Net | MIT | MIT | small, fits | "RSC" is the Chesapeake Roads Spatial Context benchmark, so this is a road model, not land cover (inferred from the name and the arXiv abstract) | opened docs; purpose inferred |
| torchgeo Unet OAM_RGB_RESNET34/50_TCD | tree cover from RGB | MIT | CC BY-NC 4.0 | fits | non-commercial, avoid | opened |
| torchgeo Swin_V2_B NAIP_RGB (Satlas) | backbone | MIT | ODC-BY | 88 M params, 512 tiles fit | needs a head and labels | opened |
| Satlas pretrain models (allenai) | backbones for aerial 0.5 to 2 m RGB, S2, S1, Landsat; heads are yours | Apache-2.0 | ODC-BY (HF metadata says Apache, text says ODC-BY) | conda, Python 3.9 in README | no land cover head shipped on the page I read | opened |
| Chesapeake land cover model (Microsoft 2019, CVPR paper) | 6/7 class 1 m land cover | n/a | no public weights found | n/a | not usable | mentioned only |
| segment-geospatial + SAM 2 | class-less masks, GroundingDINO text prompts | MIT; SAM 2 Apache-2.0 incl. checkpoints | Apache-2.0 | SAM 2 says use WSL; samgeo says 8 GB GPU advised; Windows "tricky" for SAM 3 | masks have no labels, so no land cover | opened |
| OpenEarthMap models | 8 class land cover, 0.25 to 0.5 m global | not checked | dataset labels CC BY-NC-SA 4.0 by default | n/a | non-commercial risk, no official US weights seen | mentioned only |
| Clay (Clay-foundation/model) | embeddings, you add a head | Apache-2.0 | Apache-2.0 | tested on Linux CUDA | needs training | opened |
| Prithvi-EO 2.0 300M | HLS 30 m time series, crop/landslide fine-tunes | Apache-2.0 | Apache-2.0 | 300 M params | wrong scale for 1 m | opened |
| DeepForest 2.1.0 | tree crown boxes from RGB | MIT | MIT (HF tree model card) | PyPI lists Windows, Python 3.10 to 3.14 | trained on 10 cm style imagery; 0.6 m NAIP likely weak; species only via NEON crop classifier | opened PyPI/HF; NAIP fit untested |
| detectree2 | crown polygons, Detectron2 | MIT | not stated | Detectron2 on Windows is hard | tropical, F1 0.57 on Japan UAV temperate, species "in development" | opened |

## 3. Existing 1 m land cover in the US
| Product | Coverage | Access | Licence | Status |
|---|---|---|---|---|
| Chesapeake Conservancy LULC | Bay watershed only (parts of NY, PA, MD, DE, VA, WV, DC). Not Ohio. 2013-14, 2017-18, 2021-22. 1 m, 54 classes / 11 land cover; "95 percent accurate" per the Conservancy | LULC viewer, ScienceBase state mosaics; Planetary Computer 7- and 13-class copy | not stated on the pages I opened | opened |
| NOAA C-CAP high-res | most coastal and Great Lakes states, 1 to 2.4 m, 2020 to 2022 | Azure bulk, viewer, REST | download terms forbid using it to train, test or evaluate ML for 5 years from creation | opened |
| NOAA C-CAP regional | coast, 30 m | same | disclaimer only | opened |
| EPA EnviroAtlas | 1 m for selected cities, 30 m national | EnviroAtlas download | "freely available"; classes and licence not read | page opened, details not |
| State products | not surveyed | | | not verified |
| Annual NLCD / LANDFIRE / BIGMAP | 30 m, national | see section 5 | US government data | opened |

Gap: no national 1 m land cover for a natural landscape exists. Ohio-type sites have nothing at 1 m, so build it.

## 4. Trees from a canopy height raster
| Item | Finding | Status |
|---|---|---|
| Local maxima | scikit-image `peak_local_max` on a Gaussian-smoothed CHM (sigma about 1 to 2 px), min height 3 to 5 m, window about 3 to 5 m. Small window = false trees, large window = missed trees | mentioned |
| Watershed | marker-controlled `skimage.segmentation.watershed` on inverted CHM with the maxima as markers. NEON tutorial uses it | mentioned |
| Libraries | PyCrown (Python, GPLv3, archived 2020: reference only), pyFINT, ForestTools (R) | mentioned |
| Accuracy | Central Europe: local maxima with variable window matched 71 percent, 20 percent commission, 31 percent omission. UAV open conifer CHM F = 0.86. Plantation F = 0.88 (maxima), 0.86 (watershed) | mentioned |
| Dense canopy | omission is worst in multi-layer stands (big crowns hide small trees); over-segmentation of broad crowns. Use a variable window: window radius grows with height (about 0.1 to 0.15 x height) | mentioned |
| Meta CHM at 1 m | model estimate, not lidar. Crown tops are blurrier than lidar CHM, so expect worse than the papers above | my inference |
| Game use | you do not need true trees; matching stand density and height distribution is enough. Place missing trees to hit the stand density | my advice |

## 5. Species and biome for a 2 km box near 39.43, -82.54
Box: lon -82.5517 to -82.5283, lat 39.4195 to 39.4405 (about 2 km). All requests below were run: HTTP 200, GeoTIFF back, pixel values read.

| Source | Exact request | Result I got | Licence |
|---|---|---|---|
| LANDFIRE EVT 2024 (30 m, keyless ArcGIS ImageServer) | `https://lfps.usgs.gov/arcgis/rest/services/Landfire_LF2024/LF2024_EVT_CONUS/ImageServer/exportImage?bbox=-82.5517,39.4195,-82.5283,39.4405&bboxSR=4326&imageSR=4326&size=78,78&format=tiff&pixelType=S16&interpolation=RSP_NearestNeighbor&f=image` | 200 image/tiff, 78x78 int32, codes 7292, 7299, 7303, 7317, 7321, 7905 (EVT codes) | US government product, terms page not read (landfire.gov disclaimer URL gave 404) |
| LANDFIRE folders also hold EVC, EVH, CC, CH, FBFM40 for 2016 to 2025 | `https://lfps.usgs.gov/arcgis/rest/services/Landfire_LF2025/LF2025_EVT_CONUS/ImageServer` listed | opened | same |
| Annual NLCD land cover 2024 (30 m) via MRLC WCS | `https://www.mrlc.gov/geoserver/mrlc_Land-Cover-Native_conus_year_data/wcs?service=WCS&version=1.0.0&request=GetCoverage&coverage=mrlc_Land-Cover-Native_conus_year_data:Land-Cover-Native_conus_year_data&crs=EPSG:4326&bbox=-82.5517,39.4195,-82.5283,39.4405&width=78&height=78&format=GeoTIFF&time=2024-01-01T00:00:00.000Z` (time list from DescribeCoverage: 2023, 2024, 2025) | 200 image/tiff, uint8 classes 11, 21, 22, 23, 31, 41, 42, 43 | US government data; MRLC page had no licence text, so "public domain" is not confirmed |
| Older NLCD 2021 via the same WCS | `https://www.mrlc.gov/geoserver/mrlc_download/wcs?service=WCS&version=1.0.0&request=GetCoverage&coverage=NLCD_2021_Land_Cover_L48&crs=EPSG:4326&bbox=-82.5517,39.4195,-82.5283,39.4405&width=78&height=78&format=GeoTIFF` | 200 image/tiff (HEAD and GET) | same |
| USFS BIGMAP forest type group 2018 (30 m, keyless, FIA based) | `https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/USFS_FIA_BIGMAP_CONUS_ForestTypeGroup_2018/ImageServer/exportImage?bbox=-82.5517,39.4195,-82.5283,39.4405&bboxSR=4326&imageSR=4326&size=78,78&format=tiff&f=image` | 200 image/tiff uint16, values 0, 100, 160, 500 (group codes) | not read |
| USFS TreeMap 2022 | no keyless service found. Old services at `apps.fs.usda.gov/fsgisx01/rest/services/RDW_ForestEcology/...` return 403 "migrated to IIPP", and the IIPP folders I listed had no TreeMap, only BIGMAP. Download is a 4.5 GB zip (over the limit). Earth Engine needs an account | not usable keyless | "no additional permissions or fees", US government funded (opened) |

TreeMap facts (opened): 30 m, imputed FIA plot id per pixel, 22 bands (forest type, canopy, basal area, TPA). Species list per tree sits in the FIA tree table (plot level), not per pixel. A newer 2026 version exists.
BIGMAP also has per-species basal area services (name list seen in the Vegetation folder, not tested).

## 6. Experiment: does a model beat the rules?
1. Pick 3 tiles of 1 km2 near the target: closed forest, meadow with wetland, and rock or bare. Fix the NAIP date.
2. Make 300 random points per tile (900 total). Label each by eye on NAIP at 1 m into: tree, shrub, grass, bare soil, rock/scree, water, wetland, shadow-unknown. Two passes a day apart; drop points where passes disagree.
3. Rules arm: section 1 recipe. Model arm: torchgeo U-Net (MIT) with a ResNet backbone, 4-band NAIP, trained on the Chesapeake 1 m labels in the Appalachian part of the watershed (WV/PA, similar terrain), collapsed to the same classes. First check that licence.
4. Score both on the same 900 points: overall accuracy and per-class F1.
5. Decide: the model wins only if overall accuracy is at least 5 points higher AND F1 for tree, grass, bare and rock is each at least 0.05 higher AND shrub or wetland is not worse than rules. Otherwise keep rules. If the model wins only on tree vs grass, take its tree/grass split and keep rules for rock, water and bare.
6. Cost: about 2 hours labelling, a few hours training on 8 GB at 256 px tiles, batch 8 (my estimate, not tested).

## Links
- torchgeo weights: https://docs.torchgeo.org/en/latest/api/models.html , code https://github.com/microsoft/torchgeo
- Satlas: https://github.com/allenai/satlaspretrain_models , https://huggingface.co/allenai/satlas-pretrain
- SAM 2: https://github.com/facebookresearch/sam2 ; segment-geospatial: https://github.com/opengeos/segment-geospatial
- Clay: https://github.com/Clay-foundation/model ; Prithvi: https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M
- DeepForest: https://pypi.org/project/deepforest/ , https://huggingface.co/weecology/deepforest-tree ; detectree2: https://github.com/PatBall1/detectree2
- Chesapeake RSC paper: https://arxiv.org/abs/2401.06762 ; Chesapeake LULC: https://www.usgs.gov/centers/chesapeake-bay-activities/science/new-high-resolution-land-use-and-change-data-improves , https://www.chesapeakeconservancy.org/conservation-innovation-center/high-resolution-data/lulc-data-project-2022/
- C-CAP: https://coast.noaa.gov/digitalcoast/data/ccaphighres.html , https://coast.noaa.gov/digitalcoast/data/ccapregional.html
- MRLC services: https://www.mrlc.gov/data-services-page
- LANDFIRE services: https://lfps.usgs.gov/arcgis/rest/services
- IIPP services: https://imagery.geoplatform.gov/iipp/rest/services
- TreeMap 2022: https://www.fs.usda.gov/rds/archive/catalog/RDS-2025-0032 , https://developers.google.com/earth-engine/datasets/catalog/USFS_GTAC_TreeMap_v2022
- Meta canopy height v2: https://registry.opendata.aws/dataforgood-fb-forestsv2/ , https://arxiv.org/abs/2603.06382
- PyCrown: https://github.com/manaakiwhenua/pycrown ; ForestTools vignette: https://mirror.las.iastate.edu/CRAN/web/packages/ForestTools/vignettes/treetop_analysis.html

## Verified by opening
- Live requests (HTTP 200, GeoTIFF, values read): LANDFIRE EVT 2024, Annual NLCD 2024, BIGMAP forest type group. NLCD 2021 download WCS (200, HEAD and GET).
- Pages: torchgeo models page (weights and licences), torchgeo/DeepForest/segment-geospatial/SAM 2/Satlas/Clay/Prithvi/detectree2 repos or model cards, DeepForest PyPI and HF card, Chesapeake RSC arXiv abstract, USGS Chesapeake LULC, Chesapeake Conservancy 2022 page, NOAA C-CAP high-res and regional, TreeMap RDS-2025-0032 and its Earth Engine page, AWS CHMv2 registry (CC BY 4.0), Meta blog (1 m, MAE 2.8 m), MRLC services page, Element84 NAIP article (no model, no accuracy).

## Not verified
- NDVI, NDWI, shadow and height cut values beyond those quoted from search results; the grass/shrub/tree/rock/scree thresholds are my starting values.
- All accuracy figures in sections 1 and 4 (search snippets only; the source papers were not opened, one MDPI page returned 403).
- Whether NAIP-only DeepForest works at 0.6 m; any speed or memory number (estimates).
- Licences for LANDFIRE, NLCD/MRLC, BIGMAP, Chesapeake LULC, EnviroAtlas, OpenEarthMap weights; the landfire.gov disclaimer URL 404'd.
- EnviroAtlas class list and coverage; state land cover products; per-species BIGMAP layers; a 2026 TreeMap version and its access; SAM 2 and DeepForest actual run on Windows with this GPU.
- The actual purpose of Unet_Weights.NAIP_RGBN_RESNET18_CHESAPEAKERSC (inferred road model).
- Meta CHM v2 native resolution (blog says 1 m, AWS page gave none) and accuracy on Ohio forest.
