---
updated: 2026-11-29
---

# Oak Crown Reference

## Summary

Stand-grown eastern oaks are wider than our grown oaks. Bechtold (2003) fits mean crown width against DBH for 87 eastern US species. For white, scarlet, chestnut, northern red and black oak it gives about 6.0 to 6.4 m of crown width at DBH 25 cm and 7.6 to 8.3 m at DBH 35 cm. Paired with the height-diameter curve the FVS Northeast variant uses for the same oaks (about 18 to 19 m tall at 25 cm), crown width over height is about 0.32 to 0.33 at 25 cm and 0.36 to 0.39 at 35 cm. Our grown oaks sit at 0.17 to 0.22, so they are roughly half as wide as the published stand-grown average. Live crown ratio of forest oaks is modelled at about 35 to 50 percent at these sizes. No field measurement of oak limb angles was found. Six freely licensed photos are in `.runs/ref-trees/` (not in git).

Method note: everything here was read from the papers and the FVS document, and the numbers were then computed by hand-checkable formulas. Nothing was run in Unreal.

## 1. Crown width against DBH

**Form.** Bechtold (2003), Table 3, equation (4): `LCW = b0 + b1*D + b2*D^2`. LCW is the mean of the widest crown axis and the axis across it, in feet. D is DBH in inches. The data are trees of 5.0 in. (12.7 cm) DBH or more from open-grown-excluded plots, so they are stand-grown trees. Most oaks have no `b2` term (not significant). Source: [Bechtold 2003, Forest Service Treesearch PDF](https://research.fs.usda.gov/download/treesearch/6206.pdf), Table 3 (page 276) and the Methods text.

**Coefficients, DBH only (equation 4).** The PDF text layer is OCR and was read by eye. I cross-checked each `b1` against the equation (5) and FVS values for the same species (they agree to within 0.01 to 0.1).

| Species | b0 | b1 | b2 | R-square | RMSE (ft) |
|---|---|---|---|---|---|
| White oak | 5.9658 | 1.5212 | none | 0.68 | 4.8 |
| Scarlet oak | 3.9710 | 1.6927 | none | 0.63 | 5.6 |
| Chestnut oak | 4.6382 | 1.7431 | -0.0189 | 0.54 | 5.3 |
| Northern red oak | 6.2141 | 1.4026 | none | 0.61 | 5.7 |
| Black oak | 6.2450 | 1.3744 | none | 0.62 | 4.7 |

The error is large. RMSE of 4.7 to 5.7 ft is about 1.4 to 1.7 m on a single tree, and the CV is 23 to 26 percent. Treat the table as a mean, not a limit. The paper's DBH range for these species runs to about 32 in. (81 cm) or more, so 15 to 50 cm is inside it.

The FVS Northeast variant uses the same Bechtold equations (with crown ratio and a Hopkins index term) for forest-grown crown width: [FVS NE overview, section 4.4 and table 4.4.1](https://www.fs.usda.gov/fmsc/ftp/fvs/docs/overviews/FVSne_Overview.pdf). Its values for northern red oak (2.8908, 1.4077, crown ratio term 0.0643) match Bechtold equation (5).

**Heights.** Same FVS document, section 4.1, table 4.1.1. Default for these oaks is the Wykoff curve `HT = 4.5 + exp(B1 + B2/(DBH + 1))`, HT in feet and DBH in inches. Coefficients (B1, B2): white oak 4.5463, -5.2287; scarlet oak 4.5225, -4.9401; chestnut oak 4.4618, -4.8786; northern red oak 4.5202, -4.8896; black oak 4.4747, -4.8698. These are a default fit over the Northeast and are not site-specific.

## Table: crown width (CW, m), height (H, m) and CW/H

Computed from the equations above. DBH in cm, converted to inches for the formulas.

| Species | DBH 15 cm | DBH 25 cm | DBH 35 cm | DBH 50 cm |
|---|---|---|---|---|
| White oak | CW 4.6, H 14.8, **0.31** | CW 6.4, H 19.1, **0.33** | CW 8.2, H 21.5, **0.38** | CW 10.9, H 23.7, **0.46** |
| Scarlet oak | CW 4.3, H 15.1, **0.28** | CW 6.3, H 19.2, **0.33** | CW 8.3, H 21.5, **0.39** | CW 11.4, H 23.5, **0.48** |
| Chestnut oak | CW 4.4, H 14.4, **0.30** | CW 6.1, H 18.2, **0.33** | CW 7.6, H 20.4, **0.38** | CW 9.6, H 22.2, **0.43** |
| Northern red oak | CW 4.4, H 15.2, **0.29** | CW 6.1, H 19.2, **0.32** | CW 7.8, H 21.5, **0.36** | CW 10.3, H 23.5, **0.44** |
| Black oak | CW 4.4, H 14.6, **0.30** | CW 6.0, H 18.4, **0.33** | CW 7.7, H 20.6, **0.37** | CW 10.1, H 22.5, **0.45** |

Range at DBH 25 cm: CW/H 0.32 to 0.33. At DBH 35 cm: 0.36 to 0.39.

Read against our oaks (14 to 18 m tall, DBH 25 to 29 cm, CW/H 0.17 to 0.22, so crown width of roughly 2.4 to 4 m): at DBH 27 cm the table gives about 6.5 m of crown width. Using our own heights instead of the curve's (16 m), that is about 0.40. Even the low side of the error band (minus one RMSE, about 1.5 m) gives about 4.5 to 5 m, which is still wider than ours.

**European source.** Spiecker (2021), [Annals of Forest Research 64(1)](https://www.afrjournal.org/index.php/afr/article/viewFile/2207/1148), fits `dc = 0.20 + 0.209*d1.3 - 0.015*age` for Quercus robur and Q. petraea managed stands (1300 trees, ages mostly 40 to 120, R-square 0.77). The paper does not print units. Taking d in cm and dc in m gives 4.5 m at 25 cm (age 60), 6.3 m at 35 cm (age 80), and 9.1 m at 50 cm (age 100). Those fit well with Bechtold, which supports the unit reading. Oaks in these stands are managed for straight stems, so they sit at the narrow end. Pretzsch et al. (2015, Urban Forestry and Urban Greening 14) has a Quercus robur stem diameter to crown width relationship, but I could not open the paper, so no coefficients are given.

## 3. Live crown ratio

No field table of live crown ratio by DBH for forest-grown oaks was found. The best cited number is a model. The FVS NE crown ratio equation (section 4.3.1, table 4.3.1.1) is `CR% = 10 * (b1/(1 + b2*BA) + b3*(1 - exp(b4*DBH)))`, with BA the stand basal area in ft2/ac and DBH in inches. At BA 100 ft2/ac (about 23 m2/ha, a closed stand) it gives:

| Species (FVS group) | 15 cm | 25 cm | 35 cm | 50 cm |
|---|---|---|---|---|
| White oak (22) | 35% | 38% | 40% | 41% |
| Scarlet oak (23) | 36% | 39% | 42% | 47% |
| Chestnut oak (24) | 35% | 39% | 42% | 47% |
| Northern red oak (25) | 40% | 45% | 48% | 52% |
| Black oak (26) | 40% | 42% | 44% | 47% |

Source: [FVS NE overview](https://www.fs.usda.gov/fmsc/ftp/fvs/docs/overviews/FVSne_Overview.pdf), tables 4.3.1.1 and the species list in section 2. The basal area of 100 is my assumption. Higher basal area lowers the ratio. These are the model's dubbed values, not measured trees.

Crown ratio in Bechtold's data is the "uncompacted" kind (gaps in the crown are not subtracted), range 5 to 99 percent. A search result also suggests that pole-sized oaks start to lose growth below about 40 to 50 percent crown ratio (Stringer 2023, University of Kentucky FOR-166). I saw that only as a search snippet.

## 4. Branch angles

No field measurement of first-order oak limb angles from the trunk was found. What turned up:

- A plant patent for a Quercus cultivar describes branching at "approximately 45 to 90 degrees from trunk" on a one-year-old nursery tree. It is a description of a cultivar, not a measurement of forest trees: [USPTO PP28585](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/PP28585).
- Field dissection work on Quercus virginiana and a beech study that compares protractor and laser-scan angles exist, but I did not read them, so no angle values are quoted.

Use the photos below as the visual reference for limb angle instead.

## Reference photos

Saved in `.runs/ref-trees/` with `sources.json` (file, page, author, license, species, forest or open). They are 1200 px Commons thumbnails (portrait ones are about 1280 px wide). The folder is ignored by git.

| File | Species | Setting | License |
|---|---|---|---|
| forest_1_red_oak_nara.jpg | Quercus rubra | Forest, tall clear stem, in leaf, side view | Public domain (US Forest Service, via NARA) |
| forest_2_white_oak_woods.jpg | Quercus alba | Forest, tall trunk, in leaf, dark | CC BY-SA 3.0 (Famartin) |
| forest_3_white_oak_woods_leafout.jpg | Quercus alba | Forest, leafing out, shot looking up | CC BY-SA 3.0 (Famartin) |
| open_1_pedunculate_oak_field.jpg | Quercus robur | Open grown, field edge, spring leaf | CC0 |
| open_2_pedunculate_oak_heath.jpg | Quercus robur | Open grown, heath, full leaf | CC0 |
| open_3_white_oak_cemetery.jpg | Quercus alba | Open grown, cemetery, in leaf, leaning | CC BY-SA 4.0 (Famartin) |

Limits: the two woodland white oak shots look up from below, so crown width is hard to read in them. Only the NARA red oak shows a forest oak from the side with a clear stem, and it is a black and white archive photo. A better set of side views of forest oaks is still missing.

## Not verified

- Bechtold's coefficients come from an OCR text layer. I read them by eye and cross-checked against equation (5) and the FVS table, but I did not view the page images. The `b1` for white oak (1.5212) and the `b0` for scarlet oak (3.9710) are the least certain.
- The CW/H values mix two models (Bechtold for width, FVS Wykoff for height). The FVS height curve is a Northeast-wide default and may differ for Hocking Hills sites. I did not check it against measured heights.
- The crown ratio table is a model output at an assumed basal area, not field data.
- Spiecker's equation units are inferred, not printed. The Pretzsch (2015) coefficients for Q. robur were not read. Attocchi and Skovsgaard (2015) was seen as an abstract only.
- No oak branch angle field data was found.
- Photos were looked at once as images for species and framing. Species labels come from the Commons file names and categories, not from my own identification.
