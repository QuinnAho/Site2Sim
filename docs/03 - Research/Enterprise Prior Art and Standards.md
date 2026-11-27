---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Enterprise prior art for a site-to-simulation pipeline

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. Its "adopt now" list is taken into [[Architecture]]: a provenance record, a hash on every input and output, source and license per layer, standard file formats, and a terrain quality report with hard gates.
> - Several vendor pages would not load, so the product table has gaps. The standards table is the dependable part.


Date of research: 2026-11-27. Tags: (o) = opened the page, (m) = only seen in a search result, (inf) = my inference, not from a source.

## Answer first

The commercial field splits in two. Offline bakers (TerraTools, Terra Vista, Trian3DBuilder, RoadRunner, the CARLA tool) build a terrain database once and export it to a sim. Streamers (VR-TheWorld, Cesium for Omniverse, ArcGIS Maps SDK) serve tiles at run time. Site2Sim's "versioned package then thin engine step" is the baker pattern with a clean contract, which is what the enterprise side has been trying to standardise for years (OGC CDB). Nobody opened here builds a natural-landscape-first, one-command, open-data, license-tracked pipeline for drone flight. That is the niche.

## Adopt now (5)

1. Put a provenance record in the manifest, shaped like SLSA v1.0 provenance: build definition (inputs with digests, parameters), run details (tool versions, timestamps), and the output subjects with hashes. SLSA (o) lists exactly these fields; Build L1 only needs a few. Cost: one JSON file per build.
2. Hash every input and output in the manifest and rerun-check it. Reproducible-builds definition (o): same source, environment and instructions give bit-identical outputs, checked by cryptographic hash. Do it per stage, and record when a stage is not bit-identical (floats, threads) and why.
3. Store source and license per layer in a STAC-like record. STAC (o): Item = GeoJSON feature with assets and links; Collection adds extent, license, providers. Borrow the field names. Do not run a STAC API.
4. Use COG for rasters (elevation, masks) and GeoPackage or GeoParquet for vectors. COG (o) is an OGC standard, range-readable. GeoParquet (o) is an OGC incubating standard, v2.0.0. GeoPackage (o) is an OGC single-file SQLite. MAK's server (o) already takes GeoPackage and GeoTIFF, so these are the common ground.
5. Add a terrain quality report as a pipeline artifact with hard gates (void count, vertical datum, resolution, seams, tree density vs mask). Nobody opened publishes one (see practices), so it is both hygiene and a differentiator. Fail the build on gates.

## Adopt later (5)

1. Export a 3D Tiles tileset (OGC 3D Tiles 1.1, (o)) from the package, so Cesium for Omniverse (o), Cesium ion and ArcGIS-type clients can stream it. Do this when a second consumer exists.
2. OpenDRIVE export for roads (RoadRunner (o) and Trian3DBuilder (o) both export it; supports ASAM OpenDRIVE 1.4 to 1.8 per RoadRunner page). Only if ground vehicles or the CARLA ecosystem matter.
3. USD export with a Cesium-style georeference anchor. Cesium (o) puts a Georeference prim on every stage plus a globe-anchoring schema. (inf) Wait for a USD consumer; I did not open any ratified geospatial USD standard.
4. MAVLink and ROS 2 bridges at the sim edge once flight-software-in-the-loop starts. MAVLink (o) is a drone messaging protocol with XML dialects (common.xml). ROS 2 NavSatFix not opened.
5. Scanned-patch ingestion: COPC (o: LAZ 1.4 in a clustered octree) for point clouds, plus a splat or mesh path. NVIDIA NuRec (o) reconstructs camera or lidar data into OpenUSD scenes with 3D Gaussian splatting, so that is the reference design for the photo slice.

## Avoid (3)

1. Adopting the full OGC CDB. It is a whole-earth, versioned simulation datastore model (o) aimed at multi-vendor military sim; the page lists only a 2.0 core part and 1.x volumes. Borrow ideas (versionable, one store, layered by theme), not the directory structure.
2. A STAC API, tile server or any hosted service. Static files and a manifest cover a solo project. Streaming servers (VR-TheWorld, Cesium ion) solve a many-clients problem you do not have.
3. Locking to a vendor runtime or tool chain: RoadRunner needs MATLAB (m, via CARLA docs snippet), TerraTools and Terra Vista are quote-only, Vitruvio needs a CityEngine commercial license for commercial use (o), Cesium ion needs a paid plan for commercial use over a revenue threshold (o). Keep them as optional export targets behind the package contract.

## Where the niche remains

- All opened bakers target urban or road content (CARLA tool: OSM roads plus procedural buildings (o); Vitruvio: buildings (o); RoadRunner: roads (o)). TerraTools (o) and Terra Vista (m) do terrain but are quote-only and military-oriented.
- Free and open tools are experimental: CARLA states its Digital Twin Tool is experimental and not production ready, and that it needs hours to save (o).
- One command, open-data only, license-tracked manifest, natural landscape (trees, ground masks) for drones: not seen in any opened page. Not verified that no such product exists (Duality Falcon and Black Shark pages were thin).

## Product table

| Product | Inputs | Outputs | Bake or stream | Georeference | Formats | Extending | Price |
|---|---|---|---|---|---|---|---|
| Duality Falcon (o, duality.ai home only) | Not stated; "catalog of simulation-ready twins" | Cloud sim runs, synthetic data | Cloud sim, UE-based editor | Not stated | ROS/ROS2 via middleware | Python API, ROS2 | No price; free trial request |
| Black Shark (o, home only) | Satellite and aerial imagery | Terrain, building, infrastructure models, 3D reconstructions | Not stated | Not stated | Not stated | Not stated | Contact sales |
| Presagis Terra Vista (m: reseller pages, a 2011 brochure; official site did not resolve) | Not opened | CDB, OpenFlight, TerraPage per brochure (m); OGC lists TerraVista 22 as implementing CDB 1.0 parts (m) | Bake | Not opened | CDB, OpenFlight | Not opened | Not opened |
| BISim / OneArc TerraTools (o, onearc.com/products/terratools) | Elevation, imagery, vector GIS, 3D models; DTED, VMAP, CDB import | CDB, FBX for Unreal/Unity, OpenFlight, VBS3/4, OneSAF, OSG, SEDRIS, X-Plane and more | Bake | Page says source data may vary in CRS; no workflow described | see outputs | A Scripting Interface is listed; no detail | No prices; email for quote. BISim is now OneArc (o) |
| VBS World Server (not found) | Not verified | Not verified | Not verified | Not verified | Not verified | Not verified | Not verified |
| MAK VR-TheWorld Server (o, capabilities page) | Raster: GeoTIFF, JPEG 2000, DTED 0-5 and more; vector: Shapefile, GeoPackage, KML, GPX | WMS-C imagery and elevation; WFS features; PNG/JPEG/TIFF | Stream | Not described; ships 30 m global elevation and Sentinel-2, 4 TB pre-tiled | see inputs | Web admin upload of layers; osgEarth earth files | No price; contact sales |
| TrianGraphics Trian3DBuilder (o, trian3dbuilder.de) | "A big number of GIS formats", OSM, HERE RDF | FBX, OpenFlight, OSG, OpenDRIVE | Bake | Not described | see outputs | Add-on modules sold separately | No price; free demo, maintenance contract |
| MathWorks RoadRunner + Scene Builder (o, product page and export-to-CARLA page) | OSM, Zenrin, OpenDRIVE, Lanelet2, OpenCRG, HD maps; lidar, imagery and DEM; FBX, glTF, USD, OBJ models | OpenDRIVE 1.4-1.8; FBX, glTF, USD, OpenFlight, OSG, OBJ; CARLA export = .udatasmith + .xodr | Bake | Not described on either page | see outputs | MATLAB functions, gRPC API, Asset Library add-on | No price; trial or quote |
| NVIDIA Cesium for Omniverse (o, cesium.com page and technology blog) | 3D Tiles from Cesium ion or other servers; own content needs ion or Self-Hosted to convert | Streamed scene held in USD (Tileset and Imagery prims) | Stream | Full-scale WGS84 globe; Cesium Georeference prim per stage; Globe Anchoring schema | 3D Tiles, glTF to MDL materials, USD | Python UI layer, C++ streaming (Cesium Native); open source | Extension free, Apache 2.0 (o). ion: see Cesium row |
| NVIDIA NuRec (o, developer page) | Camera or lidar data (NCore data standard) | OpenUSD scene packaged with metadata, 3DGS rendering | Offline reconstruct, then render in Isaac Sim | Not stated | OpenUSD, 3DGS (gsplat) | gRPC API | Not stated; containers on NGC |
| NVIDIA SimReady | Not opened (403) | Not opened | n/a | n/a | n/a | n/a | n/a |
| Esri CityEngine + Vitruvio (o, esri.github.io/cityengine/vitruvio) | Rule Packages (RPK = CGA rules + assets); footprints from meshes, splines, or Esri feature services | Procedural buildings, stay parametric | Editor or run time | Not detailed; footprints come via ArcGIS Maps SDK | RPK, Datasmith metadata | C++ API and Blueprint API | Free for personal, educational, non-commercial; commercial needs a CityEngine license (o) |
| ArcGIS Maps SDK for Unreal (o overview only; v2.4.0 shown) | Not stated on the page | Not stated | Not stated | Not stated; needs ArcGIS account for Location Services (o) | Not named | C++ API, Blueprints | Not stated |
| Cesium ion + 3D Tiles (o, pricing page) | Tiling and reality modeling services (formats not on the pricing page) | 3D Tiles streamed | Stream, cloud tiling | Not on page | 3D Tiles | REST API | Community free (10 GB, non-commercial); Commercial $149/mo individual, $524/mo team; Premium $499/$874; Self-Hosted via sales |
| CARLA Digital Twin Tool (o, adv_digital_twin) | One OSM region (.osm file or Overpass URL) | Unreal map: roads with markings, procedural buildings from footprints and heights, vegetation | Bake in the editor; about 10 min per 2x2 km, save may take hours | Not described | OSM in; map asset out | Part of CARLA (open source); experimental | Free (m, license not opened) |

Notes: SimReady, Falcon docs and VBS World Server pages were not reachable or not found.

## Standards and formats

| Standard | What it fixes | Matters for |
|---|---|---|
| OGC CDB (o) | One versionable virtual model of the earth, shared by authoring tools and run-time sim clients; core 2.0 plus 1.x volumes; GeoPackage extension for vectors in 1.2 | Neither now; study as design reference |
| OGC 3D Tiles 1.1 (o) | Hierarchical streaming of large 3D data (photogrammetry, buildings, point clouds) | Export, later |
| OpenUSD (AOUSD page opened: members, spec as a goal) | Scene description and interchange; Cesium adds georeference schemas (o); no geospatial working group on the AOUSD page (o) | Export, later. SimReady rules not verified |
| CityGML / CityJSON (o) | CityJSON v2.0.2 is a JSON encoding of the CityGML 3.0 data model; OGC standard | Only if buildings become semantic; not now |
| GeoPackage (o) | Single SQLite file for vectors, tile rasters, attributes | Package vectors, now |
| COG (o) | GeoTIFF laid out for HTTP range reads; OGC standard | Package rasters, now |
| STAC (o) | JSON catalog of items, collections, assets with license and extent | Manifest field design, now |
| GeoParquet (o) | Geometry columns in Parquet; v2.0.0; OGC incubating; Overture ships in it (o) | Package vectors at scale, now or later |
| COPC (o, short) | Point clouds as LAZ 1.4 in a clustered octree | Scan slice, later |
| MAVLink (o) | Light drone messaging; XML dialects; MIT definitions, 12-byte overhead in v2 | Sim export, later |
| ROS 2 message types | NavSatFix page blocked (Anubis) | Not verified |
| ASAM OpenSCENARIO / OpenDRIVE | ASAM page only lists them (o); RoadRunner supports OpenDRIVE 1.4 to 1.8 (o) | Export, only for ground vehicles |

## Engineering practices, with sources

- Provenance and lineage: SLSA v1.0 provenance fields (o) https://slsa.dev/spec/v1.0/provenance ; W3C PROV (o, overview only: entities, activities, people) https://www.w3.org/TR/prov-overview/ . Use the SLSA shape for build lineage, PROV words if you need a graph later.
- Reproducible builds (o): https://reproducible-builds.org/docs/definition/ . Bit-identical outputs from same source, environment, instructions.
- Versioned data contract with source and license per layer: STAC Collection fields (o) https://stacspec.org/en/about/stac-spec/ . Overture publishes versioned releases (v2.0.0 current) with stable GERS ids and attribution rules for upstream sources (o) https://docs.overturemaps.org/ . This is the closest open-data analogue to your manifest.
- Versionable single store and layered content: OGC CDB (o) https://www.ogc.org/standards/cdb/ .
- Automated validation: Great Expectations GX Core is a Python data validation workflow library (o, intro page only, thin) https://docs.greatexpectations.io/docs/core/introduction/ . Your own checks already cover this; a library is optional.
- Terrain quality reports: no opened vendor page describes one. TerraTools and VR-TheWorld pages (o) do not. Treat as open ground, not as a practice others document.
- CI for content: not found in any opened page.
- Asset libraries with semantic labels: RoadRunner lists an Asset Library add-on (o) but no label scheme; SimReady (the semantic-label spec) was not opened.

## Verified by opening

duality.ai home; blackshark.ai home; onearc.com home and TerraTools page; mak.com VR-TheWorld capabilities; trian3dbuilder.de; mathworks.com RoadRunner product and export-to-CARLA pages; cesium.com pricing, Cesium for Omniverse page, and the 2024 integration blog; developer.nvidia.com NuRec; esri.github.io Vitruvio; developers.arcgis.com Unreal overview; carla.readthedocs.io adv_digital_twin; ogc.org CDB and 3D Tiles; docs.ogc.org GeoPackage (first 100k chars); stacspec.org; geoparquet.org; cogeo.org; cityjson.org; aousd.org; learn-openusd; mavlink.io; PDAL COPC writer page (one line); w3.org PROV overview; slsa.dev provenance; reproducible-builds.org; docs.overturemaps.org; GX Core intro.

## Not verified

- Presagis official pages (host did not resolve); Terra Vista facts rest on reseller and brochure search results.
- VBS World Server (BISim URL redirects to OneArc, no page found); Falcon docs and pricing; Black Shark products and formats.
- NVIDIA SimReady spec (403); any ratified OpenUSD geospatial standard; ROS 2 NavSatFix; OpenSCENARIO and OpenDRIVE specs themselves.
- Georeferencing methods of TerraTools, VR-TheWorld, Trian3DBuilder, RoadRunner, ArcGIS Maps SDK (pages silent).
- Prices for TerraTools, Terra Vista, VR-TheWorld, Trian3DBuilder, RoadRunner, Falcon, Black Shark, ArcGIS SDK. CARLA license and RoadRunner needing MATLAB come from search snippets only.
- Any public example of terrain quality reports, CI for content, or semantic label libraries.
