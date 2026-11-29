---
updated: 2026-11-29
type: research
source: a research agent read the sources listed below on 2026-11-29 (papers and Forest Service reports opened and text-extracted, pages fetched) and ran nothing on the site data. Items marked snippet were seen only in a search summary.
---
# Species by landform (nature rule N2)

> [!note] Orchestrator review, 2026-11-29
> - Asked for by the owner: nature rules and how to apply them. It is the source N2 lacked ([[Nature Rules - Approaches]]). Read through by the orchestrator, and the weights checked against the table: 40/30/20/10 with a soil layer, 50/35/15 without one (Dyer 2001, through a secondary source).
> - The index sorts oak against yellow poplar and black cherry by class. Per-species curves were not found, so the first per-species values are placeholders.
> - Hemlock, hickory, tulip poplar and sycamore have no close Quixel stand-in. That limits what N2 can show on screen until the species gap is solved.
> - Correction, 2026-11-29: section 5's "black locust, exact" row is wrong. No black locust pack exists among the 44 Megaplants listings ([[Quixel Tree Library]]). N2 is built as lane n2 ([[n2 nature species]]).

Rule N2 from [[Nature Rules - Approaches]]: inside each forest type group's mix, species move to the landform they favour, and the group's totals stay. This note says what the sources give for Hocking Hills and how to build it. Measured data never moves (D-022). Only the species column changes.

## Recipe

1. **Build a moisture index from `height.tif`.** Resample to 7.5 to 10 m (the index was built at 7.5 m; at 1 m the curvature and flow terms are noise). Compute hillshade (sun azimuth 22.5 deg, altitude 45 deg), flow accumulation, and curvature. Score each 0 to 100. Combine as the Integrated Moisture Index (IMI): with no soil layer, 0.50 hillshade + 0.35 flow + 0.15 curvature. With a soil water layer, 0.40 + 0.30 + 0.10 + 0.20 soil.
2. **Class the index.** Xeric 0 to 35, intermediate 35 to 50.6, mesic 50.6 to 100 (three classes). Dyer splits mesic again at 70 and calls 71 to 100 hydromesic. Add flags from our own layers: stream buffer (`flowlines`), ridge (top position), and gorge (steep with high local relief).
3. **Assign species by rank, not by redraw.** Per forest type group: sort its trees by IMI. Sort the group's species by their optimum IMI. Hand out each species its original quota (group size times its mix share) down the sorted list. Blend with the old random draw by a strength `lambda` and add a rank jitter. Counts per species per group stay exact. Detected tree tops, heights and crown radii are never touched. Mark each changed tree as ruled.
4. **Keep the numbers in a tuning file.** See question 4.

## Strongest source

Iverson, Dale, Scott and Prasad 1997, and the 2003 chapter that reuses it. Southeast Ohio, unglaciated Allegheny Plateau, same ground as Hocking Hills. It gives the formula, the weights, the class breaks and the oak share by class. It does not give per-species curves. Those are the gap (question 4).

## 1. Which species hold which landform

What the Hocking Hills region says, from the sources opened:

| Landform | Species | Number or statement | Source |
|---|---|---|---|
| Dry ridges (Hocking State Forest) | Virginia and pitch pine, sassafras, black, scarlet, white and chestnut oak | "grow on the generally dry ridge areas". No numbers | Ohio DNR Hocking State Forest guide [A] |
| Cool gorges, moist coves, slopes (same forest) | hemlock, beech, black birch, red and sugar maple, yellow poplar, white ash, red oak, basswood, hickories | "grow in cool gorges, moist coves and on slopes". No numbers | [A] |
| Ridge vs slope and valley, five counties of Appalachian Ohio | black oak, chestnut oak, chestnut on ridges. Sugar maple, red maple, elm, ash on slopes and valleys | Witness trees, share of each position's trees: black oak 20.7 / 11.9 / 9.4 percent (ridge / slope / valley). Chestnut oak 5.7 / 2.2 / 2.3. Sugar maple 1.4 / 5.6 / 4.7. Tulip poplar 2.5 / 2.3 / 4.3. Red maple 1.8 / 3.2 / 4.9. White oak, hickory, beech about even (33 / 35 / 33, 15 / 14 / 13, 9 / 10 / 11). Ridges are 18 percent of the area | Dyer and Hutchinson 2019, Table 2 [D] |
| Same, today's forest | chestnut oak on ridges and tulip poplar in valleys are stronger than in 1800 | white oak now leans to ridges. Red maple moved from valleys to slopes and ridges. FIA columns did not extract cleanly, so no numbers here | [D] |
| South and west faces (high heat load) | white oak, yellow (chestnut) oak, black oak | more frequent on high heat load aspects, black oak on 135 to 315 deg. Positive association, no ratio given | Dyer 2001 [C] |
| North and east faces (low heat load) | red maple, sugar maple, yellow poplar, ash, beech | red maple and yellow poplar positive on low heat load aspects. Sugar maple also on gentle slopes | [C] |
| Hemlock, by position, Hocking County | eastern hemlock | 6,150 acres, 3 percent of the county's forest. Upper slope 45 percent, lower slope 40, bottomland 13, ridge 2. Aspect: west 19, northwest 17, southwest 15, the rest even, flat under 1 | Stump 2008, thesis excerpt [E] |
| Hemlock, general | eastern hemlock | "best and most abundant on cool, moist, north-facing slopes". "confined to sheltered ravines with streams". "mostly occupy west- to northeast-facing slopes" in the north of its range | Silvics, eastern hemlock [G] |
| Stream sides | American sycamore | "most common ... on alluvial soils along streams and in bottom lands", also "lower east and north slopes ... moist soils of steep slopes and ravines". Witness trees 0.7 percent, FIA 1.7 percent in the five counties, so it is rare | Silvics, sycamore [H]. Share from [D] |
| Coves | tulip poplar (yellow poplar) | best growth on north and east aspects, lower slopes, sheltered coves. In a north Georgia study sheltered coves were best, open coves next, ridges poorest. This is the Southeast, not Ohio | Olson 1969 [I]. Aspect line is a snippet of the Silvics page |
| Dry ridge, general NatureServe system | white, southern red, chestnut and scarlet oak; red maple, pignut and mockernut hickory | "Small inclusions of shortleaf pine and/or Virginia pine may occur, particularly adjacent to escarpments or following fire". "A mixed pine component would exist on poor soils on ridgetops" | Forest Service BpS 13170, quoting NatureServe 2007 [F] |
| IMI classes, southeast Ohio (108 plots) | oaks | oak share of basal area 87.1 xeric, 71.1 intermediate, 50.8 mesic percent. Chestnut oak most abundant on xeric. Black oak xeric to intermediate. Hickories more on intermediate and mesic. Sugar maple rare on xeric. Yellow poplar most abundant on intermediate and mesic. White oak and red maple everywhere | Yaussy et al., chapter 9 of GTR NE-299 [B2] |

Plain reading for the first site:
- **Hemlock is a gorge species by position, not by north aspect.** In Hocking County 85 percent of mapped hemlock sits on upper and lower slopes and only 2 percent on ridges. Its three biggest aspects are west, northwest and southwest. A rule that pushes hemlock to north faces would be wrong here. Use the gorge and slope flag, with the moisture index as a second term.
- **The pines are small.** Virginia and pitch pine were 0.6 percent of the witness trees, FIA pine 2.3 percent [D]. They are real on the driest sandstone ridges [A] but a minor share.
- **Sycamore is rare** and only on alluvium. Few trees, so keep the rule simple: stream buffer only.
- **Snippet only:** a Deep Woods (Hocking County) study is said to find a xeric ridgetop of red maple, chestnut oak and white oak, and "hemlock-lined ravines" as typical for the region. I could not open the paper (the PDF host refused).

## 2. The Integrated Moisture Index

**What it is.** A 0 to 100 score, higher is wetter. Four inputs, each scored 0 to 100 [B1]:

| Input | Weight (1995 and 2003 chapter) | Weight with no soil layer (Dyer 2001, from the author's word) | What it stands for |
|---|---|---|---|
| Hillshade | 40 percent | 50 | sun load by slope and aspect. Sun azimuth 22 deg (NNE), altitude 45 deg, so north-east faces score wet and south-south-west faces score dry |
| Flow accumulation | 30 | 35 | cells draining to this cell. Ridge is 1, valley bottom is the most |
| Soil water capacity | 20 | none | soil depth (A plus B horizons) times water per unit depth, from soil maps |
| Curvature | 10 | 15 | concave scores high (coves, hollows), convex low |

The 1997 paper says the weights came from "numerous iterations associated with on-site visits and field experience" and "were not statistically optimized" [B0]. The weights in the 1995 paper and the 2003 chapter are the 40/30/20/10 above. Peters 2026 writes the same four weights as an equation [P].

**Class breaks.** Xeric 0 to 35.0, intermediate 35.0 to 50.6, mesic 50.6 to 100. The authors call these "artificial" and picked them "to achieve good representation of each class" [B1]. Dyer used four: xeric 0 to 35, xeromesic 36 to 50, mesic 51 to 70, hydromesic 71 to 100. He notes the index may not suit hydromesic sites because it expects water to run off [C]. Less than 3 percent of his survey corners were hydromesic.

**How species sort.** On 23 plots at Vinton Furnace, percent oak fell with IMI and yellow poplar plus black cherry rose (P = 0.010 and 0.040 on 7.5 m data). Red maple had no relation to IMI. Oak site index related to IMI with R squared 0.63 to 0.64. The whole-forest projection was 34 percent oak and 34 percent yellow poplar plus black cherry [B0]. The class-level numbers are in question 1. The fitted curves are in a figure the text extraction did not carry, so no coefficients.

**Resolution warning.** The 1997 paper tested four map scales. Data at 7.5 m and 30 m worked. The 100 m-scale (1:100,000) data gave no site index relation, and the 1:250,000 data put ridges in valleys [B0]. This says coarse is bad. It did not test finer than 7.5 m. For our 1 m lidar, resample first.

**Later use and update.**
- IMI classes stratified the Ohio prescribed-fire study plots (108 plots in 4 areas, about a third in each class) [B1], and it has been tied to understory plants, soil pH and nitrate, and bird use in the same papers.
- **Peters 2026, Transactions in GIS** [P], revisits the maths. Component scaling is now continuous rather than binned:
  - hillshade: linear, 139 maps to 0 and 221 maps to 100 (sun 22.5 deg, altitude 45 deg; flat ground reads 180).
  - curvature: logistic decay, below -0.6 scores 100, above +0.6 scores 0.
  - flow accumulation: logarithmic, D-infinity flow, capped at 200 cells (0.18 square km on a 30 m grid), fill sinks with height gaps under 2 m first.
  - soil water: depth-limited available water, scaled by the maximum possible to 150 cm.
  - Result on a 30 m test region: original scheme mean 31.6 (standard deviation 15.2), new scheme mean 34.9 (15.6).
  - It also checks IMI against soil drainage class, 12 landforms and 30 LANDFIRE EVT groups across 36 states. Oaks and hickories sit in the drier to intermediate classes, maples and riparian types in the intermediate to wet. The EVT boxplot values are in a figure I could not read.

**Two traps in Peters.** He explains the curvature limit of 0.6 as "60 vertical units for one horizontal unit". That does not match how GIS curvature units are normally defined, and the sign flips between the old Arc/Info text (positive is concave) and the new text (below -0.6 is wet). I did not check the ArcGIS docs. Fix both on our own DEM with a bowl and a dome test before use (question 6).

## 3. Other landform indices

| Index | Formula and parameters | What the sources say |
|---|---|---|
| **Heat load index** (McCune and Keon 2002) [M] | Fold aspect about the NE to SW line: `A' = abs(180 - abs(aspect - 225))` (degrees). Then `HL = 0.339 + 0.808*cos(L)*cos(S) - 0.196*sin(L)*sin(S) - 0.482*cos(A')*sin(S)`. L is latitude, S is slope, in radians. Fitted for latitude 30 to 60 N and slope 0 to 60 deg, adjusted R squared 0.983. Example: 40 N, 30 deg slope, north aspect gives 0.571, south gives 1.053 (the paper's table, which I reproduced for the north case by hand). The older form `(1 - cos(aspect - 45))/2` ignores slope | A unitless index, not degrees of heat. Ignores cloud and shading by neighbouring hills. Corrects the plain north to south fold: warmest is south-west, because afternoon sun heats more |
| **Topographic wetness index** | `TWI = ln(a / tan(b))`, a is the upslope area per unit contour width, b is slope (Beven and Kirkby 1979). Not opened. Named in Peters as the index IMI is "like" [P] | Peters says IMI adds soil water and that TWI misses percolation and subsurface flow [P]. No Ohio species study of TWI found |
| **Topographic position index** | cell height minus the mean height in a neighbourhood, classed into ridge, upper slope, middle slope, flat slope, lower slope, valley (Weiss 2001, Jenness extension) | Used on Hocking County hemlock. It lumped lower slope and valley, so Stump kept only the ridge class, added slope over 30 percent, split upper and lower slope by curvature sign, and called the rest ravine or bottomland [E] |
| **Dyer position classes** [C] | ridge: 3 or fewer upslope cells (the comparison sign did not extract). Valley: slope 0 to 5 percent. Cove: curvature below -0.7 (one standard deviation), about 10 percent of corners. Rest: sideslope. Aspect folded as `cos(45 - aspect) + 1` | Found IMI separated the most witness-tree taxa, more than slope, aspect or position alone |
| **Dyer and Hutchinson classes** [D] | slope steep at 15 deg or more (a third of the area) vs under 15. Aspect warm 90 to 270 deg vs cool. Position ridge, slope, valley from a terrain-modeler tool, 10 m DEM. Plus soil water capacity (low under 117 mm in the top 100 cm, the 25th percentile) and pH (under 5 vs 5 or more) | Ridges stand apart from slopes and valleys in both eras. Low-pH slopes group with ridges |

Not found: an Ohio or Appalachian study that ties TWI or the heat load index to species with numbers. The southern Appalachian pine work that tested heat load and wetness was a snippet only.

## 4. Applying it to our data

Data: `height.tif` (1 m), `slope.tif`, `forest_type.tif`, `biome.tif`, `flowlines`, the tree table.

**Steps.**
1. Resample `height.tif` to the working cell size and fill small sinks (gaps under 2 m).
2. Compute hillshade, D-infinity flow accumulation, curvature. Score, weight, sum. Write `imi.tif`.
3. Derive flags: ridge (top position or low flow accumulation), gorge (slope and local relief both over limits), stream (distance to `flowlines`).
4. Per tree: read its forest type group and its IMI and flags.
5. Per group: rank-assign species as in the recipe. Hemlock and sycamore are not drawn from IMI. They use the gorge flag and the stream buffer. Whether the group can contain them at all depends on the FIA type table. From memory (FIA field guide not opened), hemlock types sit in group 100 with the white pines. Tulip poplar's group needs a check against the BIGMAP legend.
6. Write the species, a `ruled` flag, and the IMI back to the tree table.

**A cheap check on our own data before building.** `biome.tif` has LANDFIRE types. Take the median IMI under each type (7303 dry-mesic oak, 7317 dry oak, the maple types, riparian). Peters found the same ordering across 36 states [P]. If our site shows oak types drier than maple types, the index is working here.

**Numbers for the tuning file.**
- `imi.cell_m` 7.5 to 10
- `imi.sun_azimuth` 22.5, `imi.sun_altitude` 45
- `imi.weights` hillshade 0.5, flow 0.35, curvature 0.15 (no soil)
- `imi.hillshade_lin` 139 and 221
- `imi.curv_clip` plus or minus 0.6, rescaled to our cell size and sign checked
- `imi.flow_cap_cells` 200 at 30 m (scale the cap by area, not by cells)
- `imi.class_breaks` 35, 50.6, 70
- per species: `optimum_imi` and `width`, and the rule type (rank, gorge, stream, ridge)
- `rank.lambda` (0 is today's random draw, 1 is fully sorted) and `rank.jitter`
- `gorge.slope_deg`, `gorge.relief_m`, `stream.buffer_m`, `ridge.tpi_limit`

**Honest gap.** The sources give class order and class shares, not per-species curves. The first `optimum_imi` values are placeholders set from the class statements: chestnut oak and scarlet oak xeric, black oak xeric to intermediate, white oak and red maple wide, hickory and sugar maple intermediate to mesic, yellow poplar intermediate to mesic, beech mesic. Tune `lambda` so oak shares match question 1, then show frames before the rule merges.

## 5. Stand-in map

Quality: good, fair, poor, none. This is a judgement from form, not a source. I did not open the Quixel assets.

| Real species | Closest asset | Fit |
|---|---|---|
| white, chestnut, black, scarlet, northern red oak | English oak | good for white and chestnut, fair for the pointed-lobe red oaks |
| red maple, sugar maple | Norway maple | good |
| American beech | European beech | good, same genus, smooth grey bark |
| bigtooth aspen | European aspen | good |
| cottonwood | black poplar | good |
| black birch, sweet birch | silver birch | fair, bark colour differs |
| Virginia pine, pitch pine | Baltic pine | fair to good |
| white pine | Baltic pine | fair |
| eastern red cedar | Utah juniper | fair |
| black locust | black locust | exact |
| willow | goat willow | fair |
| small trees: dogwood, serviceberry, redbud, black cherry | Yoshino cherry, rowan, Japanese medlar | fair |
| hornbeam, ironwood | hornbeam | good |
| **eastern hemlock** | none close. Norway spruce for the dark cone, Japanese cypress for the flat fine sprays | poor |
| **hickories** | none. Black locust has compound leaves and furrowed bark | poor |
| **tulip poplar** | none. Black poplar for the tall straight trunk, Norway maple for the lobed leaf | poor |
| **sycamore** | none. Mottled white bark and a very broad crown are missing. Norway maple for leaf shape | none |
| white ash, basswood, black walnut, sassafras, blackgum, elm | none | none |

Hemlock matters most: it is the gorge's signature and the one with no honest stand-in. Say so on the board rather than pass spruce off as hemlock.

## 6. A check for the rule

All measured on the result table and layers, by script.

1. **Measured data untouched.** Hash the tree position, height and crown radius columns before and after the rule. PASS: identical. FAIL idea: a variant that nudges a tree 1 m must fail.
2. **Group totals kept.** Per forest type group, species counts before and after. PASS: every count equal. FAIL idea: a version that redraws species at random must fail.
3. **Rank agreement.** Within each group, Spearman correlation of tree IMI against the species' `optimum_imi`. PASS: at or above a floor set from a test run (say 0.3 at `lambda` 0.7). Today's random draw gives about 0. FAIL idea: feed it a reversed `optimum_imi` table, the correlation goes negative and the check fails.
4. **Oak share by class.** Oak share of oak-group trees in xeric, intermediate and mesic cells must fall in that order, with at least a 20 point gap between xeric and mesic. Iverson's field numbers are 87, 71 and 51 percent of basal area [B2]. This is area of trunk, not stems, so check the order and the gap, not the values.
5. **Hemlock and stream rules.** Hemlock on ridge cells at most 5 percent (field value 2 percent [E]). Sycamore within the stream buffer at least 90 percent (a design value, not a field one).
6. **Index sanity (once).** Run the index on a bowl and a dome test DEM. The bowl must score high and the dome low. This also settles the curvature sign.

## Sources

Opened, text read:
- [B0] Iverson, Dale, Scott, Prasad 1997, Landscape Ecology 12: 331 to 348. https://research.fs.usda.gov/download/treesearch/21908.pdf
- [B1] Iverson and Prasad 2003, chapter 3 of GTR NE-299. https://research.fs.usda.gov/download/treesearch/11583.pdf (weights and class breaks)
- [B2] Yaussy, Hutchinson, Sutherland, chapter 9 of GTR NE-299. https://research.fs.usda.gov/download/treesearch/11589.pdf. Chapter 8 (regeneration): https://research.fs.usda.gov/download/treesearch/11588.pdf
- Iverson, Scott, Dale, Prasad 1995 (first IMI paper, weights 40/30/20/10). https://research.fs.usda.gov/download/treesearch/14115.pdf
- [P] Peters 2026, Transactions in GIS 30(2): e70263. https://research.fs.usda.gov/download/treesearch/81156.pdf
- [C] Dyer 2001, Canadian Journal of Forest Research 31. https://people.ohio.edu/dyer/dyer_2001_CJFR.pdf
- [D] Dyer and Hutchinson 2019, Forest Ecology and Management 433: 33 to 42. https://research.fs.usda.gov/download/treesearch/57315.pdf
- [E] Stump 2008, hemlock woolly adelgid in the Hocking Hills, thesis excerpt (4 pages only). https://people.ohio.edu/dyer/hemlock/Stump_Thesis_2008_excerpt.pdf
- [A] Ohio DNR, Hocking State Forest map and guide. https://dam.assets.ohio.gov/image/upload/odnr/forestry/Maps/hocking.pdf
- [F] Forest Service BpS 13170, Allegheny-Cumberland Dry Oak Forest and Woodland (quotes NatureServe 2007). https://research.fs.usda.gov/sites/default/files/feis/bps/13170_62.pdf
- [M] McCune and Keon 2002, reprint. https://sites.science.oregonstate.edu/~mccuneb/JVSreprint13.603-606.pdf
- [G] Silvics of North America, eastern hemlock (first 100,000 of 194,000 characters read). https://research.fs.usda.gov/silvics/eastern-hemlock
- [H] Silvics of North America, sycamore. https://research.fs.usda.gov/silvics/sycamore
- [I] Olson 1969, silvical characteristics of yellow-poplar, Research Paper SE-48. https://research.fs.usda.gov/download/treesearch/797.pdf

Snippet only (not opened):
- Silvics yellow-poplar aspect line. https://www.srs.fs.usda.gov/pubs/misc/ag_654/volume_2/liriodendron/tulipifera.htm (host did not resolve)
- Riccardi and McCarthy, Deep Woods, Hocking County. https://core.ac.uk/download/159582474.pdf (403)
- Southern Appalachian pine study with heat load and wetness. Only a search summary.

## Not verified

- Per-species IMI curves or optimum values: the sources give class order and class shares only. The IMI to percent-oak logistic fit is in a figure and was not read.
- Peters 2026 flow log parameters were partly read (shift and factor -1e-7 and 1, cap 200). The curvature units and sign are flagged above and unchecked.
- The EVT boxplots in Peters (the oak, hickory and maple medians) are in a figure and were not read.
- TWI formula is from general knowledge. TPI class method is from the Stump excerpt only.
- Which FIA group holds hemlock and tulip poplar in the BIGMAP legend. Not checked.
- NatureServe Explorer pages for the LANDFIRE classes 7303 and 7317 were not opened (the page is script-built). The Allegheny-Cumberland text came through the Forest Service model [F].
- Ohio ecological site descriptions (EDIT) did not load as text.
- Quixel stand-in fits are by my reading of form, assets not opened.
- Nothing here was run on the site data.
