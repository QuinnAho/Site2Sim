---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the web, the UE 5.9.0 source on disk and the repo's own notes. Nothing was run or installed
---
# The closer layer: patches from low drone and car imagery

> [!note] Orchestrator review, 2026-11-27
> - Asked for after the owner's direction of 2026-11-27 (D-022): a height map alone may not be good enough, and imagery from closer to the ground should make better recreations.
> - Read by the orchestrator, not checked. Nothing here was run. The accuracy figures for RTK flights come from search snippets, not from a paper that was opened.
> - Three findings shape the plan. There is no open street-level imagery inside the first site's square, so the closer imagery has to be the owner's own. The capture tool it recommends is an install with terms tied to revenue, so it is the owner's call. And keeping a scan's own texture touches the owner's rule that imagery is never projected onto geometry, so that is the owner's pick too.
> - The options and a recommendation are in [[Closer Layer - Approaches]].

Tags: [O] opened, read by me. [M] only mentioned (search snippet or memory).


## Recommendation
1. Build patches with classic photogrammetry from the owner's own RTK drone flights. First pick RealityScan (free under 1 M USD revenue, Windows CLI) [O]. Second pick COLMAP (BSD) plus a meshing step we write [O].
2. Keep feed-forward models (MapAnything Apache checkpoint, VGGT commercial checkpoint) as a fast preview and a pose seeder, not the metric truth.
3. Splats are a look-and-AI lane, not the geometry lane. Original Inria splat code is non-commercial. Use gsplat (Apache) [O] if splats are ever wanted.
4. Place the patch with RTK camera positions first, then a rigid plus scale fit of the patch ground to the 1 m lidar terrain. Check against held-out points.
5. Put the patch in as a Nanite static mesh over a Landscape visibility hole. Mesh Terrain stays a later spike.
6. Rule about imagery: keep the scan texture inside scan patches, labelled as such (option B below). Re-dressing with library materials is a second lane.
7. First experiments: a public set with ground truth (E1), the GoPro clip as a registration-math test only (E2), then one real flight at the park (E3).
8. Street imagery is thin and licensed share-alike. Treat it as a pose-check, not a source. Panoramax shows none inside the site square.

## Q1. Methods
| Method | Output | Code licence | Weights licence | Windows, 8 GB | Scale truth |
|---|---|---|---|---|---|
| RealityScan 2.x (Epic) | textured mesh, dense cloud, ortho | closed, EULA [O] | none | Windows 64, NVIDIA CUDA 3.5, 1 GB VRAM min, 8 GB RAM min [O] | metric if GPS, control points or a known distance is used [O commands] |
| COLMAP 4.x | sparse and dense cloud, poses | new BSD [O] (third-party deps separate) | none (learned matchers have own) | Windows binaries [O] | arbitrary until aligned to GPS or control points |
| COLMAP global mapper (ex GLOMAP) | poses, faster | in COLMAP since 4.0 [M, search] | none | same | same |
| AliceVision / Meshroom | textured mesh | MPL-2.0 for Meshroom [O], AliceVision [M] | none | Windows binaries [O], CUDA for depth [M] | via GPS or control points |
| OpenDroneMap | mesh, ortho, DSM, georeferenced cloud | AGPL-3.0 [O] | none | Windows installer [O] | georeferenced from EXIF or GCPs [O] |
| OpenMVS | dense mesh | AGPL-3.0 [O] | none | yes | n/a |
| Inria 3D Gaussian Splatting | splats | non-commercial only, quoted clause [O] | n/a | needs 24 GB for paper quality [O] | none, scale from poses |
| gsplat (Nerfstudio) | splats | Apache-2.0 [O] | n/a | Windows wheels and source guide, memory lower than Inria [O] | none |
| 2DGS | splats plus TSDF mesh | licence file not read [not verified] (Inria lineage, expect non-commercial) | n/a | n/a | mesh in pose scale |
| MapAnything | depth, poses, point maps, metric | Apache-2.0 code [O] | Apache checkpoint `map-anything-apache`; default checkpoint is CC-BY-NC [O] | repo shows conda and Linux commands, Windows not stated [O]; no VRAM figure [O] | metric by design, takes optional poses, no GPS input [O] |
| VGGT | poses, depth, points | commercial use allowed excluding military [O] | original 1B is non-commercial; commercial one needs an application form [O] | no figure [O] | scale not stated [O] |
| Depth Anything 3 | depth, poses, splats | Apache-2.0 [O] | per model: BASE, SMALL, METRIC-LARGE, MONO-LARGE Apache; LARGE, GIANT, NESTED-GIANT CC BY-NC [O] | streaming mode under 12 GB [O] | METRIC-LARGE gives metres from focal length [O] |
| DUSt3R / MASt3R | points, poses | CC BY-NC-SA, plus training-set terms [O MASt3R] | non-commercial | n/a | n/a |

Notes
- Photogrammetry still gives the best measured scale and detail. The feed-forward models are fast but I found no accuracy figure in the pages I opened, only a "metric" claim. Treat as unproven for survey use.
- Only the Apache checkpoints go in a default path. Weights follow their own card, not the repo licence.
- Splat to mesh needs a mesh step (TSDF from rendered depth, as 2DGS does [O]). Splat meshes are rougher than photogrammetry meshes for hard edges like rock lips. [M, field view]

## Q2. Ready-made tools
| Tool | Unattended CLI | Terms | Note |
|---|---|---|---|
| RealityScan 2.1 | yes. Headless mode and commands (`importGroundControlPoints`, `importFlightLog`, `importColmap`, `detectMarkers`, `update`, `defineDistance`) [O]. Linux CLI runs the Windows exe in Wine and is "the same pipeline as the Windows version" [O]. REST and gRPC remote plugin [O] | EULA: seats needed unless group revenue under 1 M USD over 12 months, or non-commercial, or education; revenue counts funds raised; no SaaS or hosted use; no restriction on output; Epic gets no rights in content [O, sections as reported by the page reader] | The EULA says nothing about CLI or automation [O]. Older "CLI licence" pages redirect to the licence page [O]. A forum report says normal and high model steps need a GPU [M] |
| COLMAP | yes | BSD [O] | Dense step needs CUDA [M]. Good pose engine; we write the mesh step |
| Meshroom | `meshroom_batch` [M] | MPL-2.0 [O] | Slower, less polished than RealityScan [M] |
| OpenDroneMap | yes | AGPL [O] | Left out by rule. Use only as a reference to compare against, never shipped |

Trap: RealityScan is free only under the revenue line and the owner's group counts. If the project ever takes funding, the seat price is 1,250 USD per seat per year [O].

## Q3. Data
| Source | What | Licence and access | Verdict |
|---|---|---|---|
| Owner's flights | nadir plus oblique, RTK if available | owner's, private | the real source. Fly 70 to 80 percent overlap, an orbit of the shelter, a low pass inside the slot [M, practice] |
| Panoramax | street imagery, STAC API | per picture; every picture I saw is CC-BY-SA-4.0 [O]. Keyless reads worked [O] | share-alike on derived material is a trap for a default path; see Q6 |
| Mapillary | street imagery | CC BY-SA 4.0 by default, some CC BY-NC-SA datasets; each app needs a client id; derived works of the service banned; training allowed as a commercial purpose; attribution required [O terms] | needs a key, so not checked |
| KartaView | street imagery | not read; a keyless request returned nothing useful | not verified |
| Google Street View | street imagery | terms not read; do not use [M] | out |
| OpenAerialMap | drone orthos | licence not found on the page I opened [O] | orthos only, no raw frames [M] |
| EuroSDR RPAS benchmark | raw drone images, checkpoints, RTK and lidar, quarry in UK | open on Zenodo; licence not read [M] | candidate for E1 if its terms are open |
| Zurich Urban MAV | 81 k low-altitude images, photogrammetry ground truth | "no restriction" per an earlier repo note [M, in repo note] | candidate for E1 |
| GoPro karma clip (in repo) | 854x480, 12.08 s, 29.97 fps, 12 frames extracted, 48 telemetry rows at 3.6 Hz, southern California, Apache or MIT [O manifest] | open | pose and registration test only |

Coverage at the first site (keyless Panoramax, bounding box roughly 2 km around 39.43 N, 82.54 W):
- Inside the square: zero pictures [O, query returned 0].
- Just outside, near 39.4195 N, 82.529 W: one Insta360 sequence from 2025-08-18, 100 or more frames, CC-BY-SA-4.0 [O]. That is the nearest street coverage and it is a 360 camera, so it is useful for pose checks only.
- Mapillary: could not be checked without a key (the keyless call gave a server error). KartaView: not checked. Say so plainly: Mapillary may have more coverage.

## Q4. Registration
| Route | What it needs | Expected accuracy | Source |
|---|---|---|---|
| Camera GPS (consumer) | EXIF | metres; a consumer GPS plus pose prior | repo spec says metres off; not re-measured |
| Camera RTK or PPK, calibrated | RTK drone, or PPK with a base | about 1 to 2 times ground sample distance when RTK is used, but systematic offsets in height can reach tens of cm if the lens is uncalibrated [M, search of Seidl 2021]; a vendor says within 5 cm for its RTK drones [M, vendor] | PMC and MDPI papers [M] |
| Ground control points | 5 minimum, 8 to 10 for big jobs, spread across heights and corners; at least 3 photos each [O ODM docs] | ODM gives no figure [O]; survey-grade points give GSD-level fit [M] | ODM docs |
| Control points read from the lidar terrain and aerial image | pick features visible in both (rock corners, road edges), take x, y from NAIP and z from the 1 m DEM | limited by the data: lidar vertical error and 0.3 m imagery; I could not open the USGS accuracy spec. The 1 m DEM comes from QL2 or better lidar [O], numbers not read | USGS page [O] |
| Fit the patch ground to the lidar DEM (ICP style, rigid plus uniform scale) | patch ground points in open ground, not canopy | best option for height; cannot fix overhangs; needs bare ground in view | method [M] |

Recipe
1. Run the reconstruction with camera positions as priors (RealityScan `importFlightLog` or COLMAP priors) and, if available, `defineDistance` on a measured length.
2. Convert camera positions from lat, lon to the site frame with the same projection code the base uses.
3. Fit a 7-parameter transform (rotation, translation, scale) from patch ground samples to DEM heights, using only points on open ground. Report the residual.
4. Check scale with one tape distance across a shelter mouth, not used in the fit.
5. Store the transform and residuals in the manifest, as the spec asks.
Canopy blocks GPS and view in the gorge, so expect weaker poses there. Add 3 or more targets in the slot if the flight allows.

## Q5. Into Unreal 5.9
| Route | How | Collision | Lighting | State |
|---|---|---|---|---|
| A. Nanite static mesh plus Landscape hole | Paint the Landscape visibility layer to cut a hole; the engine has a visibility layer and hole material [O: LandscapeProxy.h, LandscapeComponent.h]. Place the mesh at the same height. Landscape Nanite is a proxy option [O: bEnableNanite default false] | Hole removes landscape collision [M]; give the mesh complex-as-simple collision, build at import | Mesh gets Lumen and shadows like any mesh; matches the level | known path, recommended |
| B. Mesh Partition | Boolean modifier, texture patch, mesh project [O repo notes] | complex only [O repo notes] | normal mesh lighting | experimental; no automation tests; repo notes say do not plan the base on it |
| C. Gaussian splat plugin | PLY or SPZ import, default off, experimental [O repo notes] | none found | unlit, no shadows, no Lumen found [O repo notes, absence of matches] | for a visual layer only |

Seam: lift the patch edge a few cm above the landscape, or skirt it down; blend its border vertices to the DEM over a few metres. Both are my read, not tested. Overhangs live only in the patch, so the hole under them can be left open or capped by the patch mesh. Scans of 100 to 500 k triangles per patch are fine for Nanite; no 8 GB timing was measured.

## Q6. The imagery rule
| Option | Cost | What the field does |
|---|---|---|
| A. Scan texture everywhere | breaks the owner rule; lighting is baked | what photogrammetry tools output by default [M] |
| B. Keep scan texture inside scan patches, mark them in the manifest as photographic | small break of the rule, limited to private patches; a patch is not a replica elsewhere | common in digital twins and AV sims |
| C. Geometry and classes only, re-dress with library materials | needs labels per triangle (rock, soil, root, wall); more work; looks uniform; honours the rule fully | closest to the rule; in practice labels come from a segmentation model, and I did not read any licence for one |
| D. Between: bake the scan albedo to a low-pass colour map for tint only, keep detail from library materials | cheap tint, lighting still baked unless de-lit | [M, common practice] |

My read: ship B for the first patch (it answers the owner's goal), and make C a lane after the geometry works. Street imagery under CC-BY-SA carries share-alike on adapted material, so its texture must not enter the default package [M, licence text not read].

## Q7. Smallest experiments
| # | Test | Needs | Time | Decides |
|---|---|---|---|---|
| E1 | RealityScan CLI headless on an open drone set with ground truth (Zurich subset or EuroSDR); score against truth | the set, RealityScan install (needs owner yes), GPU | 1 to 2 days | does the CLI run unattended on this PC; mesh error in cm against truth |
| E2 | GoPro clip in repo: use only `track.csv` and the 12 extracted frames to test the code that turns lat, lon, alt, attitude into site-frame poses and writes them as a flight log. Do not reconstruct: 854x480 and 12 s is too little | files already in repo | half a day | the pose-to-frame code and flight-log import format. Telemetry is 3.6 Hz and consumer grade, so it proves the math, not accuracy |
| E3 | One real 20 minute flight over a rock shelter, RealityScan plus 4 targets surveyed with RTK; fit to lidar | owner flight, RTK rover or targets | 1 day fly, 1 day process | registration residual; overhang geometry quality; whether canopy kills the gorge |
| E4 (optional) | Import the E3 mesh in UE with Landscape hole, check collision and Lumen | built Landscape | 1 day | Q5 route A |

## Q8. Validation check
Compare patch against data not used in the fit:
1. Check points: at least 3 surveyed targets or lidar-visible corners held out. Report horizontal and vertical error in cm.
2. Scale: one tape distance across the patch; ratio within 0.2 percent [my target, not sourced].
3. Ground height: sample patch ground against the DEM at held-out grid cells on open ground. Report median and 95th percentile of dz. The DEM has its own error, so the pass line is relative to it.
4. Footprint: patch bounds inside the cut hole, seam gap under a set number of cm.
5. Repeat: a second flight of the same place should land within the first residual.
A new check is trusted after one true pass and one true fail (project rule): shift the patch 1 m and expect a fail.

## Verified by opening
RealityScan EULA, licence page, download page, 2.1 notes, Linux install page, alignment commands page (command list); COLMAP README; MapAnything README and Apache model page; VGGT README; Depth Anything 3 README; Inria 3DGS licence; gsplat README; 2DGS README; MASt3R README; ODM README and GCP page; OpenMVS and Meshroom repo pages; Mapillary terms; Panoramax search API (two keyless queries, raw JSON); USGS 3DEP page; GoPro clip manifest and the telemetry; engine headers for the Landscape visibility layer and Nanite flag; the two repo research notes and the spec lines.

## Not verified
- Mapillary, KartaView and Street View coverage at the site; Mapillary terms for derived meshes beyond the quoted clauses.
- 2DGS, AliceVision, Panoramax, OpenAerialMap, EuroSDR and Zurich licence texts.
- Any accuracy number for feed-forward models, splat meshes, or RTK without control (only snippets).
- USGS QL2 accuracy numbers; RealityScan CLI licence rule on Windows; RealityScan timings on this PC; Nanite and landscape-hole behaviour in 5.9 (nothing run); hole removing collision.
- The Seidl 2021 and DJI figures (search snippets only; the paper page was blocked).
