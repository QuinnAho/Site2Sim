# Research: Site2Sim

Nov 26, 2026

**The project:** Site2Sim turns any real-world site into a simulation-ready 3D environment with one command. Give it coordinates and photos, and it builds a georeferenced Unreal environment from open map data, procedural scatter and scanned patches.

## Bottom line

Leverage almost everything. Slice 1 is open data plus existing Unreal tools, slice 2 is a published recipe, and the real building is the join between them.

| Stage | Use what exists | Build | Watch |
| --- | --- | --- | --- |
| Location to data | OpenTopography, ESA WorldCover, Meta canopy height, Overture Maps | One fetch script per bounding box | API limits and data licenses |
| Data to base world | TopoFetch or a plain Landscape import, PCG, Megascans | The rules that turn land cover and canopy height into scatter | Megascans license text for synthetic data |
| Photos to scan | COLMAP or MapAnything for poses, gsplat or Nerfstudio for splats, COLMAP or OpenDroneMap for the mesh | A capture checklist | Research-only code under Inria's license, and AGPL |
| Scan into the level | The CTU recipe, an Unreal splat plugin, NuRec if USD is needed | Registration and blending into the base world | Experimental engine features |
| Detail with no photos | Nothing yet | Nothing | Check again in six months |

Three experiments, in order:

1. Build one site from coordinates with TopoFetch, PCG and Megascans, and fly it in SITL.
2. Run the CTU recipe on one drone video of the same site.
3. Drop the scanned patch into the base world and measure the seam.

## Closest prior work

Each half of the idea has been built and published. Nothing found joins a location-driven base world to scan patches inside one drone sim.

| Work | What it does | What to take from it |
| --- | --- | --- |
| [USC ICT terrain paper](https://isprs-archives.copernicus.org/articles/XLVIII-2-2024/49/2024/isprs-archives-XLVIII-2-2024-49-2024.pdf) (2024, US Army funded) | Drone photogrammetry becomes splats in Unreal 5, with invisible photogrammetry meshes underneath for collision. Scenes of 1.2 to 28.8 million Gaussians ran at 16 to 60 fps on an RTX 3090 | The hybrid design works. Their pain points were the renderer (a 2 million particle cap per Niagara system), no streaming, thin objects missing from collision, and mesh-to-splat misalignment |
| [CTU drone lab pipeline](https://github.com/ctu-mrs/gaussian_splatting_pipeline) | Scripts that take photos or video through COLMAP, train a splat with Nerfstudio, build a Poisson mesh, and align the two for Unreal 5.7. The mesh serves collision and simulated LiDAR. A GPS variant reads DJI flight logs | An open recipe for slice 2. No license is stated, so ask before reusing code |
| [NVIDIA NuRec with 3DGUT](https://developer.nvidia.com/blog/how-to-instantly-render-real-world-scenes-in-interactive-simulation) | About 100 photos go through COLMAP and 3DGUT training, then export as USD into Isaac Sim. CARLA support is experimental | A working route from splats to USD |
| [SOUS VIDE and FiGS](https://arxiv.org/abs/2412.16346v2) (Stanford, 2025) | A drone sim made of a splat scene plus simple dynamics, rendering up to 130 fps. Policies trained on 100k to 300k samples flew zero-shot across 105 hardware experiments | Evidence that splat-rendered sim transfers to real drones |
| [Zero-shot forest flight](https://arxiv.org/pdf/2602.07101v2) (Shanghai Jiao Tong, 2026) | Ten 60 by 60 m forest scenes captured with fisheye stereo, LiDAR and RTK. Relightable splats with randomized lighting. Real flights up to 10 m/s on one RGB camera | Lighting randomization is what closed the gap outdoors: twilight success went from 3 of 10 to 8 of 10 |
| [CARLA Digital Twin Tool](https://carla.readthedocs.io/en/latest/adv_digital_twin/) | OpenStreetMap in, an Unreal map out: roads, procedural buildings, vegetation. About 10 minutes to generate 2 by 2 km, then hours to save. Experimental | The nearest open location-in tool for Unreal. Built for driving, and the page mentions no terrain elevation |
| [OpenTwinMap](https://arxiv.org/abs/2511.21925v1) (2025) | A Python framework that turns LiDAR and OpenStreetMap into terrain, roads and structures for Unreal and CARLA. Early stage | Argues for a Python pipeline kept separate from the engine, which is the design to copy |

## Splat to mesh

Splat-to-mesh works, but the strongest code is licensed for research only, so the safe default for commercial use is a photogrammetry mesh under a permissively licensed splat.

| Method | Year | What it gives | License and fit |
| --- | --- | --- | --- |
| [MILo](https://anttwo.github.io/milo) | SIGGRAPH Asia 2025 | Extracts the mesh during training. About ten times fewer vertices than earlier methods, and it covers whole scenes, backgrounds included | A [fork's license file](https://github.com/AntixK/MILo) is Inria's research-only license. Best quality found, but not usable commercially without Inria's consent |
| [MeshSplatting](https://meshsplatting.github.io/) | CVPR 2026 | Trains a connected, opaque triangle mesh directly. Ships a Unity project with physics and a walkable scene. 0.69 dB better than MILo on one benchmark, with training twice as fast | Code is public but no license is stated. The one to watch, because its output is already what a game engine wants |
| [CityGaussianV2](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d218ec74edbfc494fa7d7a253951c603-Abstract-Conference.html) | ICLR 2025 | Scales surface-accurate splats to city size, with up to 10 times compression and about half the memory | The reference for large outdoor scenes. License not checked |
| [Aerial Gaussian Splatting](https://arxiv.org/pdf/2409.00381) | 2024 | Chunks large aerial surveys. Mean error of 0.45 m against 0.52 m for classic photogrammetry on one dataset, slightly behind on another | No code release mentioned. Evidence, not a tool |
| [GOFish](https://arxiv.org/pdf/2610.37818) | 2026 | Trains on fisheye footage directly and extracts an aligned collision mesh | No code or license yet. Relevant because FPV cameras are wide-angle |

- **Licensing decides more than quality.** [Inria's original splatting code](https://scancode-licensedb.aboutcode.org/gaussian-splatting-2024.html) allows research and evaluation only, and commercial use needs their consent. [gsplat](https://arxiv.org/pdf/2409.06765) is Apache 2.0. Check each repository's license before it touches the codebase.
- **Where splat meshing wins.** A [2026 test against laser scans](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/801/2026/) found classic photogrammetry slightly better on stable architecture, and MILo much better on a dense tree, with far fewer outliers.
- **For terrain** that points to photogrammetry or public elevation for the ground, and splat-based methods for trees and thin structures.

## Reconstruction at scale

Do not write a reconstructor: open tools already cover camera poses, splats and georeferencing, and the 2026 feed-forward models cut pose solving from hours to minutes.

| Tool | Job | Notes |
| --- | --- | --- |
| COLMAP with Nerfstudio | Camera poses, a dense mesh and a splat from photos or video | The exact recipe in the [CTU pipeline](https://github.com/ctu-mrs/gaussian_splatting_pipeline) |
| [gsplat](https://arxiv.org/pdf/2409.06765) | Splat training library | Apache 2.0. Multi-GPU training for large scenes, and depth maps that help meshing |
| [MapAnything](https://github.com/facebookresearch/map-anything) | Poses and geometry from images in one pass | Code is Apache 2.0, and one of the two weight sets is Apache for commercial use. Exports COLMAP format for gsplat. Also runs VGGT, MASt3R and Pi3 through one interface |
| [GeoFF3D](https://arxiv.org/pdf/2608.28288) | Feed-forward mapping for drone surveys, anchored on GNSS | 2,000 images in about five minutes on about 16 GiB of GPU memory. Output is georeferenced and gravity-aligned. Code is public, no license stated |
| [OpenFlyScan](https://arxiv.org/pdf/2609.24253) | Tells the drone where to fly again | Predicts which regions will reconstruct badly before training. About 1 km2 took about 10 hours. Code is promised, not released |
| [OpenDroneMap](https://github.com/opendronemap/odm) | Classic drone photogrammetry: orthophoto, elevation model, point cloud, textured mesh | Command line and Docker. AGPL-3.0, so run it as a separate tool and check the license terms first |

- **Scale reference.** One [industry guide](https://ar-go.co/blog/gaussian-splatting-production-workflow/) reports a 3.7 km2 campus that took 20,169 aerial photos and produced about 110 million Gaussians.
- **Commercial suites.** The same guide notes that DJI Terra has trained splats from survey photos since version 5.0 in July 2025.

Open question: is DJI software acceptable for this project?

## Open geo data

Everything slice 1 needs is free to download: elevation, land cover, tree height, buildings and roads.

| Layer | Source | Detail | Terms |
| --- | --- | --- | --- |
| Elevation | [OpenTopography APIs](https://www.opentopography.org/node/3158) | Copernicus 30 m and other global models. USGS 3DEP at 10 m and 30 m for the US | Free key, 50 calls a day for non-academic users. Commercial software integration needs an Enterprise key. The 1 m US data is academic-only through this API, so check USGS directly |
| Land cover | [ESA WorldCover](https://registry.opendata.aws/esa-worldcover-vito/index.html) | 10 m, 11 classes, maps for 2020 and 2021 | CC-BY 4.0, open S3 bucket |
| Tree height | [Meta and WRI canopy height v2](https://arxiv.org/pdf/2603.06382) | About 1 m, global. Mean error 3.0 m, and it underestimates the tallest trees | On AWS under the DINOv3 license. Read that license before commercial use |
| Buildings | [Overture Maps](https://docs.overturemaps.org/guides/buildings) | Footprints with height or levels where known, merged from OpenStreetMap, Esri, Microsoft and Google | ODbL. Free on S3 and Azure, latest release 2026-11-18 |
| Roads | OpenStreetMap | The road network the [CARLA tool](https://carla.readthedocs.io/en/latest/adv_digital_twin/) builds from | ODbL |

How they combine: elevation shapes the ground, land cover picks the surface and scatter type, canopy height says where trees stand and how tall, and footprints place buildings.

## Generated detail

Generating ground-level detail from overhead imagery is active research with no usable release yet, so slice 3 stays watch-only.

| Work | Input | What it shows | Status |
| --- | --- | --- | --- |
| [Skyfall-GS](https://arxiv.org/html/2510.15869v1) | Satellite imagery only | City-block splat scenes for drone-altitude views, refined by a diffusion model | Heavy compute and over-smoothed street-level textures. Code promised on acceptance |
| [Orbit to Ground](https://arxiv.org/html/2512.07527v2) (Dec 2025) | 11 satellite images of a 4 km2 area | A watertight mesh with roofs and facades, plus generated textures. About 1.5 hours per km2 on one GPU | Cannot model bridges or overhangs. No code stated |
| [ProDiG](https://arxiv.org/html/2604.02003v1) (Apr 2026) | Aerial imagery only | Lowers the viewpoint in stages, with a diffusion model repairing each stage | No code |
| [Cross-View Splatter](https://arxiv.org/html/2605.19656) (May 2026) | GPS-tagged ground photos plus a satellite tile from a map service | Splats in a single pass, over a 244 m extent | Code promised. Map-imagery licensing limits what data they can release |
| [Cross3R](https://arxiv.org/pdf/2605.07978) (2026) | A satellite tile plus a drone image, a ground image, or both | 3D points and camera poses in one pass. Drone position error of 2.38 m against 12.06 m for the baseline | Three images at most, pinhole cameras only, no code. Useful as a way to register drone photos to a map |
| [Marble into Isaac Sim](https://developer.nvidia.com/blog/simulate-robotic-environments-faster-with-nvidia-isaac-sim-and-world-labs-marble) (Dec 2025) | A generated world | Exported as splats plus a collider mesh, the same pattern as scanned scenes | Alignment and scale were set by hand and are approximate |

Generated worlds are plausible, not accurate. They suit variety in training data and do not suit replaying a real flight.

## Gaps

The unbuilt part is the join: a location-driven base world and scan patches in one georeferenced Unreal level, produced by one command. Nothing found in this survey does that.

- **Patch into base.** Blending a scanned patch into a generated base world, with matched ground height, seams and lighting. Each paper handles one source or the other.
- **Scan to editable terrain.** Partly closed already. Unreal 5.8 can convert a static mesh, scans included, into editable Mesh Terrain. What is left is cleaning the scan first: removing trees and buildings, filling holes and turning textures into material layers.
- **Land cover to scatter.** Turning land-cover classes and canopy height into PCG rules for Megascans assets. It is craft more than research. TopoFetch leaves it to the user, and Epic's 8 km survey-data guide shows one way to do it.
- **Registration.** Placing drone photos into the base world automatically. GNSS-anchored methods point the way: GeoFF3D has public code with no stated license, and Cross3R has no code yet.
- **Lighting.** A scan bakes in the light it was captured under. The forest-flight paper shows that randomized lighting matters for transfer to real flights.
- **How close is close enough.** No standard test turned up. Replaying a real flight through the generated site, side by side with the real video, would be ours.

Corrected later on November 26: Epic's [Introduction to Mesh Terrain](https://dev.epicgames.com/community/learning/knowledge-base/nK7J/unreal-engine-introduction-to-mesh-terrain) describes a Convert Mesh step, and the community guide [An 8 km Open World from Survey Data](https://dev.epicgames.com/community/learning/tutorials/Le2mo/an-8-km-open-world-from-survey-data-a-technical-guide-for-unreal-engine-developers-artists) covers data-driven paint layers and PCG ecosystems. Both pages are script-rendered, so these two points rest on search excerpts and not a full read.
