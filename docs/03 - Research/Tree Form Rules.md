---
updated: 2026-11-29
type: research
source: a research agent read the sources named below on 2026-11-29 and ran nothing. Where a source is marked "snippet" only a search summary or abstract was read, not the paper.
---

# Tree Form Rules

> [!note] Orchestrator review, 2026-11-29
> - Asked for by D-045. Read through by the orchestrator. One slip fixed in T1: drooping conifer limbs raise the down fraction, they do not lower it.
> - Only T2 has field numbers that were read. Every other band comes from the Quixel baseline, so the baseline script is the real source of truth here, and its numbers go in this note once measured.

Rules a real tree follows, each one measurable on a branch skeleton, so a script can say whether a generated tree is natural. The owner's complaint on the grown oaks was "branches upside down, no natural order". T1 and T3 are built to catch that.

**Skeleton input.** A list of nodes: position in metres (Z up), radius in metres, parent link. Segment = node to parent. Order: trunk is 0, a child that leaves the trunk as a side branch is 1, and so on. The continuing child (the one with the largest radius) keeps its parent's order. A branch = a chain of segments of one order.

**Where the bands come from.** The literature mostly backs that a rule exists and gives its form. It gives few numbers for forest hardwoods. So the pass band for each rule is set per species group by measuring the roughly 40 authored Quixel Megaplants species with the same script ("Quixel baseline, to be measured"). A band from a paper is marked with its source type. T1 above all must be banded per species group, never with one global number, because drooping is normal in some species.

## The rules

| id | rule | metric | pass band | band from | source strength |
|---|---|---|---|---|---|
| T1 | Branches rise from the trunk and do not hang downward | down fraction by order: length share of segments with dz < 0, and chord elevation of each branch | Quixel baseline, per species group | baseline | mechanism: weak (abstract). No field numbers found |
| T2 | Pipe model / Leonardo's rule | `S = sum(r_child^2) / r_parent^2` at each junction | about 1.0 to 1.45 on measured trees; exponent 1.8 to 2.3 | field study | medium: two papers read with numbers |
| T3 | Taper: radius falls from base to tip | share of consecutive segments where radius rises more than 5 percent, and any child radius above parent radius | 0 violations (definition), noise tolerance from baseline | baseline | definitional. Not tied to a paper with numbers |
| T4 | Branching angle between child and parent, by order | angle between child's first segment and the parent's segment direction, mean and spread by order | conifer: 90 percent under 70 degrees. Broadleaf: Quixel baseline | field study (conifer only) / baseline | weak |
| T5 | Child shorter and thinner than parent; length follows diameter | `L_child / L_parent` per order, and fit `L = k * d^a` | `a` between 0.5 and 0.67 as theory. Ratios: baseline | field study / graphics (theory) / baseline | weak (snippet) |
| T6 | Crown shape and self-pruning | crown ratio, first live branch height, widest-point height, trunk persistence | crown ratio near 0.30 or more for healthy forest trees (rule of thumb). Rest: baseline | forestry rule of thumb / baseline | weak (snippets) |
| T7 | Height against trunk diameter | `H` against `d_1.3` | only a sanity check beside the FVS curve | theory | weak (snippet) |
| T8 | Branch arrangement around the trunk | azimuth spread of first-order branches | baseline only | baseline | none read |

## T1. Direction by order (the "upside-down" check)

**Says.** Main limbs leave the trunk upward or sideways and end higher than they start. Fine tips turn back up. Weight pulls long limbs down in a smooth arc, but a branch does not run downhill from its base to its tip.

**Formulas.** Per segment, `phi = asin(dz / len)` (elevation, positive is up). Down fraction for order k: `D_k = sum(len where dz < 0) / sum(len)` over segments of that order. Per branch: chord elevation `asin((z_tip - z_base) / chord_length)`. Count branches of order 1 and 2 whose chord elevation is below 0.

**Band.** Baseline, per species group (broadleaf open, broadleaf forest, spruce, pine). Do not set one global number.

**Caveat.** Drooping is normal in some trees: lower limbs of spruce and hemlock hang, and the ends of long limbs sag and then curve up. So a higher `D_k` is expected for conifer lower limbs, and a nonzero `D_k` is expected at the tips. A natural tree has most of `D_k` at high orders, near tips, and small for orders 0 and 1. A tree whose order 1 chords point down, or whose `D_k` grows from low to high order the wrong way, fails.

**Catches.** Upside-down or hanging scaffold limbs, wrong parent links.

**Source.** Bastien, Bohr, Moulia, Douady 2013, "Unifying model of shoot gravitropism reveals proprioception as a central feature of posture control in plants", PNAS 110:755. Abstract read at https://orbit.dtu.dk/en/publications/unifying-model-of-shoot-gravitropism-reveals-proprioception-as-a-/ : model fitted on 11 angiosperms, one number B (gravity sensing against curvature sensing) sets the final shape and how a curved organ straightens. This backs "shoots turn back up". It gives no branch angle numbers. Full text not read (the HAL copy was blocked). Gravitropic set-point angle: Roychoudhry et al. 2013, Current Biology, snippet only, tested on Arabidopsis, pea, bean and rice, not trees.

## T2. Pipe model, Leonardo's rule

**Says.** Where a branch splits, the cross-section of the parent is about the sum of the cross-sections of the children.

**Formula.** `d^D = sum(d_i^D)` with D = 2 as the classic value. Metric used here: `S = sum(r_i^2) / r_p^2`, children taken at the first node after the junction. Pass when `S` is near 1.

**Band.**
- Eloy 2011: "Leonardo exponent is in the interval 1.8 < D < 2.3 for a large number of species" (cites three earlier studies). Model alone gives 1.93 to 2.21. Angles did not change the predicted scaling, though the total area varied by about 20 percent (one standard deviation) with angle.
- Minamino and Tateno 2014: measured daughter/mother area ratio on Fagus crenata (13 branches, 6 trees, 34 junctions) and Abies homolepis (13 branches, 7 trees, 79 junctions). Fitted lines give about 1.27 (beech) and 1.16 to 1.44 (fir, by number of daughters) when the daughters are equal, falling to about 1.0 to 1.1 when one daughter dominates. The ratio rises with lateral branch angle and weight in their models.
- So a band for `S` of about 1.0 to 1.45 is supported by field data on one beech and one fir species. Per group bands from the Quixel baseline.

**Caution.** Lehnebach et al. 2018, "The pipe model theory half a century on: a review", Annals of Botany 121:831, concludes most pipe model properties are "not valid as a general rule". Snippet only (abstract and figure legend read at https://pmc.ncbi.nlm.nih.gov/articles/PMC5906963). The area rule is a tendency, not a law. Use a wide band.
Bentley et al. 2013, Ecology Letters 16:1069 (maple, oak, balsa, ponderosa and pinon pine, about 7100 nodes): branching is area preserving, per the abstract and a press summary. The paper itself was not read.

**Catches.** A thin trunk carrying fat limbs, or a trunk that swells above a junction.

**Sources.** Eloy 2011, "Leonardo's rule, self-similarity and wind-induced stresses in trees", Phys Rev Lett 107:258101, https://ar5iv.labs.arxiv.org/html/1105.2591 (opened). Minamino and Tateno 2014, "Tree branching: Leonardo da Vinci's rule versus biomechanical models", PLoS ONE 9:e93535, https://pmc.ncbi.nlm.nih.gov/articles/PMC3979699/ (opened). Shinozaki et al. 1964, Jpn J Ecol 14:97, original pipe model, snippet only.

## T3. Taper

**Says.** Radius falls from the base of a branch to its tip. It never rises toward a tip. At a junction, no child is thicker than its parent.

**Formulas.** For each branch chain with node radii `r_0..r_n` from base: `V_taper = count(r_{i+1} > 1.05 * r_i) / n`. At each junction: `r_child <= r_parent`.

**Band.** 0 for the junction test. For `V_taper`, the baseline sets a noise allowance. The 5 percent slack is a guess to tune on the baseline.

**Basis.** The rule follows from the pipe and area rules (T2) and from McMahon and Kronauer 1976, "Tree structures: deducing the principle of mechanical design", J Theor Biol 59:443, which fits doubly tapered power laws to six specimens of five species (snippet only, not opened). No measured taper exponent was read.

**Catches.** Trunks that widen upward, bulging branch ends, radius lost at a junction.

## T4. Branching angle by order

**Says.** The angle between child and parent falls in a narrow band and depends on order.

**Formula.** `theta = angle(parent_segment_dir, child_first_segment_dir)`, mean and standard deviation per order. Also the angle from vertical of the child's chord.

**Band.**
- Conifer, field: about 90 percent of Norway spruce branching angles are under 70 degrees, and about 60 percent of those between 40 and 70 degrees. From Yun, Ma, Feng, Li 2025, a Plant Communications review, read at https://pmc.ncbi.nlm.nih.gov/articles/PMC12010374 . It is a review and the number is second-hand. Conifer only.
- Graphics, not field: a CNN-scored fractal tree best fit used about 67 degrees (Ruta, Mio, Damiani 2024, https://arxiv.org/html/2411.08024v1, opened). Not a measurement.
- Broadleaf: Quixel baseline. A study of young Quercus robur and Fagus sylvatica (Antwerp repository record) says insertion angle relates to branch cord length and relative branch position. Only the title and a search summary were seen. A Wytham Woods scanning study of sycamore, ash and oak (Interface Focus 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5829190/) says branching angle shows little correlation with path fraction. It prints no angle values.

**Catches.** All-perpendicular or all-parallel branching, no spread between orders.

## T5. Length ratios

**Says.** A child is shorter than its parent, and branch length follows diameter by a power below 1.

**Formulas.** `rho = L_child / L_parent` with L as path length of the branch; mean per order. Fit `L = k * d^a` across branches. Strahler-style: bifurcation ratio per order from counts of branches by order.

**Band.** Theory: elastic similarity gives `a = 2/3` and uniform stress gives `a = 1/2` (McMahon and Kronauer 1976, via the values quoted in Minamino and Tateno 2014, opened). Field data on beech favoured the uniform stress model (Minamino and Tateno). Ratios `rho` and bifurcation ratios: Quixel baseline. For a symmetric ideal tree the scaling is length 1/3 and radius 1/2 per level (Interface Focus 2018, above), but real trees do not follow it. Bentley 2013 reports that length scaling exponents change across orders, while radius scaling varies less (abstract only).

**Catches.** Child branches longer than the trunk side, no order structure.

## T6. Crown shape, crown ratio, first live branch

**Says.** Conifers are excurrent: one leader runs to the top. Oaks and most maples are decurrent: the trunk dissolves into a few big limbs. Forest-grown trees carry a smaller, higher crown than open-grown ones, because shaded lower branches die and drop.

**Formulas.**
- Crown ratio `CR = (H - H_live) / H`, where `H_live` is the height of the lowest live branch of order 1 with foliage. Without leaf data, use the lowest order-1 branch base.
- Widest point `h_w = z_of_max_crown_radius / H`.
- Trunk persistence `P = (z of last order 0 node) / H`. Near 1.0 is excurrent. Clearly lower is decurrent.

**Band.** Species group baseline. Rules of thumb only: a live crown ratio of 30 percent or more for healthy forest crop trees (UNH Extension and Kentucky extension guidance, seen as search snippets), and about one third as optimum for timber (University of Minnesota text, snippet). MacFarlane and Kane 2017 report that open-grown broadleaf trees grow relatively large crowns and branches, and forest-grown trees a more spindly main stem (snippet). No Ohio or Appalachian table for oak or tulip poplar was found.

**Needs more data.** A foliage position list would give a real `H_live` (lowest foliage) and the crown envelope, instead of the proxy from branch bases.

**Catches.** A forest tree with branches down to the ground, a spruce with no leader, an oak with a mast-like trunk.

## T7. Height against trunk diameter

Already covered in the repo by the FVS Northeast variant curve (Wykoff form). New here: McMahon 1973, "Size and shape in biology", Science 179:1201, argues elastic stability gives length growing as diameter to the 2/3 power, so diameter as length to the 3/2 (search snippet and secondary papers only, the PDF was not readable). Use only as a plausibility check on very tall thin trees. FVS stays the band.

## T8. Arrangement around the trunk

Measure as the azimuth of each order 1 branch around the trunk axis. Test that azimuths are spread (circular uniformity, resultant length near 0) and not stacked on one side. The golden-angle idea in procedural models (Palubicki 2009, Weber and Penn 1995) is a graphics parameter. Neither paper's parameter table could be read. No band. Baseline only, and treat as low priority: forest trees lean to the light, so a one-sided crown can be natural.

## Procedural tree papers

Pałubicki et al. 2009 (self-organizing trees, https://www.algorithmicbotany.org/papers/selforg.sig2009.html), Stava et al. 2014 (inverse procedural trees), Honda 1971 and Weber and Penn 1995 are the usual references for parameters. Only the Pałubicki abstract was read. The PDFs came back unreadable, so no number here comes from them.

## Not verified

- Every band for T1, T3, T4 (broadleaf), T5 ratios and T6 shape metrics: none are from a field study. They wait on the Quixel baseline.
- Full text of McMahon and Kronauer 1976, McMahon 1973, Bastien 2013, Bentley 2013, Lehnebach 2018, Shinozaki 1964, Roychoudhry 2013, Honda 1971, Weber and Penn 1995, Pałubicki 2009, Stava 2014: none read with numbers.
- No source found for branch insertion angle in Quercus petraea or Fagus sylvatica with numbers. The Quercus robur and Fagus sylvatica self-pruning and branchiness model (Antwerp) could not be opened.
- No data for tulip poplar, hickory, hemlock, American beech, white, red or chestnut oak, or sugar and red maple. The two field sets with numbers are Japanese beech and fir.
- Forest-grown against open-grown form has no numbers here.
- Whether skeleton radii in the authored assets are measured or invented, which affects T2 and T3.
