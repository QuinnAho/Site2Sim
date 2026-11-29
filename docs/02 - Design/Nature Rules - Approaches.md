---
updated: 2026-11-28
status: open. the owner picks the first rules
---
# Nature Rules: Approaches

The owner's direction (D-039): take the data, make deductions from it, then apply the rules of real nature as a layer on top. This note says how that layer works, lists the first rules for trees, and recommends where to start.

## The three layers

| Layer | What it is | Example today |
|---|---|---|
| Measured | what a source saw | the 1 m height map, the canopy height model, the aerial image |
| Deduced | what follows from the measured data by a stated method | tree tops found in the canopy model, filled trees up to a density, species drawn from the forest type map |
| Nature | how real ground and plants behave, applied to the deduced layer | none yet. The base of a tree sunk into a slope is the first small one |

**The rules for the rules:**
- A rule changes only deduced things. It never moves measured data (D-022). A crown top seen in the canopy model stays where it was seen.
- One rule, one module in the pipeline, with its source named (a paper, a field guide, a forestry table).
- What a rule changed is recorded per item, the way trees are marked detected or filled. A later check can judge ruled and unruled items apart.
- Each rule has a check in `validate` with one true PASS and one true FAIL, and a frame that shows it.
- Numbers live in tuning data, not in code.

## First rules for trees

| # | Rule | In nature | Data it uses | What it does |
|---|---|---|---|---|
| N1 | **Trunks root on stable ground** | a tree on a gorge rim roots on the lip and leans out to the light. The canopy model sees its crown, not its trunk | height map, slope, the tree's crown top | where the trunk's footprint is steeper than a limit, the trunk moves uphill to the nearest ground under the limit, within the crown radius. The tree leans so its crown stays over the measured top |
| N2 | **Species follow the landform** | in Hocking Hills, hemlock fills the cool, wet, shaded gorges. Oak and hickory hold the dry ridges and south slopes. Sycamore lines streams, tulip poplar the moist coves | height map (wetness, aspect, slope position), streams | inside each forest type group's mix, species are moved to the landform they favour. The group's totals stay |
| N3 | **Girth follows height and species** | a forest-grown tree has a trunk width set by its height and species | height, species, an allometry table | each tree's trunk width comes from a sourced table. Needs a way to set girth: a PVE route or a separate trunk scale |
| N4 | **Crowns follow the data and the light** | crown width is measured. Trees at a forest edge have fuller, lower crowns and lean to the open side | crown radius per tree, distance to the canopy edge | the variant is picked by crown width as well as height. Edge trees lean outward |
| N5 | **Steep faces hold small trees only** | a cliff face over about 60 degrees holds small trees in cracks, not 20 m oaks | slope, height | a filled tree on a face over the limit is dropped or made small. A detected tree is never dropped, N1 moves it |

**Measured for N1 and N5** (2026-11-28, from `layers/slope.tif` at each tree): 899 trees (1.9%) stand on ground over 45 degrees, 532 of them filled. 408 stand over 60 degrees, 246 filled. 1.7% of the site's cells are over 45 degrees.

**What N1 replaces:** today the base is the lowest ground under the trunk, less 10 cm, held at most 2.9 m under the centre. On a cliff that buries the uphill side or leaves a gap downhill. N1 moves the trunk to ground where neither happens.

## Recommendation

1. **N1 and N5 first, as one module.** They answer the cliff case, they touch about 2% of trees, and both are checkable from the height map alone. N1 changes the judge's place rule: a moved trunk is held to its new base, and its crown to the measured top.
2. **N2 second.** It is the largest visible gain for this site, and it needs a second species before it shows. Until then every tree draws as the oak, so N2 would change only the species column.
3. **N3 and N4 with the PVE route.** Both need trees whose shape can be set. [[PVE Tree Variety]] says what a script can reach.

## Picks for the owner

1. **The layer as described:** yes, or change it.
2. **Cliffs:** N1 and N5 as recommended, or bury the base deeper (no moves), or keep the 2.9 m hold.
3. **Order:** N1 and N5, then N2, then N3 and N4 with PVE. Or another order.

**Not verified:** none of these rules has been run. The Hocking Hills species-by-landform pattern is general knowledge of the area, and no source was opened for it. N2 needs one before it is built.
