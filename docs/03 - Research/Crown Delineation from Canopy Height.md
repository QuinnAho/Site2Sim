---
updated: 2026-11-30
type: research
source: a research agent read the pages linked below on 2026-11-30 and ran small checks on made-up grids (marked [R]). Nothing was run on site data. [O] official page or source file read, [P] paper read, [A] abstract or search summary only, [R] run on a synthetic grid.
---
# Crown delineation from canopy height

Asked: how to cut a 1 m canopy height model into one crown per tree in closed broadleaf forest (Hocking Hills, lat 39.43, lon -82.54, 1 km radius), which watershed call to use, how good the canopy input is, and whether lidar should replace it. Feeds the next lane (one tree per crown, marker-controlled watershed). Terrain notes: [[Terrain Tools]]. Oak crown sizes: [[Oak Crown Reference]].

## 1. Crown delineation methods on a CHM

| Method | Idea | Parameters (source) | Fit here |
|---|---|---|---|
| Local maxima, fixed or variable window (Popescu and Wynne 2004) | A cell is a top if it is the highest in a window that grows with height | lidR `lmf(ws, hmin = 2, shape = "circular")`. `ws` can be a function of height, for example `x * 0.07 + 3` [O]. ForestTools `vwf(CHM, winFun, minHeight)`: the function returns the window **radius**, example `x * 0.06 + 0.5` [O]. lidR's `ws` is a window size, not a radius, so mind the factor 2 when porting numbers [A] | What we have now (radius 0.1 h, 2 to 5 m). The 2004 deciduous coefficients were not found, so none are quoted |
| Pit-free CHM (Khosravipour 2014) | Build the CHM from layers of the point cloud at height cuts, so lone pits do not make false tops | lidR `pitfree(thresholds = c(0, 2, 5, 10, 15), max_edge = c(0, 1))` [O] | Needs a point cloud. Not for CHMv2 |
| Marker-controlled watershed | Flood the inverted CHM from the tops. Boundaries fall in the valleys between crowns | Needs tops, smoothing, a height floor | The planned method. Strong on valleys, weak on flat-topped touching crowns |
| Dalponte 2016 region growing (lidR `dalponte2016`) | Grow each top outward cell by cell | `th_tree = 2`, `th_seed = 0.45`, `th_cr = 0.55`, `max_cr = 10`. A cell joins if it is above th_tree, above th_seed times the top's height, above th_cr times the region's current mean height, and within max_cr cells (diameter in pixels) [O: lidR source, the C++ loop was not read] | Good second pass: caps crown size and drops low cells |
| Silva 2016 (lidR `silva2016`) | Give every cell to its nearest top (Voronoi), then trim | `max_cr_factor = 0.6`, `exclusion = 0.3`. Keep a cell if it is at least 0.3 times the tree's top height and within 0.6 times the top height of the top [O]. 0.6 h is a very wide radius for an oak (see section 5) | Cheap, scipy only (a distance transform with indices gives the nearest top). Ignores valleys |
| Multi-scale watershed (Canfora and others, arXiv 2606.26194, urban lidar, 0.5 m CHM) | Three passes. Small: smoothing sigma 0.5 m, h-maxima 1 m, area under 10 m2. Medium: 1.5 m, 2 m, 10 to 50 m2. Large: 3.0 m, 4 m, over 50 m2. Finer scales win on overlap | [P, read to char 100000 of 158000]. No own detection rate | Idea fits: fewer lobes on big crowns. Their biomass slope suggests large trees stay under-segmented |
| Variable window from a crown-radius regression, then re-split of under-segmented crowns by shape (Liu and others, Remote Sensing 2024) | Window from the lower bound of the prediction interval of crown radius against height | F1 0.892 over six plots [A: search summary, full text 403] | Closest match to our big-crown problem. Rule details unread |
| Point-cloud method for closed deciduous forest (Hamraz, Contreras, Zhang 2016, Kentucky) | Steepness and height from the point cloud, tallest tree first | 94 percent of dominant and co-dominant trees found, 13 percent false, about 62 percent of lower trees found, 15 percent false, 77 percent overall [A: abstract page]. Leaf state not stated | Shows what a point cloud gets in forest like ours. CHM methods do worse |
| Deep learning on CHM or RGB (Mask R-CNN and others) | Learned crowns | Beat marker watershed in one 2024 ISPRS study [A] | Needs labels. Not for now |

### Accuracy on broadleaf, from what was found

- Five automated lidar methods at Harvard Forest: 51 to 59 percent aggregated plot accuracy. Conifers 64 percent, broadleaf 42 percent. Method choice mattered less than crown form, tree size and species mix. Authors blame spreading broadleaf crowns whose tops are hard to find (Hastings and others 2020) [A: abstract via Crossref, full text 403].
- Alpine benchmark of eight tree detectors: 47 percent matching overall, best in single-layer conifer stands, no broadleaf split found (Eysn and others 2015) [A].
- Dense leaf-on canopy: a watershed accuracy of 65.5 percent against 87.8 percent in sparse stands, quoted from Berra and Gaulton 2021 inside the Canfora paper [P, second hand].
- No source gave crown **area** error for closed deciduous canopy on a 1 m CHM. Not found.

### Failure modes and fixes

| Failure | Cause | Fix used in the sources |
|---|---|---|
| Over-segmentation of big crowns with several lobes | Many small maxima on one crown | Smooth harder, or h-maxima with a depth of 2 to 4 m for big crowns (Canfora). Merge by crown shape (Liu) |
| Under-segmentation of touching crowns | No valley between flat-topped crowns | Variable window, then re-split segments too wide for their height (Liu) |
| Small trees missed under big ones | Height floor and smoothing | Not solvable on a CHM. A point cloud is needed (Eysn, Hamraz) |
| Pits in the CHM | Gaps in first returns | Pit-free CHM (Khosravipour) or a Gaussian smooth |

## 2. scipy `watershed_ift` against scikit-image `watershed`

| | `scipy.ndimage.watershed_ift` | `skimage.segmentation.watershed` |
|---|---|---|
| Signature | `(input, markers, structure=None, output=None)` [O] | `(image, markers=None, connectivity=1, offset=None, mask=None, compactness=0, watershed_line=False)` [O] |
| Input type | uint8 or uint16 only, else `TypeError` (source, `_measurements.py`) [O] | Any numeric. Lowest values are flooded first [O] |
| Markers | Integer array, same shape. Negative values are background markers processed last. Output takes the marker dtype, so int16 markers cap the id count at 32767 [O, R] | Int array, 0 means no marker [O] |
| Mask | None | Yes, `mask` |
| Connectivity | `structure`, default 4-neighbour [O] | Default 1 (4-neighbour) [O] |
| Speed, 2000 x 2000, about 4900 markers, scipy 1.15 [R] | 0.8 s (uint16 input), 1.2 s with a 3 x 3 structure | 1.8 s float64, same with a mask |

**Quirk that matters (read in C source, then confirmed [R]).** The C code (`NI_WatershedIFT` in `ni_measure.c`) prices each step with the absolute difference between two neighbouring input values, `|input(p) - input(v)|`, and a path costs the largest step on it. It does not use the pixel value. That is a flood over the gradient, not over a landscape. Fed an inverted CHM, the boundaries sit on the steepest slope and not in the valley. On a synthetic 600 x 600 grid of 145 cone-shaped crowns with known truth, scikit-image matched the truth on 63 percent of cells (99.7 percent inside a canopy mask) and `watershed_ift` on 1 percent (19 percent with a background marker). One region took 99 percent of the grid. The scipy docs say nothing of this. So `watershed_ift` is **not** usable on a CHM directly. A 1-D check showed the same: on a plateau it gave cells to the far marker.

The test grid is synthetic, and the scikit-image agreement figure is against my own truth rule, so read it as direction only. scikit-image is not in the project environment yet. Adding it is the owner's call (new dependency).

Other ways, no new dependency: a heap-based flood written in Python (about 4 million cells, slow, not timed), or Silva-style nearest-top assignment plus Dalponte-style trimming.

## 3. CHMv2 against a lidar CHM for crown work

Read: arXiv 2603.06382 (Brandt and others, March 2026), HTML version, to character 100000 of 109629 [P].

- Trained on airborne lidar CHMs. 1 m output from imagery of about 0.6 m ground sample distance. About 80 percent of images are from 2018 to 2020.
- Errors on lidar test sets: MAE 3.0 m, bias 0.0 m (SatLidar v2, all heights). MAE 1.4 m, R2 0.93, edge error 0.53 (NAIP-3DEP aerial set). The older CHMv1 had bias 2.6 m and MAE 4.3 m on the first set.
- Tall canopy: "CHMv2 still underestimates the upper tail of canopy height distributions", worst for very tall forest and emergent crowns. No MAE or bias number for 20 m or 30 m was given in the text I read. This matches what our site shows.
- Crowns: no individual-tree or crown-level number. Only "noticeable improvements in crown delineation" and sharper edges (edge error down from 0.77 to 0.53). Results can still be blurry.
- Mean image geolocation error 8.7 m (Maxar). A CHMv2 crown is not tied to a real tree position to better than that. For placement, it is a stand pattern, not a survey.
- The summary tool read the output as "integer-meter pixel values". If true, the grid has plateaus and ties. Check the dtype in our cache before smoothing choices.
- Smoothing: nothing given. The model output is already smooth, with edge blur. Our 1-cell smooth is light.

Verdict: usable for a stand-like crown pattern with random-looking error of 1 to 3 m in height. Not a ground truth for crown outlines.

## 4. Lidar for this site

TNM Access API, Lidar Point Cloud dataset, a 330 m box at the centre, 5 hits [O, run as a small HTTP read]:

| Project | Tiles | Note |
|---|---|---|
| OH_Statewide_Phase2_2020_B20 (work unit Phase2_2_2020), 4 tiles, 17 to 27 MB each | BS19560520, 19560521, 19570520, 19570521 | The best one |
| OH_SOUTH_2007 | one tile, 4.6 MB | Old, low density. Skip |

For the best one:

- **Year and season:** collected 7 March to 13 April 2021 (the block holding Hocking County; tile metadata XML). InPort lists no leaf state, only dates and "no snow". Mid-March to mid-April in southern Ohio is **leaf-off** (my inference from the dates).
- **Quality level:** QL1, nominal pulse spacing 0.35 m, sensor Leica Terrain Mapper, Woolpert, USGS base specification 2021 rev A (NOAA InPort record 70095) [O]. Classes 1, 2, 7, 9, 17, 18, 20.
- **Density:** the one tile I opened by header (a ranged read of 400 bytes) is 1250 ft square (about 145,000 m2) with 2,511,870 points. That is about 17 points per m2, all returns [R, header only]. The same tile is 17.3 MB, about 7 bytes a point.
- **Licence:** no licence named. USGS 3DEP is public domain per the AWS registry page cited in [[Ground Placement from Site Data]]. The tile metadata only asks for acknowledgement and carries a disclaimer.
- **EPT:** yes. `usgs-lidar-public/OH_Statewide_Phase2_2_2020/ept.json` is served (HTTP 200), 84.3 billion points, EPSG:3857, `laszip` data, dimensions include ReturnNumber, Classification, ScanAngleRank. The site falls inside its bounds, and the root hierarchy has nodes at depth 6 over the site (deeper nodes not walked). The bucket also lists the neighbouring Phase 1, Phase 2 and Phase 3 projects for other parts of the state.
- **Size for a 2.5 km box:** 6.25 km2 x 17 points per m2 is about 108 million points, about 750 MB of LAZ, if read at full depth (estimate from one tile, not measured on the EPT).

**Lightest way to a 1 m CHM on Windows:** the path in [[Terrain Tools]] step 2. `laspy[lazrs]` (lazrs 0.9.0 has cp313 win_amd64 wheels, checked on PyPI JSON) reads each EPT node `ept-data/D-X-Y-Z.laz`. Walk the octree from `ept-hierarchy`, keep nodes touching the box, drop classes 7 and 18, then bin in numpy: DSM is the cell maximum Z, DTM comes from class 2, CHM is DSM minus DTM, clipped at 0. Fill small holes by closing or the pit-free idea on the point cloud. About 150 lines. Time not measured.

**What leaf-off does to deciduous crowns.** Sources are thin here:

- A UAV study on a planted stand reports 0.98 individual tree detection leaf-off against 0.88 with partial leaf, and says leaf-off gives truer tree heights [A: search summary]. A 2023 study found point-cloud seed picking beat CHM seed picking on leaf-off data [A].
- Leaf-off makes ground and trunks easier to see, so point-cloud methods gain [A].
- For a CHM: first returns land on bare branches, so the crown is a sparse net. A max-Z grid at 1 m gets holes and small pits, and tops may read a little low where fine twigs sit. No number for oak or hickory was found. Hemlock and other evergreens keep their foliage and stay solid.
- Both effects argue for a point-cloud top finder, not a CHM-only one, if we go this way.
- CHMv2 imagery is mostly leaf-on 2018 to 2020. Lidar is leaf-off 2021. A merge needs a co-registration step (8.7 m image error).

## 5. Proposed method

For CHMv2 now (design starting values, not measured; weights in a tuning file):

1. Set cells under 2 m to 0 (`th_tree`). Smooth with a Gaussian of sigma 1.5 cells. This also breaks integer plateaus.
2. Find tops with a height-dependent circular window. Start at radius 0.1 h clipped 2 to 5 m (today's rule, units: radius). Check tops per crown against the oak crown sizes in step 5 before changing it.
3. Merge false tops: for each pair of touching segments, if the saddle height is more than 90 percent of the lower top, merge them. Start at 90 percent. This is my rule, no source. It stands in for h-maxima (Canfora use 1 to 4 m depending on crown area).
4. Run a marker watershed on the negative smoothed CHM with `mask = CHM > 2 m` (scikit-image). The scipy call is out (section 2).
5. Cap each segment: radius at most 0.25 h, cells below 0.45 of the top height removed (Dalponte `th_seed`). An oak crown width is 0.32 to 0.39 of its height ([[Oak Crown Reference]]), so a radius of 0.25 h is a safe ceiling. Silva's 0.6 h is too wide here.
6. Split rule for segments too wide for their height: if area is over pi x (0.25 h)^2 or the shape is far from round (area to bounding circle under 0.5), re-run steps 3 to 4 inside the segment with a smaller merge threshold (80 percent).
7. Check on a fixture: crowns of known size on a synthetic CHM, plus the site's 51 percent crown cover. PASS only if cover rises and no segment exceeds the cap. A flat tie to today's number fails.

Should a lidar CHM be the canopy module? **Yes as a second module behind the same slot, not a rewrite.** Reasons: a real height (CHMv2 reads tall canopy short), real positions (CHMv2 image error 8.7 m), and the 2021 QL1 point cloud is on a public bucket with a free licence. Cost: one lane for the EPT reader, grid and ground check (the Terrain Tools experiment 2, about 150 lines plus the compare against the 3DEP DEM), a second for tops from the point cloud and the leaf-off hole filling. Hold until the owner decides, since it adds laspy and lazrs (and scikit-image for either path). It is a swap in the canopy slot, so the watershed lane does not wait for it.

## Not verified

- The Popescu and Wynne 2004 deciduous window coefficients: not found, none quoted.
- Khosravipour 2014 full text and the Dalponte 2016 and Silva 2016 papers themselves. Parameters are from lidR's source and docs only, and the lidR C++ growth loop was not read.
- Hastings 2020, Liu 2024, Eysn 2015 and the leaf-off studies: summaries only (publisher pages 403).
- Any crown area error for closed deciduous canopy on a CHM. None found.
- Whether CHMv2's grid holds whole-metre values.
- The leaf-off state of the 2021 flight (inferred from dates), point density over the whole site (one tile header), the 750 MB size, and any read speed.
- My synthetic watershed tests used my own truth rule. The scipy cost rule is from the C source I read.
- scikit-image's Windows wheel for the project's Python (not rechecked this session).
- Nothing was run on the site's data.

## Sources

- lidR `its_dalponte2016`, `its_silva2016` source, `algorithm-its.R` [O]: https://raw.githubusercontent.com/r-lidar/lidR/master/R/algorithm-its.R
- lidR `lmf` source [O]: https://raw.githubusercontent.com/r-lidar/lidR/master/R/algorithm-itd.R
- lidR `pitfree` source [O]: https://raw.githubusercontent.com/r-lidar/lidR/master/R/algorithm-dsm.R
- ForestTools `vwf` [O]: https://rdrr.io/cran/ForestTools/man/vwf.html
- scipy `watershed_ift` docs and source [O]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.watershed_ift.html , https://raw.githubusercontent.com/scipy/scipy/main/scipy/ndimage/_measurements.py , https://raw.githubusercontent.com/scipy/scipy/main/scipy/ndimage/src/ni_measure.c
- scikit-image `watershed` [O]: https://scikit-image.org/docs/stable/api/skimage.segmentation.html#skimage.segmentation.watershed
- CHMv2, Brandt and others [P]: https://arxiv.org/html/2603.06382
- Canfora and others, multi-scale watershed [P]: https://arxiv.org/html/2606.26194
- Canfora and others, watershed against region growing, Bologna [P, no accuracy numbers]: https://arxiv.org/html/2607.27018
- Hamraz, Contreras, Zhang 2016 [A]: https://arxiv.org/abs/1701.00198
- Hastings and others 2020 [A]: https://api.crossref.org/works/10.3390%2FRS12020309
- Eysn and others 2015 [A]: https://hal-sde.archives-ouvertes.fr/hal-01170682
- Khosravipour and others 2014 [A]: https://dx.doi.org/10.14358/PERS.80.9.863
- Popescu and Wynne 2004, PE&RS 70(5), 589-604 [named only]
- USGS TNM Access API, project tile metadata, and NOAA InPort 70095 [O]: https://tnmaccess.nationalmap.gov/api/v1/products , https://www.fisheries.noaa.gov/inport/item/70095
- EPT bucket [O]: https://usgs-lidar-public.s3.amazonaws.com/OH_Statewide_Phase2_2_2020/ept.json
