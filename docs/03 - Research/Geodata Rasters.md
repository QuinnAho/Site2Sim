---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Raster layer fetch recipes (checked 2026-11-27)

> [!note] Orchestrator review, 2026-11-27
> - One wording fix: where this note says to reproject a window "to the site UTM", read "to the site frame". The site frame is a site-centred transverse Mercator, not UTM ([[Georeferencing and Frames]]).


Tags: [O] = opened the page or hit the URL myself. [M] = only mentioned in a search snippet or from memory.
Test place: Yosemite Valley 37.74, -119.59. Total download for checks: about 0.6 MB (range reads of 128 KB headers).

## Summary table

| Layer | Default (world) | US upgrade | Key? | License | Commercial OK |
|---|---|---|---|---|---|
| Elevation (surface) | Copernicus GLO-30 on AWS (DSM) | USGS 3DEP 1/3 arc-sec, then 1 m (bare earth) | No | GLO-30: free Copernicus licence with notice. 3DEP: public domain | Yes / Yes |
| Elevation (bare earth, world) | none clean yet. GEDTM30 is the only open candidate | n/a | No | GEDTM30 CC BY 4.0 [O zenodo field] but "testing only" disclaimer | Yes by licence, risky by disclaimer |
| Land cover | ESA WorldCover 2021 v200 (10 m) | Annual NLCD (30 m, CONUS) for class cross-check. NAIP-derived masks for fine detail | No | CC BY 4.0 | Yes |
| Canopy height | Meta/WRI CHMv2 (about 1 m) | CHM from 3DEP lidar where EPT exists | No | CHMv2 maps CC BY 4.0 [O registry]. Weights are DINOv3 licence (not needed) | Yes |
| Reference imagery | Sentinel-2 L2A COG via Earth Search STAC | NAIP (USGS ImageServer or Planetary Computer) | No | Sentinel: free, open, notice. NAIP: public domain | Yes |

## 1. Elevation

### 1a. Copernicus GLO-30 (default, world) [O]
1. Bucket `copernicus-dem-30m`, region eu-central-1, anonymous. HEAD returned 200 for the Yosemite tile [O].
2. Tile name: `Copernicus_DSM_COG_10_<N|S><lat 2 digits>_00_<E|W><lon 3 digits>_00_DEM/Copernicus_DSM_COG_10_<same>_DEM.tif`. The name is the SW corner of a 1x1 degree cell. Yosemite: `.../Copernicus_DSM_COG_10_N37_00_W120_00_DEM/Copernicus_DSM_COG_10_N37_00_W120_00_DEM.tif` [O].
3. URL: `https://copernicus-dem-30m.s3.amazonaws.com/<tile>/<tile>.tif` or `/vsis3/` with `AWS_NO_SIGN_REQUEST=YES`.
4. Header read [O]: COG, 3600x3600, float32, internal tiles 1024, deflate, 4 overviews, EPSG:4326, pixel 0.000277778 deg (1 arc-sec, about 30 m N-S, about 24 m E-W at 38N). No GDAL nodata tag. Ocean has no tile, treat as 0 [O registry].
5. Vertical datum EGM2008 (EPSG:3855), metres [O dataspace.copernicus.eu COP-DEM page]. Surface model (DSM): trees and roofs are in it. Vertical error under 4 m (90%).
6. Licence: free for the general public [O registry]. Notice text [O dataspace page]: "produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved". AWS registry suggested citation: "Copernicus Digital Elevation Model (DEM) was accessed on DATE from https://registry.opendata.aws/copernicus-dem."
   The DLR/Airbus wording is from memory [M]; the page confirms only "produced using Copernicus WorldDEM-30" plus "provided under COPERNICUS by the European Union and ESA". Copy the full text from the Copernicus licence PDF before shipping.
7. Rate limit: none stated (S3). No key.
8. Alternate keyless route: Earth Search STAC collection `cop-dem-glo-30` [O collection list].

### 1b. OpenTopography API [O opentopography.org/developers]
- Needs a free personal key. Free limits per 24 h: Global Datasets 50 calls (non-academic) or 200 (academic). 3DEP Raster API same, 50 or 200.
- Keys are personal. Not allowed to share, publish or embed in apps that let third parties bypass one-user-one-key. Commercial software integration needs an Enterprise key (paid, email info@opentopography.org). So the earlier claim holds.
- Datasets: SRTM, ALOS AW3D30, NASADEM, COP30/COP90, Global Ensemble DTM (GEDTM30), Continental Europe DTM, ANADEM. FABDEM not listed. 3DEP 1 m is academic only.
- Verdict: not in the default path. It only adds a bbox crop service on top of data we can read directly. Use as optional fallback for GEDTM30 crops if the user brings their own key.

### 1c. USGS 3DEP (US upgrade) [O]
Public domain: "available, free of charge and without use restrictions" [O usgs.gov 3DEP page].
1/3 arc-second (about 10 m), bare earth:
1. Bucket `prd-tnm` (us-west-2, anonymous). Path `StagedProducts/Elevation/13/TIFF/current/n38w120/USGS_13_n38w120.tif`. Name is the NW corner (n38w120 covers 37-38N, 120-119W). HEAD 200 [O].
2. Header [O]: COG, 10812x10812, float32, tiles 512, LZW, 6 overviews, EPSG:4269 (NAD83), pixel 1/3 arc-sec, nodata -999999. Vertical NAVD88 [M from USGS docs, not seen on a page I opened].
3. Layer is stitched from lidar and other bare-earth sources. It is a terrain model, not a surface model.
1 m DEM:
1. Find tiles with The National Map API, no key: `https://tnmaccess.nationalmap.gov/api/v1/products?datasets=Digital%20Elevation%20Model%20(DEM)%201%20meter&bbox=minx,miny,maxx,maxy&max=50&outputFormat=JSON` [O, returned 2 items for a Yosemite box].
2. Each item has `downloadURL`, e.g. `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CA_YosemiteNP_2019_D19/TIFF/USGS_1M_11_x27y418_CA_YosemiteNP_2019_D19.tif` (HEAD 200, 277 MB, 10x10 km tile) [O].
3. CRS is UTM NAD83 per project, so tiles from different projects can differ in zone. Bare earth, NAVD88 [O item text says bare-earth, NAD83, UTM; datum cut off].
4. Not seamless across projects. Coverage is partial, check `total` in the API reply.
5. Use windowed reads (`rasterio.windows`) on the tiff. Tiling of the 1 m file not inspected.
ImageServer: `https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer` [O, JSON reply, data as of 2026-10-26]. Supports `exportImage` (bbox, size, `f=image`, format tiff) plus WMS/WCS. Good for a fast crop. Max export size is a server limit, I did not read it. Prefer the S3 COGs for repeatable builds.

### 1d. Bare-earth global options
| Model | Type | Res | Licence | Verdict |
|---|---|---|---|---|
| Copernicus GLO-30 | surface (DSM) | 30 m | free, notice [O] | default base |
| FABDEM (Fathom, from GLO-30) | terrain (trees and buildings removed) | 30 m | CC BY-NC-SA 4.0 for non-commercial, paid otherwise [M]. Fathom page I opened did not state it | exclude from default |
| FathomDEM / FathomDEM+ | terrain, ML | 30 m | CC BY-NC-SA 4.0 academic, commercial by purchase [M] | exclude |
| GEDTM30 v1.2.0 (OpenGeoHub, March 2026) | terrain, ML ensemble | 30 m | zenodo licence field `cc-by-4.0` [O API]. Record text says "Use for testing purposes only" [O] | only open global terrain model. Ask the owner before using. Records name files by 240 m, I did not confirm the 30 m file or whether it is a COG |
| 3DEP 1/3 and 1 m | terrain | 10 m, 1 m | public domain | US default |
Newer in 2026 beyond these: none found [M, not exhaustively searched].
Plan for the tree problem: the level wants the ground under the trees. World default = GLO-30 minus CHMv2 height where land cover is tree (crude, test it). US = 3DEP, already bare earth.
Recommendation: US sites 3DEP 1 m where `total>0`, else 1/3 arc-sec. Rest of world GLO-30, with GEDTM30 as an opt-in after the owner approves.

## 2. Land cover

### 2a. ESA WorldCover 2021 v200 (default) [O]
1. Bucket `esa-worldcover`, eu-central-1, anonymous [O registry]. Maps at `v200/2021/map/`, 2020 at `v100/2020/map/`.
2. File: `https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_<N|S>dd<E|W>ddd_Map.tif`. Tiles are 3x3 degrees, named by the SW corner on a 3-degree grid. Yosemite: `..._N36W120_Map.tif` (HEAD 200) [O].
3. Header [O]: COG, 36000x36000, uint8, tiles 1024, deflate, 7 overviews, EPSG:4326, pixel 8.33e-5 deg (about 9 m N-S), nodata 0.
4. Class codes [O, product user manual PDF Table 3, text extracted]: 10 Tree cover, 20 Shrubland, 30 Grassland, 40 Cropland, 50 Built-up, 60 Bare / sparse vegetation, 70 Snow and ice, 80 Permanent water bodies, 90 Herbaceous wetland, 95 Mangroves, 100 Moss and lichen. I saw 10, 90 and 100 in the extracted text; names for the rest are from memory [M] and match the 11-class claim.
5. Licence CC BY 4.0, "free of charge, without restriction of use" [O]. Attribution for maps [O esa-worldcover.org/en/data-access]: "(c) ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium". Dataset citation: Zanaga et al. (2022), ESA WorldCover 10 m 2021 v200, doi 10.5281/zenodo.7254221.
6. No newer version on the data-access page [O]. Update cadence on the registry says yearly, but only 2020 and 2021 exist.
7. Use the Terrascope STAC (`https://services.terrascope.be/stac/`) only if you want discovery. A direct grid math lookup is enough.

### 2b. Newer or finer
- Copernicus LCFM (Land Cover and Forest Monitoring): successor to WorldCover, 10 m, first global products June 2025, 2020-2024 planned [M, search snippets and a planning slide]. Not opened. Check land.copernicus.eu when we get to upgrade. Likely CLMS free licence.
- Esri / Impact Observatory 10 m annual LULC, 9 classes, 2017-2024. AWS bucket `io-10m-annual-lulc` (us-west-2, anonymous), STAC `https://api.impactobservatory.com/stac-aws/collections/io-10m-annual-lulc/items`, CC BY 4.0, tagged cog [O registry]. Credit "Impact Observatory, Microsoft, Esri". Fewer classes than WorldCover and no grass vs shrub split worth much. Good second opinion layer.
- Dynamic World: CC BY 4.0, 10 m, 2015-present [O], but only documented in Earth Engine. Needs an EE account. Skip.
- Annual NLCD Collection 1.1: CONUS 1985-2024, Landsat 30 m, on MRLC, EarthExplorer and USGS S3 us-west-2 [M, search result]. Not opened for licence or bucket path, USGS data is normally public domain [M].
- NLCD and WorldCover are both too coarse for 2-120 m flying. For finer masks, derive them from NAIP (below).

### 2c. NAIP as a mask source
- 4 bands R,G,B,NIR, typically 0.3 to 1 m, years 2010-2023 on AWS, public domain with attribution [O registry]. CONUS only.
- AWS buckets `naip-analytic`, `naip-source`, `naip-visualization` in us-west-2 are REQUESTER PAYS [O]. Reading needs AWS credentials. That breaks "no account". Keyless routes:
  a. USGS ImageServer `https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer` (mosaic about 0.6 m, 4 band, supports CIR and NDVI templates, `exportImage`) [O JSON reply].
  b. Planetary Computer STAC `https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip` (2010-2025 [O]) plus anonymous SAS token `GET /api/sas/v1/token/naip` returned a token with no login [O]. Token lasts about 15 min. Limits unknown. Licence field "proprietary", terms I did not read.
  c. Earth Search has a `naip` collection [O list], but its assets point at the requester-pays buckets [M].
- Mask idea: NDVI from the NIR band separates trees and grass from roofs and bare ground at under 1 m.

## 3. Canopy height

### 3a. Meta + WRI CHMv2 (default) [O registry, O bucket, O header]
1. Registry `registry.opendata.aws/dataforgood-fb-forestsv2/`. Bucket `dataforgood-fb-data` (us-east-1, anonymous). Prefix `forests/v2/global/dinov3_global_chm_v2_ml3/` with `chm/`, `metadata/`, `tiles.geojson` (58 MB index) [O listing].
2. Tile name: quadkey at zoom 10, 10 digits: `.../chm/<quadkey>.tif`. Yosemite 37.74, -119.59 = `0230103033`. HEAD 200, 378 MB [O]. Compute: web-mercator tile x,y at z10, interleave bits.
3. Header [O]: COG, 32768x32768, uint8, internal tiles 512, deflate, 7 overviews, EPSG:3857, pixel 1.194 m in mercator units (about 0.95 m on the ground at 38N). No nodata tag. Units (metres) and what value means "no data" I did not confirm. Read the `metadata/` folder and the paper.
4. Regional extras: `forests/v2/California/`, `forests/v2/gt/` (ground truth) [O listing]. Imagery year per pixel is in GeoJSON "observation date" files [O registry].
5. Licence: CC BY 4.0 [O registry]. Citation form: Meta and WRI (2026), "Version 2 High Resolution Canopy Height Maps (CHMv2)", imagery credit Vantor (c) 2016, accessed DATE [O].
6. Earlier claim "DINOv3 licence" is only half right. The DINOv3 licence covers code and model weights, which need an access request [O github]. The map files in the bucket are CC BY 4.0. Do not download or use the weights. Paper arXiv 2603.06382 says "meter-resolution", trained against airborne lidar CHMs [O abstract].
7. Because tiles are 40 km wide, always window-read a bbox, never download whole tiles. Reproject the window to the site UTM.

### 3b. Meta v1 [O]
- Same bucket, `forests/v1/alsgedi_global_v6_float/chm/<quadkey z9>.tif`. Yosemite `023010303.tif`, 831 MB [O HEAD]. Index `tiles.geojson` in the same folder (HEAD 200).
- Header: 65536x65536 uint8, my parse showed strips, one page, no overviews, so NOT a COG. Windowed reads work poorly. Treat as fallback only. CC BY 4.0 [O registry]. Resolution about 1 m (name suggests; registry did not say).

### 3c. ETH global canopy height 2020, 10 m [O project page]
CC BY 4.0, tile browser at `langnico.github.io/globalcanopyheight/assets/tile_index.html`, DOI 10.3929/ethz-b-000609802. Format, CRS and server not stated on the page. Cite Lang, Jetz, Schindler, Wegner (2023) Nature Ecology & Evolution. Too coarse for a drone view. Use only as sanity check.

### 3d. CHM from 3DEP lidar (US) [O partly]
1. Bucket `usgs-lidar-public` (us-west-2, anonymous). One folder per project, each with `ept.json`, `ept-data/`, `ept-hierarchy/` (Entwine Point Tile) [O listing]. Example `CA_SierraNevada_1_2022/ept.json`: laszip, 85.7 billion points, EPSG:3857 bounds, standard LAS attributes incl. Classification [O].
2. Not every project is there. The Yosemite 2019 project `CA_YosemiteNP_2019_D19` is NOT in the bucket listing. Its LAZ tiles come from `rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/...` via the TNM API with `datasets=Lidar%20Point%20Cloud%20(LPC)` [O]. Lidar in the bucket is project-level, so first find which project covers the bbox (TNM API or the `ept` folder list).
3. PDAL route [M, standard practice]: `readers.ept` with `bounds`, `filters.reprojection`, `filters.smrf` or use class 2 for ground, `writers.gdal` with `output_type=min` or `idw`. Make DTM from class 2, DSM from first returns (`max`), CHM = DSM - DTM. Same pipeline gives bare earth at about 1 m, better than any global ML DEM.
4. Cost: heavy, needs PDAL (conda, not pip on Windows). It is a separate lane. Do not build until the owner says.

## 4. Reference imagery (alignment check only)
### 4a. Sentinel-2 L2A COGs, keyless [O]
1. STAC: `POST https://earth-search.aws.element84.com/v1/search`, body `{"collections":["sentinel-2-l2a"],"bbox":[w,s,e,n],"limit":1,"query":{"eo:cloud_cover":{"lt":10}}}`. Worked, no key, returned `S2B_10SGG_20261111_1_L2A` [O].
2. Assets (COG, image/tiff cloud-optimized) on `sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/10/S/GG/2026/11/<id>/` : `TCI.tif` (true colour 10 m), `B04.tif`, `B08.tif`, `SCL.tif` [O hrefs]. CRS is UTM of the grid square.
3. Licence: free, full and open; notice "Contains modified Copernicus Sentinel data [year]" [M, standard Copernicus terms, not opened this run].
4. Throttling not documented on the pages I opened.
### 4b. NAIP: see 2c. Use the ImageServer `exportImage` for a keyless bbox crop.
### 4c. Common tile services: NOT to be cached or derived from [M, not opened this run, terms pages failed to render]
- Google Maps / Earth: terms forbid caching, scraping, bulk download and derived data outside the live API. No.
- Esri World Imagery and other ArcGIS basemaps: licensed for display in the service, caching or offline use needs a licence. No.
- Mapbox: Satellite is licensed through Mapbox terms, no storing or deriving outside tile cache rules. No.
- Bing Maps: same, tile use only through its API. No.
Rule: viewing in a map viewer to compare by eye is fine. Do not save tiles into the cache, do not train or trace from them.

## Contradictions with earlier research
1. CHMv2 maps are CC BY 4.0 on AWS. DINOv3 licence is for the model weights only.
2. OpenTopography: 50 calls a day and Enterprise key for software confirmed [O]. 3DEP 1 m through OT is academic only.
3. NAIP on AWS is requester pays, so it is not keyless there.
4. v1 canopy file is not a COG and is 830 MB per tile. v2 is a COG.

## Verified by opening
Copernicus, WorldCover, Meta v1 and v2 AWS registry pages; OpenTopography developers page; arXiv abstract 2603.06382; DINOv3 GitHub README; NAIP registry; io-lulc registry; esa-worldcover.org data-access; WorldCover user manual PDF (class table); 3DEP product page; ETH project page; Dynamic World catalog page; dataspace COP-DEM page; Zenodo GEDTM30 API record; TNM Access API (live reply); 3DEP ImageServer and USGS NAIP ImageServer (live JSON); Earth Search search and collections; Planetary Computer NAIP collection and SAS token endpoint; S3 listings for `usgs-lidar-public`, `dataforgood-fb-data`; HEAD and 128 KB range reads of Copernicus, WorldCover, 3DEP 1/3, 3DEP 1 m (HEAD only), CHM v1 and v2 tiles.

## Not verified
- FABDEM and FathomDEM licence text (only seen in search snippets); GEDTM30 30 m file name, COG-ness and tile layout.
- CHMv2 units, nodata, per-pixel imagery year; whether uint8 saturates at 255 m.
- 3DEP vertical datum (NAVD88 stated from memory), 1 m tile internal tiling, ImageServer export size limit.
- WorldCover class names other than 10, 90, 100; Copernicus DEM notice full wording.
- Annual NLCD bucket path and licence; Copernicus LCFM release state; Esri 2024 COG format.
- Terms of Google, Esri, Mapbox and Bing tile services (pages did not render); Planetary Computer and Earth Search rate limits and terms.
- Whether any bare-earth global model newer than GEDTM30 v1.2.0 exists in 2026.
