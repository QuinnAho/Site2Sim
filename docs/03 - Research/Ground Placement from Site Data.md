---
updated: 2026-11-30
type: research
source: a research agent read the pages linked below on 2026-11-30 (abstracts, agency pages and some full text through a page reader) and ran nothing on site data. Snippet means seen only in a search summary. Unreadable PDFs are abstract-level only.
---
# Ground placement from site data

Asked: what real data decides where grass, ferns, forbs, moss, litter depth, mud, bare soil, talus and stream stones go. Read, not run. Map data sets bounds, never the ground's texture (D-022). Already held: the moisture index ([[Species by Landform]]), litter loads ([[Forest Structure Rules]] S4, S9), NDVI cuts ([[Land Cover Mapping]]).

## 1. Data layers

| Layer | Predicts | Cannot tell | Res | Licence | Source |
|---|---|---|---|---|---|
| NAIP 4-band, NDVI | Open ground: grass vs bare vs rock where no canopy. Leaf-on, so green means live leaf | Anything under a closed canopy. No study found that reads herbs or ferns under leaf-on deciduous cover; understory signal "fades as the canopy closes". Konza study: NDVI added little | 0.6 m recent | Public domain not confirmed on the pages read | [FSA 4-band sheet](https://www.fsa.usda.gov/Internet/FSA_File/fourband_info_sheet_2015.pdf), [NAIP/USGS](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-aerial-photography-national-agriculture-imagery-program-naip), [understory snippet](https://www.mdpi.com/2072-4292/17/13/2224/htm) |
| Canopy height model (CHM), gap/openness | Light class: gap, edge, closed. Height bands for grass vs shrub | Real light (no sun path from CHM alone), species | 1 m | ours (Meta CHM, see Land Cover Mapping) | Venier lidar understory study below |
| Lidar-derived understory density | 0.5 to 3.5 m layer density from point clouds: R2 0.62 to 0.65 fixed, 0.87 with stratum, 15 returns per m2, one Ontario site | Herb or fern cover on the floor. Needs the point cloud, 6+ pulses per m2 | 1 m voxel | 3DEP public domain | [Venier 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6881062/), [3DEP licence](https://registry.opendata.aws/usgs-lidar/) |
| Moisture index (IMI), TWI, depth-to-water | Wet vs dry floor. Mesic plots hold more forbs; richness 65 species per 32 m2 plot (23 to 106) | Cover amount. In a boreal test the moisture index explained composition only weakly | 7.5 to 10 m | derived | [Hutchinson 1999](https://research.fs.usda.gov/treesearch/11587), [boreal DTW](https://www.cclmportal.ca/resource/utilizing-topographic-moisture-index-characterize-understory-vegetation-patterns-boreal) |
| Aspect and heat load | Warm dry faces vs cool moist faces; sets moss and fern vs blueberry bias | Not tested against ferns in Ohio | 1 m, resample | derived | [Species by Landform](Species%20by%20Landform.md) |
| Distance to streams (NHD, our flowlines) | Mud, stone, wet fern strip | Width of the wet zone, needs slope and terrace height | 1 m | public domain | ours |
| SSURGO drainage class, hydric rating | Poorly drained and hydric map units, so mud and sedge on flats | Anything finer than the map unit; shallow sandstone soils | county map units | NRCS public data, licence line not read | [WSS brochure](https://www.nrcs.usda.gov/sites/default/files/2023-08/WSS-brochure_1.pdf), [fields](https://geo.epa.ohio.gov/arcgis/rest/services/geology/Geology/MapServer/1) |
| NWI wetlands | Wet polygons | "Reconnaissance level"; made on 1:24,000 quads; a state agency says forested and slope wetlands and wetlands under about 1 acre are missed (snippet) | polygon | none stated | [FWS limits](https://www.fws.gov/node/264582), [state note](https://ecology.wa.gov/about-us/accountability-transparency/partnerships-committees/voluntary-stewardship-program/wetland-resources) |
| LANDFIRE EVT | Broad type, bounds | Ground layer; 30 m | 30 m | CC0 | [LF 2025 metadata](https://landfire.gov/sites/default/files/metadata/LF2025/CONUS/LF2025_EVT_CONUS.xml) |
| Slope, curvature, local relief (3DEP 1 m) | Talus, bare steep ground, stone at stream | Rock type | 1 m | public domain | [3DEP](https://registry.opendata.aws/usgs-lidar/) |

Spring ephemerals take 50 to 100 percent of their yearly carbon before canopy closure ([snippet](https://par.nsf.gov/servlets/purl/10587811)).

## 2. Methods

| Method | Needs | Output | Fit here |
|---|---|---|---|
| Rules and scores from layers | Rasters we have | Ground masks and weights | Fits. Matches the pipeline and D-022. Checkable |
| EcoBrush, [Gain 2017](https://diglib.eg.org/items/70e40ede-02cf-4508-b502-46605624ae76/full) | A precomputed ecosystem database by temperature, rainfall, sunlight, slope; brushes for age, density | Plant sets up to 5 x 5 km. Succession, self-thinning, underbrush | Idea fits (a lookup keyed by terrain). Its databases are made from a simulation, not from real places. Full text unreadable here |
| Ecosystem plus erosion, [Cordonnier 2017](https://history.siggraph.org/?p=102457) | Elevation map, simulation of rock, sand, humus, grass, shrubs, trees | Terrain and plants together | Does not fit. It changes the ground; D-022 forbids that |
| Synthetic silviculture, [Makowski 2019](https://80.lv/articles/002sgr-generating-procedural-plant-ecosystems) | Climate and per-species response, light by shadowing | Up to 90K plants, shade-driven die-off | Tree level. Not a ground cover method |
| Learned from imagery | Labelled points | Classes | Needs labels we lack. Under-canopy not visible in NAIP anyway |

Digital twins: Cesium for Unreal has no tree or ground-cover spawner from a raster. Staff point to a Niagara system fed by the overlay texture ([thread](https://community.cesium.com/t/raster-tree-cover-data/18822)). Flight Simulator reads hints from imagery such as shadows and fills the rest procedurally ([TechCrunch](https://techcrunch.com/2020/08/17/meet-the-startup-that-helped-microsoft-build-the-world-of-flight-simulator)); no rule list is public. Unigine maps landcover masks to vegetation types and warns of square edges at coarse density ([docs](https://developer.unigine.com/docs/2.12/editor2/landscape_tool/generate_vegetation)). Standard practice is a mask-driven scatter with per-class density, as proposed here.

## 3. The real place (Hocking Hills)

| Landform | What was found | Source |
|---|---|---|
| Dry sandstone ridge | Acidic sandstone soil, acid-loving plants, moss and lichen at field edges; club-moss on acid sandstone. Blueberry 52 percent of plots on dry ridges (frequency, not cover) | [OSU Deep Woods](https://u.osu.edu/pteridium/deep-woods-the-appalachian-gametophyte-and-ohio-geobotany), Forest Structure Rules S4 |
| Slopes, mesic | Higher forb richness than xeric plots | [Hutchinson](https://research.fs.usda.gov/treesearch/11587) |
| Hemlock ravine, gorge floor | Ferns, wildflowers, birch, hemlock; canopy so closed in spots that sun never reaches the floor; Christmas and cinnamon fern named, no cover values (snippet) | [Deep Woods snippet](https://u.osu.edu/madelynm/deep-woods) |
| Cliff and rock faces | Mosses and lichens on Black Hand Sandstone give it a green look | [Ohio DNR](https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/geology/OhioGeologyEXTRA_ExploreNewTrailsHockingHills_20171006.pdf) (snippet) |
| Stream terrace | Litter FH layer least here (Forest Structure Rules S9); mud and bare soil: no source |  |
| Season | Leaf-off litter and spring bloom before leaf-out; ferns peak in summer (snippet) | [snippet](https://u.osu.edu/madelynm/deep-woods) |

No percent cover numbers by landform were found. Moss cover, bare soil and mud have no Hocking number. Soil series by landform in Hocking County was not found.

## 4. Proposed method

1. Bounds first: NAIP and CHM give open, edge and closed cells; slope gives rock and talus. Nothing is painted from the image.
2. Light score = CHM class (gap, edge, closed), with a fixed leaf-off bonus for the spring look.
3. Wet score = IMI, plus stream buffer, plus SSURGO drainage and NWI as bounds only.
4. Grass, forbs: open or gap cells, rising with wet score. Ferns: closed cells, mesic or gorge flag.
5. Moss: rock faces, steep cells (slope over 40 deg) with high wet score. Litter depth: scaled by the S9 loads, thinner on terrace and wet cells.
6. Mud and wet soil: low slope, within the stream buffer or hydric. Bare soil: steep open cells, trail edges, low light. Talus: slope 25 to 40 deg and rough. Stream stones: stream buffer, steep reach.
7. Check: place 30 labelled points from NAIP in open ground and flat photos in gorge floors; count agreement by class. PASS only if each class beats chance; a flat 50 percent fails.
8. Weights live in a tuning file. They are starting values.

## Not verified

- Every threshold above is a design starting value, not a measured number.
- No source gives percent cover of ferns, moss, mud or bare soil in Hocking Hills.
- Unreadable (binary PDF or blocked): Gain 2017, Cordonnier 2017, Ecormier-Nocca 2021, Makowski 2019 full text, a Chalmers twin paper, Deep Woods vegetation paper, USDA ecological site pages.
- Not found: CARLA and AirSim ground cover; sun-hours or gap fraction from a canopy model against floor plants; SSURGO scale and licence wording; NAIP public-domain wording.
