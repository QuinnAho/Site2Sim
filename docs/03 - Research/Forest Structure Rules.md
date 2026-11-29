---
updated: 2026-11-29
type: research
source: a research agent read the sources named below on 2026-11-29 and ran nothing. Where a source is marked "snippet" only a search summary or abstract page was read, not the paper.
---

# Forest Structure Rules

> [!note] Orchestrator review, 2026-11-29
> - Asked for by the owner: nature rules, and what is weak. Read through by the orchestrator.
> - Checked against the code: the tree fill targets 130 trees per hectare (`process/tree_tuning.py`), and its own comment says that number came from no opened source. S1 gives 378 per hectare at 10 cm and up from Ohio field data. Most of the gap is the sub-canopy layer of S3. Closing it would roughly triple the tree count, which is a frame cost question on the 8 GB card.
> - Dysart, Runkle and Evans-Hungr were read as abstracts or snippets only.

Stand-level rules for a real eastern deciduous forest, for the nature layer (D-039). Each is something the generator can apply and a script can check. Species by landform (N2) and the shape of one tree (T rules) are left out.

**Best single source:** the USFS General Technical Report NE-299, "Characteristics of Mixed-Oak Forest Ecosystems in Southern Ohio". It is field data from 108 plots in Vinton and Lawrence counties, the Unglaciated Allegheny Plateau next to Hocking Hills. Same bedrock family (sandstone and shale), same forest type. Stands there began about 1885. Hocking Hills gorge forest (hemlock, cliffs) is older and wetter, so the gorge numbers are less sure than the ridge and slope numbers.

| id | rule | the number | apply on | drone view | source strength |
|---|---|---|---|---|---|
| S1 | Canopy-class stem count and basal area | 378 trees/ha at 10 cm dbh and up, 26.8 m2/ha basal area | whole forest-type polygon | medium | strong (field, Ohio) |
| S2 | Spacing: canopy trees near random, small stems clumped | random mean nearest neighbour at 378/ha is 2.6 m | filled trees, saplings | medium | weak (no Clark-Evans value found for this forest) |
| S3 | Reverse-J size mix with a big small-tree layer | about 2,300 saplings/ha and 68,000 seedlings/ha under 378 canopy-class trees | filler, sub-canopy layer | medium | strong for counts, medium for q |
| S4 | Understory by moisture class | Vaccinium 52% frequency on dry ridges, 1% on mesic. Trillium, Tiarella, Christmas fern the reverse | ground scatter, mask by wetness | low to medium | strong (frequency, not cover) |
| S5 | Rhododendron is rare and local | one threatened native in Hocking County, on cool sandstone ravines | shrub scatter | medium | medium |
| S6 | Snags | about 35 standing dead/ha at 10 cm dbh and up, 8.6% of stems | filler (dead tree variant) | high | strong (field, Ohio) |
| S7 | Down logs | most pieces 8 to 20 cm wide, almost none over 46 cm. Midwest old growth averages 60 m3/ha | log scatter | medium | medium (regional, no Ohio per-ha number read) |
| S8 | Talus apron under cliffs, with a run-out limit | stops inside a 22 to 27.5 degree shadow angle measured from the talus top | rock scatter at cliff bases | high | medium (method is sound, no sandstone field set) |
| S9 | Litter heavier on ridges, thinner on stream terraces | L layer 0.31 kg/m2, FH layer 1.74 kg/m2 (in place, mixed oak-hickory) | ground paint, litter scatter weight | low | strong (Ohio) |
| S10 | Gaps fill about a tenth of the ground | 9.5% of land in openings, 50 to 2,000 m2 each, 1% of land per year | check on filled trees against the canopy model | high | medium (abstract only) |

Visible from a drone at 20 to 120 m: high means seen as a shape. Low means only seen as a texture or colour.

## S1 Stem count and basal area

**Says.** A mature southern Ohio mixed-oak stand holds 378 trees/ha at 10 cm dbh and up, and 26.8 m2/ha basal area. Mean dbh is about 26 cm. Old-growth oak-hickory elsewhere in the Midwest is quoted there as 320 to 350 trees/ha and 30 to 32 m2/ha (second hand, from Whitney 1994, not opened).

**Numbers.** 378 trees/ha, 26.8 m2/ha. On dry ridges 407/ha, on mesic sites 363/ha. A second Ohio set (Marietta Unit, Wayne National Forest, 82 plots of 0.05 ha, stands about 135 years old) gives 33.4 m2/ha, SE 1.5. Crown classes in NE-299: suppressed 39.2%, codominant 27.7%, intermediate 17.6%, standing dead 8.6%, dominant 6.9%. Most trees are not canopy trees.

**Apply.** Count trees at 10 cm dbh and up (tops plus filled) per hectare in each forest-type polygon. Convert crown width to dbh with the girth rule (N3) first.

**Changes.** A level that is thinner than about 250 trees/ha of that size reads as a park. One thicker than about 450 reads as a plantation.

**Check.** PASS: a forest polygon of 5 ha or more has 250 to 450 trees/ha at 10 cm dbh and up. FAIL: the same polygon with 120/ha (fills not applied) or 700/ha.

Sources: GTR NE-299 chapter 9, text and Tables 2 and 5 (opened, https://research.fs.usda.gov/download/treesearch/5202.pdf). Radcliffe et al. 2021, Table 5 (opened, https://forestecosyst.springeropen.com/articles/10.1186/s40663-021-00286-z).

## S2 Spacing and spatial pattern

**Says.** Trees of canopy size are close to randomly placed, with no two stems inside each other's trunk and crown core. Small stems are clumped, and the clumps sit where a gap opened. As a stand ages, clumped becomes random.

**What was read.**
- USFS point-pattern note (Woodall): as stands age the pattern shifts from clustered to random, natural gap events raise clustering, and thinning raises regularity. Oak forest types had lower Ripley K values than shade-tolerant maple types in Indiana FIA plots. No values given. Opened, https://research.fs.usda.gov/download/treesearch/14441.pdf.
- Dysart Woods, Ohio (old-growth mixed mesophytic, four plots of 0.35 ha): stems at 2.5 cm dbh and up were random on northeast slopes and clumped on southwest slopes. On the southwest plot, stems under 10 cm were clumped and stems at 10 cm and up were random. Clumping scale moved from beyond 3 m in 1996 to beyond 10 m in 2011. Snippet only (a conference abstract and a search summary). https://eco.confex.com/eco/2011/webprogram/Paper31458.html, https://complete.bioone.org/journals/the-journal-of-the-torrey-botanical-society/volume-139/issue-2/TORREY-D-12-00001.1/Evidence-for-Topographic-Control-of-Tree-Spatial-Patterning-in-an/10.3159/TORREY-D-12-00001.1.full (page would not open).
- A 50-year Danish mixed deciduous record: trees began regular at under 10 m, recruits clumped in gaps. Not an eastern US forest. Opened abstract, https://agris.fao.org/search/en/records/65de4d760f3e94b9e5cd2ae4.

**Numbers.** None from a real eastern plot for Clark-Evans R or the pair correlation. What can be stated: at 378/ha, a random pattern has mean nearest-neighbour distance 0.5 / sqrt(0.0378) = 2.6 m (the standard Clark-Evans random expectation, derived here, the 1954 paper was not opened). So R is observed mean nearest neighbour divided by 2.6 m.

**Apply.** Do not take a target from the literature. Measure R and the pair correlation on the canopy-model tops of the site (measured layer), then make filled trees match that: R near the measured value, and no filled trunk closer than about half the sum of the two crown radii to a detected one. Put saplings in clumps seeded at gaps in the canopy model.

**Changes.** Filled trees stop looking like a grid or like noise, and the young layer gathers under gaps.

**Check.** PASS: R of detected-plus-filled trees within 0.1 of R of detected tops alone, and zero pairs closer than the crown rule. FAIL: filled trees placed on a jittered grid (R above 1.3).

## S3 Size mix and the sapling layer

**Says.** An uneven-aged stand has many small stems and few large ones. In a balanced stand the count falls by a constant ratio q for each diameter step (reverse-J, negative exponential). Under a closed oak canopy the small layer is mostly shade-tolerant species, not oak.

**Numbers (Ohio, NE-299).**
- Seedlings under 137 cm: about 60,400 small plus 5,800 medium plus 1,900 large = 68,100/ha.
- Saplings (137 cm tall to about 6 cm dbh): 1,631 small plus 426 medium plus 208 large = 2,265/ha. 60% of them are flowering dogwood (517/ha), red maple (394) and sugar maple (378). Blackgum 229, beech 209.
- Shade-tolerant species are over 90% of saplings. Oaks are 4% of saplings and 7% of seedlings (2016 FIA report) while holding 69% of the basal area.
- Red and sugar maple: nearly all stems under 25 cm dbh. Black oak: rare under 30 cm.
- Counts per ha, small to large: 68,000 seedlings, 2,300 saplings, 378 at 10 cm and up.
- q: a northern hardwood old-growth stand in New Hampshire fits q = 1.39 per 2-in (5 cm) class, basal area 28.2 m2/ha, adjusted r2 0.97 (Leak 1996, opened abstract). That is another region and species. No q for Ohio oak-hickory was found. Gove 2017 (opened first page) shows the exponential form is stable only with steady recruitment.

**Apply.** For every hectare of forest-type polygon add a sub-canopy layer. Use 2,300 stems/ha at 1.5 to 6 cm dbh (2 to 8 m tall), dogwood, red and sugar maple, blackgum, beech, sassafras. Drop the oak share of this layer to under 10%. Between that layer and the canopy, give the 10 to 25 cm band mostly maple.

**Changes.** Seen through gaps and at cliff and stream edges the forest gets a second storey. Today the ground between big trees is empty.

**Check.** PASS: tree counts by class per ha within 50% of 378 (10 cm and up), 2,300 (saplings), and oak share of saplings under 10%. FAIL: all trees in one height band, or oak above 50% of saplings.

Sources: NE-299 chapters 8 and 9 (opened, URL in S1). Ohio's Forests 2016 FIA report (opened, text on saplings and oak share, https://www.fs.usda.gov/nrs/pubs/rb/rb_nrs118.pdf). Leak 1996 (opened, https://research.fs.usda.gov/download/treesearch/53560.pdf).

## S4 Understory and shrub layer

**Says.** What grows on the floor follows moisture. Dry ridges under oak hold blueberry, greenbrier and sassafras. Mesic coves and lower slopes hold spring forbs, ferns, spicebush and viburnum. Light under a closed canopy is low.

**Numbers (NE-299, frequency in 2 m2 quadrats, so "present", not cover).** Dry, intermediate, mesic:
- Vaccinium pallidum (blueberry): 52, 10, 1 percent.
- Smilax rotundifolia (greenbrier): 59, 37, 27. Sassafras: 67, 30, 13.
- Spicebush (Lindera benzoin): 2, 16, 28.
- Christmas fern (Polystichum acrostichoides): 2, 20, 37.
- Trillium grandiflorum: 0, 8, 45. Tiarella: 0, 2, 35. Uvularia: 11, 50, 52.
- Maidenhair fern: 0, 2, 55 (column read from a table that printed badly, treat as likely).
- Light: global light under the closed canopy was 5.5 to 8.3% of open sky, open sky 3.2 to 5.7%. The cause of low cover is shade.
- 297 species in 108 plots, 65 per 32 m2 plot on average.

**Apply.** Use the wetness class (the moisture index or a wetness map from the terrain) to choose the scatter mix per 256 m patch. Our assets map: bilberry as the dry-ridge blueberry stand-in, bracken and wood anemone as mesic stand-ins. Heather is European and has no place in this forest, and neither have nettle and dandelion except at clearings and roads.

**Changes.** The ground colour under leaf-off or through gaps changes with the slope, instead of one mix everywhere.

**Check.** PASS: the share of blueberry-type plants on dry ridge cells is at least 5 times its share on mesic cells. FAIL: the same mix on both.

Sources: NE-299 chapters 4, 6 (light) and 7 (opened, URL in S1).

## S5 Rhododendron and laurel

**Says.** Rosebay rhododendron is native in Hocking County, but rare. Ohio lists it as state-threatened for the county. It grows in cool moist sandstone ravines and along sandstone cliffs, with hemlock, sweet birch, sugar maple and beech. Most plants are small and few flower. It is not a general gorge shrub here. The north-facing slopes under the cliff lines of one preserve hold the largest Ohio population.

**Numbers.** None for cover. The sources give presence only.

**Apply.** Rhododendron as a rare patch module: only cells in a hemlock gorge with a north aspect and a cliff above, at a few patches per gorge. Never a blanket layer.

**Not found.** Mountain laurel in Hocking Hills was not sourced. NE-299 mentions laurel only as abundant on some southern sites (cited second hand). Spicebush data above covers the shrub layer in coves.

**Check.** PASS: rhododendron cover under 2% of any 256 m patch and none outside hemlock gorge cells. FAIL: a continuous rhododendron thicket along a whole stream.

Sources: Ohio DNR Hocking County rare plant list (opened, lists Rhododendron maximum, https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/natural-areas/species/Hocking.pdf). American Rhododendron Society note on Ohio populations (opened, https://www.rhododendron.org/v47n3p153.htm). Preserve description (snippet, https://www.explorehockinghills.com/parks-trails/parks/rhododendron-cove-state-nature-preserve). The threatened status is read from the DNR list name only, the status column was not checked.

## S6 Snags

**Says.** A mature stand has about 9 standing dead stems per 100 live.

**Numbers.** NE-299 Table 5: summing the standing-dead column gives about 35/ha at 10 cm dbh and up. The text puts standing dead at 8.6% of stems. By species per ha: white oak 7.4, sourwood 5.0 (half its live count), black oak 3.7, chestnut oak 2.6, scarlet oak 2.3, sassafras 2.1, yellow-poplar 1.9, hickory 1.9. Midwest old growth: 0.08 to 0.11 standing dead per live tree, steady up to 65 cm dbh, and 21.4 m3/ha of standing dead volume (Spetich et al. 1999, abstract). Death rate: 28.3% of oak and hickory stems died over 23 to 25 years on the Wayne plots, about 1.2% a year. Scarlet oak 61%, northern red oak 42%, white oak 23%, chestnut oak 20%. Red oak mortality was higher on more mesic slope positions and in older stands.

**Apply.** Mark 8% of filled trees as snags (leafless, crown broken, some with no top). Weight to red-oak group, scarlet oak and sourwood. Detected trees stay as seen. Snags keep full height for about a third and are broken at 50 to 70% of height for the rest (the split is a design choice, not sourced).

**Changes.** Grey leafless trunks inside a green canopy. This is the cheapest "reads as real" cue in a leaf-on level, and obvious in leaf-off.

**Check.** PASS: snags are 6 to 11% of trees at 10 cm and up. FAIL: none, or 25%.

Sources: NE-299 Table 5 and text (opened). Radcliffe et al. 2021, Table 2 (opened). Spetich et al. 1999 (abstract opened, https://research.fs.usda.gov/treesearch/900).

## S7 Down logs

**Says.** Down wood is plentiful but thin. Eastern hardwood forests lack large logs.

**Numbers.** FIA down woody material in eastern hardwoods (Woodall, Oswalt and Morin 2007): most types hold under 10 tons/acre of total down wood (about 22 Mg/ha) and the 3 to 7.9 inch class (7.6 to 20 cm) holds 50 to 85% of coarse pieces, over 90% in chestnut oak, black oak and scarlet oak types. The 13 to 17.9 inch class is 5% or less. Pieces of 18 inch (46 cm) and up are absent in most types. Down wood rises with stand age and basal area up to 120 ft2/acre. Midwest old growth averages 60.4 m3/ha of down wood (Spetich et al.). Decay classes and per-hectare Ohio piece counts were not read.

**Where they lie.** Not sourced. Design choice: logs fall in the direction of the slope or across it, and pile up against standing trunks and at cliff bases. Mark as unsourced.

**Apply.** Use the log scans at 8 to 20 cm for 80% of logs. Keep logs over 40 cm rare, one in twenty. Place a log under each snag within one tree height of it.

**Check.** PASS: 80% of placed logs between 8 and 20 cm wide and none over 46 cm except under a tagged old tree. FAIL: logs all over 40 cm.

Sources: Woodall et al. 2007 GTR SRS-101 (opened, https://research.fs.usda.gov/download/treesearch/27818.pdf). Its Table 3 printed badly in text, so the class shares are from its results text. Spetich et al. 1999 (abstract).

## S8 Talus under cliffs

**Says.** Rock that falls from a cliff lands in an apron at its base. Outlying boulders stop inside a line drawn from the top of the apron.

**Numbers.**
- Shadow angle (the angle from the horizontal, from the top of the talus down to the farthest outlying boulder). Evans and Hungr 1993 proposed 27.5 degrees as a minimum (abstract snippet). A Yosemite study picked 22 degrees from 25 outlying boulders (opened, https://pubs.usgs.gov/of/1999/0578/report.pdf).
- Geometry (derived here): outlier distance beyond the talus top = height drop / tan(angle). With a 10 m drop that is at most 25 m at 22 degrees and 19 m at 27.5 degrees.
- Block size: a lidar study of four talus cones in Alpine limestone, dolomite and gneiss found median block volumes from 0.08 to 13 m3 depending on rock. Sorting (larger blocks further down) did not happen on every cone. Not sandstone, so only the idea that median size varies with rock holds. https://www.ipgp.fr/~mangeney/wegner-etal-nhess-2021.pdf (opened).
- Hocking Hills: broken slabs and boulders lie at the base of cliffs (snippet, https://www.sciencebase.gov/catalog/item/5a53a54ce4b01e7be22fb8fe). The Black Hand Sandstone breaks along joints into slabs. No block-size count found for it.

**Apply.** Find cliff-base cells (slope over 60 degrees directly upslope). Scatter the large rocks densest in the first 5 to 10 m from the cliff foot, thinning to nothing at the shadow line. Rock size tied to ledge thickness is unsourced, so start from the rock scan sizes and compare to the lidar-seen blocks on the site if they are visible in the 1 m model.

**Changes.** Cliffs get a rubble foot, instead of a clean line where cliff meets floor. High on a drone view.

**Check.** PASS: every placed rock sits within the shadow line of its cliff top, and rock density in the 10 m next to the cliff is at least 3 times that at 20 m. FAIL: rocks uniform over the slope, or some past the shadow line.

## S9 Litter and ground cover

**Says.** The litter layer is heavier on dry ridges and thinner on moist stream terraces, because moist ground rots it faster. Oak leaves lie fluffier (lower bulk density) and heavier than maple.

**Numbers (Ohio Hills oak-hickory, four sites, Dickinson et al. 2016).** Upper litter (L) 0.31 kg/m2 in place, 0.33 oak beds, 0.28 maple. Fermented and humus layer (FH) 1.74 kg/m2 in place. L bulk density 15.6 kg/m3 for oak, 19.5 for maple. L loading was least in more mesic positions, FH least on stream terraces.

**Not found.** Litter depth in cm for hemlock against deciduous, moss on north faces and wet rock, and bare ground on steep slopes had no opened source. Treat moss and bare-slope rules as ideas to test, not data.

**Apply.** Scale leaf-litter scatter and the forest-floor paint by the wetness class: full on ridges, 0.6 to 0.7 on stream terraces (derived from the lower L loading, a design reading).

**Check.** PASS: litter scatter weight on ridge cells greater than on terrace cells. FAIL: equal.

Source: Dickinson et al. 2016, Table 3 and discussion (opened, https://research.fs.usda.gov/download/treesearch/52394.pdf).

## S10 Gaps and edges

**Says.** Old mesic forests carry canopy openings over about a tenth of the ground, and turn over about 1% a year.

**Numbers.** Runkle 1982 (abstract page opened): openings 9.5% of land area, new gaps 1% of land per year, small gaps 50 to 100 m2, the largest 2,009 m2. Full paper not read.

**Edges.** No eastern field number was opened. Search results gave other regions: edge influence under 50 m (Alps), about 75 m (Oregon), and basal area and stem density raised near edges in European deciduous forest. Treat the edge band as unknown for this forest and measure it from the canopy model.

**Apply.** Gaps and edges are measured in the canopy model. The rule is only that filled trees must not fill measured gaps.

**Check.** PASS: no filled tree crown centre inside a canopy-model hole of 50 m2 or more, and the hole share of a forest polygon within 4 to 15%. FAIL: filled trees in 100% of holes.

Source: https://agris.fao.org/search/en/records/65df4287b766d82b1800ebac (opened).

## What else would make it read as real, ranked by drone visibility

1. **Rubble at cliff feet (S8).** High, cheap, uses a mask we have.
2. **Gaps stay gaps, plus a young layer inside them (S2, S3, S10).** High.
3. **Snags (S6).** High.
4. **A mixed canopy by size, not one tree repeated.** Medium. N3 covers girth, S3 the size mix.
5. **Ground and shrub mix by wetness (S4, S9).** Low to medium.
6. **Logs, ferns, litter weight (S7, S9).** Low.

## What to build first

1. **S8 talus apron.** Rock debris placed by cliff-base mask and a shadow line. One module, one mask, the check is geometric.
2. **S6 snags.** 8% of filled trees marked dead, species weighted. Needs a dead-tree variant or a leafless asset, which is the open question.
3. **S3 sub-canopy layer with S10 gap rule.** About 2,300 small stems per hectare in tolerant species, kept out of nothing but gaps and clumped there.

## Not verified

- No Clark-Evans R or pair correlation from a real eastern forest was opened. The Dysart result is a snippet. S2 tells the generator to measure its own site instead.
- Spicebush, mountain laurel and rhododendron cover percentages. Only frequency (NE-299) and presence (rhododendron) were read.
- Hemlock gorge numbers: NE-299 sites are oak ridge and slope forest, with hemlock at 0.1 trees/ha there. Gorge stem counts and understory are not sourced.
- Decay-class shares, per-hectare down log counts for Ohio, and where logs lie.
- Sandstone block size against cliff height. Talus data is Alpine and a Yosemite shadow angle.
- Edge band width and crown change in the edge. No eastern value opened.
- Moss on north or wet rock, hemlock against deciduous litter depth, bare ground on steep slopes.
- Table columns in NE-299 Table 1 printed misaligned. Values used were cross-checked against the species row only.
- Runkle and Evans-Hungr figures are from abstracts. The Woodall Table 3 shares come from the results text.
- Nothing here has been run on our data.
