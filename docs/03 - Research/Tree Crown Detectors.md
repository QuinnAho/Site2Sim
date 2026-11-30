---
updated: 2026-11-30
type: research
source: a research agent read the pages linked below on 2026-11-30 and ran no detector. [O] official page, README, model card or source read. [P] paper read. [A] abstract or search snippet only. The USGS and Ohio service answers were live queries of the public service catalog (a read, not a model run). Nothing was installed.
---
# Tree crown detectors

Asked: is there an open detector that can count tree crowns from the NAIP image, as an independent check on the watershed crowns from the 1 m canopy height model (CHM)? Read, not run. Site: closed mixed deciduous forest on steep gorges, Hocking Hills, Ohio.

## 1. The imagery we have

| Fact | Value | Source |
|---|---|---|
| NAIP item under the site | One primary item, year 2023, flown 2023-05-25, `resolution_value` 0.3 m, 4 bands | [O] live catalog query of the USGS NAIP service, point at the site |
| Service mosaic | Pixel size 0.3, described as "primarily of 0.6 meter" imagery | [O] [service page](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer?f=pjson) |
| Ohio's own 2023 NAIP service | Pixel size 0.3, 5 bands in the mosaic | [O] [ODNR service](https://gis.ohiodnr.gov/image/rest/services/OIT_Services/NAIP_MOS_2023_IS/ImageServer?f=pjson) |
| Mix in the 2023 catalog (a box bigger than Ohio) | 32,259 items at 0.3 m, 21,524 at 0.6 m | [O] same query, grouped |
| What our fetch asks for | The item's own pixel lattice, so 0.3 m. No pixel is stretched | [O] `fetch/naip_usgs.py` (`build`, `window_on_grid`) |
| What the site grid keeps | Area-weighted average to the 1 m site cell | [O] `process/imagery.py:3` |

So the site's native NAIP is 30 cm, not 60 cm. The 1 m site raster throws that away. A detector must read the 0.3 m file from the fetch step, not the 1 m site image. May 25 is early: lower gorges may be late into leaf. Only one item was listed here, so 2023 is the newest the service shows for this point. Whether the 30 cm is a true 30 cm flight or an upsample is not stated on the pages read.

## 2. Detectors

| Tool | Code licence | Weights licence | Bands | Trained at | Accuracy read | Install and speed |
|---|---|---|---|---|---|---|
| DeepForest 2.1.0 (weecology) | MIT [O] | MIT, `weecology/deepforest-tree` card metadata [O] | RGB | 10 cm, 400 px windows (40 m) [A snippet of the docs and paper] | NEON crown recall about 72 percent at IoU 0.4; worse in diverse southern broadleaf [P, partial read] | PyPI says Python >=3.10 and <3.15 [O]. torch>=2.2, lightning, transformers, timm, kornia, geopandas, opencv [O]. Weights 32.3M params. CPU speed per km2 not found |
| DeepForest fine-tuned on NAIP 0.6 m (Mount Rainier, conifer) | MIT [O] | Checkpoints not in repo [O] | RGB | 0.6 m NAIP | Default model: F1 0.42 (treetop in box), 0.06 (IoU 0.5). Fine-tuned 0.75 and 0.44 [O README] | Same as DeepForest. Shows the default model is weak on 0.6 m |
| detectree2 | MIT [O] | CC BY 4.0, Zenodo, 7 files at about 500 MB [O] | RGB | Tropical and urban UK. "About 1 m" for one, 5 cm for another [O] | F1 0.57 vs DeepForest 0.52 on a temperate deciduous forest in Japan, imagery type not stated [O README] | Needs detectron2. It says "do not provide official support" for Windows, and pre-built CPU wheels are Linux with torch 1.8 to 1.10 [O]. No go on Python 3.13 Windows |
| Restor OAM-TCD models | Apache 2.0 [O] | CC BY-NC 4.0 on the repo page; SegFormer also under NVIDIA's research licence [O] | RGB | 10 cm, "optimised for 0.1 m/px" [O] | SegFormer mit-b5 F1 0.902 (canopy mask, not crowns). Mask-RCNN r50 mAP50 43.22 [O] | Fails the licence rule. A mask is not a crown count in closed forest anyway. The card says other resolutions "may be unreliable" |
| TreeCrownDelineation (AWF-GAUG) | MIT [O] | Not stated, hosted on a cloud share [O] | RGB + NIR, optional NDVI | Tested on 30 cm WorldView-3 and 5 cm aerial [O] | None on the page ("To do"). Paper not read | GDAL and PyTorch through conda, "pip version seems broken" [O]. Poor fit for uv on Windows |
| SAM and SAM 2 crown work (Teng 2025, ZS-TreeSeg, Pesonen 2026) | Not read | Not read | RGB, some with DSM | Drone | SAM out of the box does not beat a custom Mask R-CNN [A]. Others use SAM to refine lidar labels [A] | Research code, no crown tool found. Drone scale, not 30 cm |
| NAIP urban YOLOv9e (Remote Sensing 2026) | Not read | Not confirmed | RGB | 0.6 m to 1 m NAIP | F1 0.687, crowns under about 1.5 m missed [A, page blocked] | Urban, not forest |
| California urban trees (Ventura 2022) | Not read | Not stated | 4 band aerial | "High-resolution" | 73.6 percent precision, 73.3 recall, urban [A] | Urban, not forest |

Per-tree map products covering Ohio: none found. NEON publishes per-tree maps at 24 sites at 10 cm ([PLoS Biol 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11251727), partial read), and none of the sites named in the part read is in Ohio. The US Tree Map by EarthDefine is a 1 m canopy raster, and its page returned 403, so its licence and any per-tree layer are unread.

## 3. Plain answer

Every tool is trained finer than 30 cm, except TreeCrownDelineation, whose weights have no stated licence. DeepForest and the OAM-TCD models want 10 cm. Our image is 3 times coarser, and the 1 m site raster is 10 times coarser. The only measurement at NAIP scale (Mount Rainier, 0.6 m, conifer) shows the default DeepForest model finds the treetop in a box 42 percent of the time. Ohio broadleaf at 0.3 m is likely better than that, but no source measured it.

Honest options:

1. **Run DeepForest as is on the 0.3 m file** and treat the count as a loose check. Costs one install. Likely weak in closed canopy. A 2x to 3x upsample to match its 10 cm window is a common trick but no source read confirms it helps. Test both.
2. **A finer image.** Ohio's statewide program (OSIP) is 6-inch (15.24 cm) in its 2023 service ([ODNR](https://gis.ohiodnr.gov/image/rest/services/OCM_Services/OCM_MOS_2023_CIR_IS/ImageServer?f=pjson), pixel 0.1524, 3 bands). It returned NoData at the site point, so 2023 does not cover it. Other years were not checked. Usage terms read only as "public use at the user's own risk" in a snippet. That image is also 3 bands, no NIR.
3. **A detector trained at our scale.** Fine-tune DeepForest on about 100 hand-drawn crowns from the 0.3 m image. This is training, not the quick check asked for, and it needs labels.
4. **Drop the image count.** Check the crowns another way: run a second, different segmenter on the lidar point cloud (not the CHM), or check the watershed against hand-counted crowns on 2 to 3 small patches of the 0.3 m image. Both are independent of the CHM watershed and need no install.

## 4. Pick

Conditional pick: **DeepForest 2.1.0**, run on the 0.3 m NAIP read, as a count check inside a stated tolerance. Reasons:

1. It is the only candidate with MIT code and MIT weights that is both read and installable on Python 3.13 Windows with CPU.
2. detectree2 needs detectron2 (no official Windows). The OAM-TCD weights are non-commercial. TreeCrownDelineation has no weights licence.
3. It is weak at this scale, so the gate must be set before the install: on 30 hand-counted crowns, it must land within a tolerance set up front, or the image count is dropped for option 4.

Install it would need: `deepforest` plus about 25 dependencies (torch CPU, torchvision, lightning, transformers, timm, kornia, geopandas, opencv-headless, rasterio). Estimate 1.5 to 2.5 GB in the env with torch CPU, and about 130 MB of weights (32.3M params at 4 bytes). Both are estimates from package lists, not measured. Run it as its own `uv` dependency group.

## Not verified

- Every accuracy figure for DeepForest at 30 cm. None was found.
- The 10 cm training scale of DeepForest comes from search snippets of the docs and paper, not a page that states it.
- CPU time per km2 for any tool. Not found.
- Python 3.13 wheels for the whole DeepForest tree. PyPI says `<3.15`, its classifiers list only 3.10 to 3.12.
- DeepForest and PyPI metadata differ from the repo's pyproject (numpy, lightning pins). Check at install time.
- The SAM papers, the 2026 NAIP urban paper (403) and the California paper for code and weights.
- The licence of the Restor Mask-RCNN weights, the US Tree Map, and Ohio OSIP terms.
- Whether Ohio's 30 cm NAIP is a true 30 cm flight.
- Other years of OSIP at the site, and any NEON site list beyond the part read.
