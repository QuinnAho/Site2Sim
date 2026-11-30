---
updated: 2026-11-30
type: research
source: a research agent read the pages below on 2026-11-30 and ran five small read-only requests to the FIA estimate service (numbers in section 3). Nothing was run on site data. [O] official page read, [P] paper read, [R] a number computed by the agent from a service reply. Claims from a search summary only are marked "snippet".
---
# Understory from inventory

Asked: the trees under the visible crowns (sub-canopy, saplings) are invisible from above and need a sourced count. Where does a real count come from, and how do we place it under crowns from a canopy height map. Read, not run on site data. Already held: 378 trees per ha at 10 cm and up and 2,265 saplings per ha from southern Ohio field plots ([[Forest Structure Rules]] S1, S3), species list ([[Species by Landform]]).

## 1. FIA plot tables (the source of truth)

- **Where.** FIA DataMart, one CSV per state and table, public, "can be downloaded and used by anyone" [O: DataMart page, FIA spatial data page]. Direct files, sizes read from the server headers on 2026-11-30: `OH_TREE.csv` 120.5 MB, `OH_SEEDLING.csv` 7.0 MB, `OH_PLOT.csv` 5.3 MB, `OH_COND.csv` 8.7 MB, all under `https://apps.fs.usda.gov/fia/datamart/CSV/`. Not downloaded.
- **Terms.** No licence is stated on the pages read. Only "can be downloaded and used by anyone". Exact coordinates need a material transfer agreement and are not for us [O].
- **Columns** [O: FIADB user guide v6.0, April 2014, a Phase 2 guide, tree and seedling chapters; the live service labels match]:
  - TREE: `PLT_CN`, `SUBP`, `TREE`, `CONDID`, `STATUSCD` (1 live), `SPCD`, `DIA` (inches), `HT` and `ACTUALHT` (feet), `CR` (crown ratio), `CCLCD` (crown class), `TPA_UNADJ` (trees per acre).
  - `CCLCD` codes: 1 open grown, 2 dominant, 3 codominant, 4 intermediate, 5 overtopped. Defined by light received [O].
  - SEEDLING: `PLT_CN`, `SUBP`, `CONDID`, `SPCD`, `TREECOUNT` (count, under 1 in dbh), `TREECOUNT_CALC`, `TPA_UNADJ`. Hardwood seedlings count only at 12 in (30 cm) tall or more [O]. Ohio is a North Central station, where the actual count is recorded, not "6 or more" [O, from the guide's station note].
  - Plot link: `PLOT.CN = TREE.PLT_CN = SEEDLING.PLT_CN`. Forest type: `COND.FORTYPCD`.
- **Expansion factors** [O, derived by the guide]. Trees 5.0 in and up are tallied on four 24 ft radius subplots: `TPA_UNADJ` 6.018 per acre per tree (14.9 per ha). Trees 1.0 to 4.9 in and seedlings are tallied on four 6.8 ft radius microplots: 74.965 per acre per stem (185 per ha). So one sapling on one plot stands for 185 stems per ha. One plot says very little about saplings. Pool plots.
- **Crown class is only a light rank,** not a position. No crown width is stored. Width comes from a diameter model.
- **Not in the public TREE table:** `AZIMUTH` and `DIST` (stem position on the plot). The FIAstemmap README says FIA no longer gives them out and users must ask Spatial Data Services [O]. So no real spatial pattern can be read from public data.
- **Fuzzing.** Public plot coordinates are moved at random within 0.5 mile, a few up to 1 mile. Privately owned forest plots are also swapped with an ecologically similar plot in the same county, 0 to 10 percent of them, up to 25 percent in total [O]. For us a plot near our site may not be on our ground. Use plots as a regional sample of a forest type, never as "the plot at our site".
- **Ways to read it.** (a) The CSVs above, plain pandas, joins as above. (b) EVALIDator / FIADB-API, a web service that returns estimates by any row and column grouping as JSON, with sampling error [O: API overview page]. (c) rFIA, an R package over the same CSVs. Not read, name only. Pick (a) for the build, (b) for cross-checks.

## 2. TreeMap (a 30 m map of FIA plot ids)

- **What.** A random forest picks, for each forested 30 m cell, the most similar FIA plot, using LANDFIRE rasters and climate. The raster stores a plot id (`TM_ID`, which matches the FIA plot `CN`) [O: raster gateway, Earth Engine catalog, archive page].
- **Versions.** 2016 (RDS-2021-0074), 2020 (RDS-2025-0031), 2022 (RDS-2025-0032, citation updated 2026-05-12), 2023 (RDS-2026-0038). A raster id download exists for 2020, 2022 and 2023 only [O: gateway]. A 2024 version is said to be due in fall 2026 (snippet, Earth Engine page).
- **Size.** The 2022 archive zip is 4.5 GB for the whole country [O: archive page]. No per-county download was found. Earth Engine hosts the bands (22, 30 m), so a window read is possible there [O]. The 2016 raster is 97,387 by 154,221 cells [O].
- **Tree lists.** A per-tree CSV for the imputed plots is in the archive: species, diameter, height, actual height, crown ratio, trees per acre, status [O]. It adds a live tree table with `TPA_LIVE` counted at more than 1 in, and `TPA_DEAD` at 5 in and up as band values [O: Earth Engine band list].
- **Licence.** No named licence. "Can be used without additional permissions or fees". Cite Houtman et al. 2025 for 2022 and Riley et al. 2021 for 2016 [O].
- **Accuracy.** For 2016, against 2,749 independent plots of 44 m radius: live cover within 10 percent in 60.9 percent of plots, height within 5 m in 73.0, forest type matched in 51.8, one of the top two species matched in 80.0 [O, read through a page reader]. For 2022 the page gives only agreement with the LANDFIRE targets (forest cover 94.3 percent, height 99.0) and defers to the 2016 paper [O]. The 2016 methods paper (Riley et al. 2022, Ecosphere) was not opened.
- **Not for stem counts.** The 2014 archive page says use beyond biomass and carbon "should be investigated by the researcher" [O]. Seedlings and small trees are not addressed. Validation is at plot level only.
- **Does a 30 m cell give a plausible tree list?** As a stand table, yes: one plot's trees scaled by `TPA_UNADJ` is a real forest of about 0.067 ha (5 in and up), roughly the size of a cell (0.09 ha). As that cell's real trees, no: the plot is a similar one from elsewhere, fuzzed, and 52 percent forest-type agreement says half the cells get a different type. A 1 km radius site is about 3,500 cells, so tens of distinct plot ids, not hundreds.

## 3. Numbers for our forest types

Source: EVALIDator estimate service, Ohio 2025 evaluation (`wc=392025`, expansion `EXPCURR`), live trees at least 1 in dbh on forest land, filtered to 12 southeast Ohio counties (Athens, Gallia, Hocking, Jackson, Lawrence, Meigs, Morgan, Perry, Ross, Scioto, Vinton, Washington), 462 forested plots. The counts and areas come from the service and the per-hectare figure is divided by the agent [R]. The county set is a pick, not a rule. Request shape: `https://apps.fs.usda.gov/fiadb-api/fullreport?wc=392025&snum=4&rselected=Forest%20type%20group&cselected=Diameter%20class:%202%20inch%20class%20to%2029&strFilter=PLOT.COUNTYCD%20in%20(9,53,73,79,87,105,115,127,141,145,163,167)&outputFormat=NJSON`. Area: `snum=2`. Seedlings: `snum=45`. The radius parameters (`lat`, `lon`, `radius`) were tried and had no effect, so the reply was statewide. Use the county filter.

Stems per hectare, live, by diameter class (2.54 cm per inch). Plots in brackets, standard error as percent of the estimate.

| class (in / cm) | oak-hickory (353 plots) | maple-beech-birch (75 plots) |
|---|---|---|
| seedlings, under 1 in, 30 cm+ tall | 7,580 | 6,640 |
| 1.0 to 2.9 / 2.5 to 7.4 | 813 (9%) | 554 (17%) |
| 3.0 to 4.9 / 7.6 to 12.4 | 252 (8%) | 185 (19%) |
| 5.0 to 10.9 / 12.7 to 27.7 | 223 | 199 |
| 11.0 to 20.9 / 28 to 53 | 100 | 100 |
| 21 in and up / 53 cm+ | 13 | 8 |
| all at 1 in and up | 1,402 | 1,046 |

Read: about 1,065 oak-hickory stems per ha sit between 2.5 and 12.4 cm. Adding the 5 to 10.9 in stems gives about 1,290 per ha of non-canopy stems. Trees at 5 in (12.7 cm) and up are 337 per ha. At 10 cm and up the count is about 440 (derived, half of the 3.0 to 4.9 class assumed above 10 cm). That agrees with the 378 per ha of southern Ohio field plots in [[Forest Structure Rules]] S1, which counted a different forest.

Crown class share by diameter class, all forest types of the 12 counties [R]:

| class (in) | dominant | codominant | intermediate | overtopped |
|---|---|---|---|---|
| 1.0 to 2.9 | 1% | 8% | 12% | 79% |
| 3.0 to 4.9 | 1% | 14% | 23% | 63% |
| 5.0 to 6.9 | 2% | 21% | 35% | 43% |
| 9.0 to 10.9 | 4% | 53% | 27% | 16% |
| 13.0 to 14.9 | 9% | 78% | 8% | 5% |
| 21.0 to 28.9 | 31% | 66% | 1% | 2% |

So under about 7 in (18 cm), most stems are intermediate or overtopped. From about 9 in up most are codominant, which is the visible canopy.

Species share of stems at 1.0 to 4.9 in, all types, 12 counties [R]: red maple 13.6, sugar maple 13.3, yellow-poplar 10.2, American beech 7.0, flowering dogwood 3.7, eastern redbud 3.6, sassafras 3.2, hophornbeam 2.9, sourwood 2.9, blackgum 2.9, pawpaw 2.8, white oak 2.7 percent. Oaks together 6.2 and hickories 5.2. At 5.0 to 12.9 in: sugar maple 14.7, red maple 11.6, yellow-poplar 10.3, white oak 4.3, black cherry 4.2, beech 3.5, American elm 3.0. Oaks 13.1, hickories 7.5. At 13 in and up oaks are 31.3 and hickories 8.9. This matches the rule that tolerant species fill the layer under the oaks.

Other numbers for comparison, from earlier notes:
- Field plots in Vinton and Lawrence counties (NE-299, opened in [[Forest Structure Rules]] S3): 2,265 saplings per ha (137 cm tall to about 6 cm dbh), 68,100 seedlings per ha. FIA gives about 3 times fewer small stems (2.5 cm cut) and about 9 times fewer seedlings (30 cm cut, microplots). Dogwood is 23 percent of NE-299 saplings and 3.7 percent here, which looks like the FIA tally after the dogwood decline, or a plot-design difference. Reason not checked.
- Hemlock: 1 plot in the sapling class and 2 to 3 in each larger class in these counties, so under 1 percent of stems. FIA cannot describe a hemlock gorge. Treat hemlock numbers as unsourced.
- Maple-beech-birch plot counts (75) are fewer, and SE are 15 to 20 percent. Use as a range.

## 4. Placement methods

- **Standard practice** is two layers. The overstory comes from the remote sensing (detected crowns). The rest comes from a stand table taken from plots, so the total reaches the inventory count. This is the logic of lidar plus inventory imputation work (snippet, a longleaf pine study using the canopy model to match field trees). I found no paper or tool that builds a full tree list from TreeMap plus a canopy height model and then places the hidden trees.
- **FIAstemmap** (R, MIT) maps FIA stems and crowns on a plot and estimates canopy cover. It needs plot positions that are no longer public, otherwise it assumes random crowns. It does not use a canopy model or TreeMap [O: README]. Not a fit.
- **Spatial pattern.** Small stems are clumped and larger ones near random, with clumps moving to gaps (Woodall, opened by an earlier note; Dysart, abstract only). See [[Forest Structure Rules]] S2. No number for a rule was found. No public data holds real stem positions.
- **Light and species.** Shade-tolerant species dominate under closed canopy. In gaps, small trees grow faster and fill them. In a harvest gap study in the southern Appalachians, oak and hickory exceeded 900 stems per ha and clustered on gap edges in 13 year old gaps (snippet, 2025 paper). A northern hardwoods review says gaps under about 5 m radius close sideways before saplings reach the canopy (snippet).
- **Spacing.** Nothing sourced for stems under crowns. Random spacing at 1,290 per ha has a mean nearest neighbour of 0.5 / sqrt(0.129) = 1.4 m (derived). Clumping makes it smaller.

## 5. Proposed method (an `understory` module)

Inputs: the detected crowns (position, height, crown radius) from the crowns lane. The canopy height raster at 1 m. The forest type layer (`usfs_bigmap`), reduced to oak-hickory, maple-beech-birch, or other. A stand table file built once from FIA.

1. **Stand table (offline, once).** Download the four Ohio CSVs (about 142 MB). Keep live trees on plots whose condition forest type falls in the group, in the 12 counties. For each group build rows of species, diameter class (2 in), crown class, height (median `HT`) and a weight from `TPA_UNADJ` summed over plots and divided by plot count. Join `SEEDLING` the same way. Write the table as a small CSV in `data/`, with source, year and the EVALID in the manifest.
2. **Target density.** Per forest type per hectare, as the 1 to 10.9 in classes minus the detected trees of that size. Start from 1,290 (oak-hickory) and 940 (maple-beech-birch), then subtract what the crowns lane already placed (it will cover most trees over 28 cm). Show the result in the report so the cut can be checked.
3. **Draw.** Sample stems from the stand table rows with probability equal to weight, giving species, dbh and height. Drop overtopped and intermediate stems into the zones below. Keep codominant stems only as top-up where the canopy model is not detected as a crown.
4. **Place.** For each hectare cell: (a) weight closed-canopy ground (canopy height 15 m or more within 3 m) at 1.0 and gap ground (canopy under 5 m) at 1.5 for stems under 7.6 cm, and 0.5 for larger stems. These two weights are design values, no source. (b) Reject a point closer than 1.0 m to another understory stem, or closer than 0.4 times the local crown radius to a detected trunk. (c) Cluster: 60 percent of small stems are drawn around random seeds in gaps, radius 4 m. (d) Height must be at most 0.7 times the canopy height above the point, else redraw. (e) Species by wetness: maple and beech in gorge and mesic cells, oak sprouts and sassafras on dry ridges, using [[Species by Landform]].
5. **Draw budget.** 314 ha (1 km radius) at 1,290 stems per ha is about 405,000 stems, more than the 47,870 trees counted before. Make only stems at 2 m tall and more into meshes, with an impostor or foliage card for the rest, or fewer. Decide after a frame cost measure on the 8 GB card. This is the real constraint.
6. **Checks.** PASS: non-canopy stems per hectare of the forest type within 25 percent of the table (970 to 1,610 for oak-hickory), oak under 10 percent of stems under 12.4 cm, no stem inside a canopy hole it should not be in, nearest neighbour mean at least 1 m. FAIL: a flat grid, or any stem within a detected trunk's crown core.

Size as a job: medium. About two days. Half a day for the FIA table builder with a test on a 10-plot fixture, one day for the placement module and its checks, half a day to measure frame cost. No Unreal step beyond reading the output as scatter points.

Alternative: TreeMap ids per cell as the stand table choice. Costs a 4.5 GB archive and a local-plot sample too small for saplings. Gain: better local species mix. My read: not worth it for the first build. Industry standard for a stand table is exactly the plot pool by forest type, which is what step 1 does. Add TreeMap later only for the species mix.

## Not verified

- Per-county TreeMap download, and whether the raster can be window-read from Earth Engine without an account. Not tried.
- TreeMap 2022 accuracy beyond agreement with its targets. The 2016 methods paper was not opened. 2016 accuracy figures were read through a page reader.
- The FIA guide read is version 6.0 (2014). The version 8.0 guide would not download. Column names were matched against the live service labels only for crown class, seedling counts and species.
- Heights by diameter class for small stems (`HT` in the TREE table) were not tallied. The 2 to 8 m range is from [[Forest Structure Rules]] S3.
- Seedling counts in FIA (30 cm cut, microplot) against 68,100 per ha in NE-299: the gap was not explained. Dogwood drop not explained.
- Hemlock gorge understory: no source. Beech bark disease and ash loss effects on the counts were not checked.
- Placement weights (1.5 gap, 0.4 crown radius, 60 percent clustered, 0.7 height cap, 1.0 m spacing) are design starting values.
- Edge effects of the 12 county pick, and the 2025 evaluation's own coverage. The service reply covers all inventory years in the 2025 evaluation.
- Nothing was run on our site data.

## Sources

- FIA DataMart page: https://research.fs.usda.gov/products/dataandtools/fia-datamart [O]
- FIA DataMart CSV files, headers only: https://apps.fs.usda.gov/fia/datamart/CSV/OH_TREE.csv and the SEEDLING, PLOT and COND files [O]
- FIADB user guide v6.0 Phase 2, April 2014: https://arb.ca.gov/regact/2014/capandtradeprf14/4_FIADB_user%20guide_6-0p2_5-6-2014.pdf [O, tree table, seedling table, expansion factors]
- FIA spatial data services, fuzzing and swapping: https://research.fs.usda.gov/programs/fia/sds [O]
- FIADB-API overview and parameter lists: https://apps.fs.usda.gov/fiadb-api/ and /fullreport/parameters/snum, /wc, /rselected [O]
- TreeMap raster gateway: http://data.fs.usda.gov/geodata/rastergateway/treemap/ [O]
- TreeMap 2022 archive: https://www.fs.usda.gov/rds/archive/catalog/RDS-2025-0032 [O]
- TreeMap 2016 metadata: https://www.fs.usda.gov/rds/archive/products/RDS-2021-0074/_metadata_RDS-2021-0074.html [O]
- TreeMap 2014 metadata: https://www.fs.usda.gov/rds/archive/products/RDS-2019-0026/_metadata_RDS-2019-0026.html [O]
- TreeMap 2022 Earth Engine page: https://developers.google.com/earth-engine/datasets/catalog/USFS_GTAC_TreeMap_v2022 [O]
- TreeMap 2026-1 Earth Engine page: https://developers.google.com/earth-engine/datasets/catalog/projects_gtac-data-publish_assets_TreeMap_Product_Version_2026-1 [O]
- TreeMap overview: https://research.fs.usda.gov/firelab/products/dataandtools/treemap-tree-level-model-united-states-forests [O]
- FIAstemmap: https://github.com/firelab/FIAstemmap [O]
- Gap regeneration and gap-size notes: search summaries only (Southern Appalachian gap study 2025, northern hardwood review) [snippet]
