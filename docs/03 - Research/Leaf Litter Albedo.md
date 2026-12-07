---
updated: 2026-12-06
---
# Leaf Litter Albedo

Answer: measured on 2026-12-06 from the open Kothari 2024 litter spectra (EcoSIS copy). Dry oak litter on a single-sample probe reads Y 0.154 (range 0.078 to 0.321, 137 samples) in one set and Y 0.333 (0.228 to 0.454) in the other. The export does not say which set is intact and which is ground leaf powder, so the label is not known. Powder usually reads brighter, so the 0.154 set is probably the intact leaf, but that is a reading aid, not a label. Against the build: the 0.019 surface scan is 4 times darker than even the darkest oak sample (0.078), so it is too dark. The 0.09 placeholder sits at the low end of the oak range. The 0.13 to 0.17 leaf scans match the 0.154 set. A porous, self-shadowed floor reads below a single leaf, but by how much is not measured. Cite the authors, the license is attribution.

## What was read
| Source | What it has | Numbers | How read | Terms |
|---|---|---|---|---|
| Kothari, Hobbie, Cavender-Bares 2024, Dryad dataset, https://datadryad.org/dataset/doi:10.5061/dryad.hdr7sqvrk (API record only) | Litter spectra, intact and ground, 11 temperate tree species, 400 to 2400 nm at 1 nm, files intact_spec.csv and ground_spec.csv | None. Dryad file downloads were refused on 2026-12-06 (API: 401 "must have current bearer token", public stream link: 403), so the files were not read from Dryad. | API record | `"license":"https://spdx.org/licenses/CC0-1.0.html"` |
| Same data on EcoSIS, https://ecosis.org/package/intact--and-ground-leaf-litter-spectra-from-cedar-creek-and-minneapolis (package record and CSV export, saved in `data/research/leaf_litter_kothari2024/`) | 643 spectra, 322 sample IDs, 321 of them twice. Oak: Quercus alba, ellipsoidalis, macrocarpa, rubra, 137 samples. Values are 0 to 1 fractions (record says unit "%"). | Run on the data, see "The recommended value". Row labels: not labelled. The pair rows are identical in every non-spectral column. The authors' repo page was read (file names only), no README or script text was reachable. | Package record and export, parsed 2026-12-06 | Record field: `"license": "Creative Commons Attribution"`. Dryad says CC0. Keep the citation with the number. |

Measurement geometry from the EcoSIS record: Spectral Evolution PSR+ 3500, lamp, contact measurement, foreoptic "leaf clip" and "benchtop reflectance probe", dried litter, "intact" or "ground". Not stated: single leaf or stack, and the background. The primary article (doi:10.1139/cjfr-2023-0280) was not read.

| Source | What it has | Numbers | How read | Terms |
|---|---|---|---|---|
| Richardson et al. 2021, New Phytologist, https://pmc.ncbi.nlm.nih.gov/articles/PMC7839683/ (first 100000 chars) | Live developing leaves, incl. northern red oak. No senescent leaves. | None usable. Only "reflectance 400 to 680 nm decreased as leaves developed" | Text | CC BY 4.0 |
| physicallybased.info | Materials table | Grass only (0.105, 0.133, 0.041). No leaf, bark, litter, soil or forest floor entry seen. | Page text | Not checked |

Leads found but not readable here (scanned or binary PDFs the tool could not decode):
- NBS report 4322, white oak (Quercus alba) leaves tracked over a year, air-dried and wet, visible and NIR, "until the leaf is dead on the floor". https://nvlpubs.nist.gov/nistpubs/Legacy/RPT/nbsreport4322.pdf . Likely the best old source. Probably a US government report, so public domain, not confirmed.
- USGS splib05a "oak leaf, dried" (Quercus robur, oven dried, on an absorbing bench): https://pubs.usgs.gov/of/2003/ofr-03-395/DESCRIPT/V/oak_oak-leaf-2.html returned 403. USGS data is normally public domain.
- ORNL DAAC OTTER SE-590 landscape reflectance (includes litter) and SNF leaf optical data (leaf litter, birch, maple, aspen). PDFs not decodable. ORNL data is normally open with citation.

## The recommended value
Run on the data, 2026-12-06, oak (Quercus) pooled, 137 samples per set. Y is luminous reflectance with the Wyman, Sloan and Shirley 2013 fit of the CIE 1931 curve and equal-energy light (an approximation). All values passed the 0 to 1 and Y 0.02 to 0.6 checks. Bands are mean reflectance over 400 to 500, 500 to 600, 600 to 700 nm, shown as mean (min to max).

| Set | Blue | Green | Red | 450 / 550 / 650 nm | Y |
|---|---|---|---|---|---|
| First row of each pair (probably ground powder) | 0.185 (0.114 to 0.263) | 0.321 (0.216 to 0.443) | 0.440 (0.326 to 0.565) | 0.184 / 0.319 / 0.441 | 0.333 (0.228 to 0.454) |
| Second row (probably intact) | 0.091 (0.053 to 0.243) | 0.143 (0.072 to 0.312) | 0.240 (0.121 to 0.394) | 0.088 / 0.141 / 0.238 | 0.154 (0.078 to 0.321) |

Per species Y, second row: alba 0.166, ellipsoidalis 0.121, macrocarpa 0.176, rubra 0.151. First row: 0.347, 0.294, 0.355, 0.336. All 11 species pooled (321 pairs), Y: first row 0.310 (0.168 to 0.454), second row 0.191 (0.078 to 0.411). The first row is brighter than the second in 295 of 321 pairs (mean ratio 1.78) and in all 137 oak pairs (mean ratio 2.23). That consistency is why the second row is probably the intact one, but it is not a label.

For the build: use the second set as the upper bound for oak litter, Y 0.154 (blue 0.09, green 0.14, red 0.24 as a linear-albedo stand-in). The leaf scans (mean linear rgb 0.170, 0.139, 0.050) agree on luminance but are less red and much lower in blue than this set. The 0.09 placeholder is below the oak mean but inside its range (0.078 to 0.321). Do not use 0.019. Spectral reflectance is not the same as an engine's linear base colour, and the floor under a canopy is lit differently, so treat these as bounds, not a texture. No correction for a litter layer is given: a porous floor reads below a leaf measured on a probe, and that value is not measured. Wet and aged litter are not in this data.

## How it moves
Unsourced reasoning, not read:
- Fresh fallen oak is tan to russet and brighter, aged litter is dark brown to grey and darker.
- Wet litter is darker than dry, since water fills pores and cuts scattering.
- Dead plant material is brighter than green leaves across the visible (a 1968 grass study, https://www.tandfonline.com/doi/pdf/10.1080/0028825X.1968.10428581, seen only as a search summary).
- Litter depth changes the spectrum (Hyperion dry deciduous forest study, search summary only).

## Not verified
- The intact and ground label of the two EcoSIS sets, and that the 0.154 set is intact.
- Any litter-layer value on the ground (only a probe reading of dried litter was measured).
- Wet against dry, fresh against aged, as numbers.
- Which EcoSIS rows are intact and which are ground (needs the labelled intact_spec.csv, or the article's methods).
- Whether the leaf was measured as a single leaf or a stack, and on what background.
- Licenses of the NBS, USGS and ORNL data.
- That physicallybased.info has no litter entry (only the fetched summary was seen).
