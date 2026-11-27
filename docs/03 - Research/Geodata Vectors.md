---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Vector layer fetch recipes (bbox in, files out)

> [!note] Orchestrator review, 2026-11-27
> - No corrections. Pin the Overture release id in the manifest: a breaking schema release is due 2026-12-16 and public files are kept about 60 days.


Date: 2026-11-27. Status marks: [O] = opened and read, [M] = only mentioned in a search result, [I] = my inference.
Time box used up on steps 1, 2, 6 plus partial 3, 4, 5. Gaps listed at the end.

## Summary table

| Layer | Default source | Fallback | Key needed | License | Commercial use |
|---|---|---|---|---|---|
| Buildings (footprint, height) | Overture `buildings/building` + `building_part` | OSM `building*` tags via Geofabrik or Overpass | no | ODbL (OSM-derived, plus CC BY 4.0 parts) | yes, with attribution and share-alike on the database |
| Building height gap-fill | Overture height, then `num_floors` x 3.0 m, then flat default | Microsoft height (CDLA-Permissive-2.0), GlobalBuildingAtlas (CC BY-NC, no) | no | see rows | Microsoft yes; GBA height no |
| Roads and tracks | Overture `transportation/segment` (OSM + TomTom) | OSM `highway=*` | no | ODbL | yes, attribution |
| Water | Overture `base/water` | OSM `natural=water`, `waterway=*` | no | ODbL | yes, attribution |
| Land use / land cover | Overture `base/land_use`, `land_cover` (ESA WorldCover CC BY 4.0) | OSM `landuse`, `natural` | no | ODbL / CC BY 4.0 | yes |
| Power lines, poles, towers | Overture `base/infrastructure` (subtype `power`) | OSM `power=*` (Overpass or PBF) | no | ODbL | yes |
| Fences, walls, hedges | Overture `base/infrastructure` class `fence`, `wall`, `hedge`, `barrier` | OSM `barrier=*` | no | ODbL | yes |
| Tree rows | OSM `natural=tree_row` only [I: not seen in Overture class list] | none | no | ODbL | yes |
| US tall obstacles (masts, towers) | FAA Digital Obstacle File | OSM `man_made=mast/tower` | no (page blocked my fetch, 403) | not confirmed | not confirmed |
| US transmission lines | OSM `power=line` | HIFLD archive (DataLumos, source.coop) | no | not confirmed | not confirmed |

## Recommendation

Overture first, with OSM for specific tags. One CLI covers buildings, roads, water, land, and power/fence in one release, with a pinned release id, so the build is repeatable. OSM direct is needed for: `natural=tree_row`, road `width`, `lanes`, `tunnel`, `bridge:structure`, `layer`, `maxheight`, and any tag Overture flattens away. Do the OSM part from a Geofabrik PBF (or QuackOSM), not the public Overpass server, which refused me twice (below). Licensing is the same ODbL on both, so there is no extra cost to mixing. Keep one manifest line per source.

---

## 1. Overture Maps

**Current release [O]:** `2026-11-18.0` (18 Nov 2026), schema v2.0.0. Next proposed 2026-12-16.0 (major breaking-change release, so pin the id, do not use "latest"). Public files are kept about 60 days, so older ids vanish. Source: https://docs.overturemaps.org/release-calendar/
Confirmed on S3 by listing (no data downloaded): `release/2026-11-18.0/` has themes addresses, base, buildings, divisions, places, transportation. [O]

**Theme and type paths on S3 [O, listing]:**
- `theme=buildings/type=building`, `type=building_part`
- `theme=transportation/type=segment`, `type=connector`
- `theme=base/type=` bathymetry, infrastructure, land, land_cover, land_use, water

### Route A: overturemaps CLI [O: README, docs/cli.md]
```
pip install overturemaps          # 2.1.1, uploaded 2026-11-10, requires_python >=3.11 [O PyPI json]
overturemaps download --bbox=-119.60,37.73,-119.58,37.75 -f geoparquet --type=building -o out/building.parquet
overturemaps download --bbox=... -f geoparquet --type=building_part -o out/building_part.parquet
overturemaps download --bbox=... -f geoparquet --type=segment -o out/segment.parquet
overturemaps download --bbox=... -f geoparquet --type=water -o out/water.parquet
overturemaps download --bbox=... -f geoparquet --type=infrastructure -o out/infra.parquet
overturemaps releases latest      # also: releases list, releases exists <id>
```
- bbox order is west,south,east,north [O]. Formats: geojson, geojsonseq, geoparquet.
- docs show only `building` and `place` as example types; the other `--type` names above are [I] (they match the S3 type folders). Run `overturemaps download --help` to confirm.
- No documented flag to pin a release. CLI resolves "latest" through STAC (`--stac/--no-stac`). For repeatability use route B with a fixed id, or record `overturemaps releases latest` in the manifest. [O]
- Python 3.13 on Windows: PyPI says >=3.11, no classifier list; README lists Windows binaries; `--request_timeout` is Windows/macOS only. I did not run it (no installs allowed). [O for metadata, not run]

### Route B: DuckDB on the cloud GeoParquet [O: docs, S3 path form]
```sql
INSTALL spatial; INSTALL httpfs;   -- first run only
LOAD spatial; LOAD httpfs;
SET s3_region = 'us-west-2';
COPY (
  SELECT * FROM read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*',
                             filename=true, hive_partitioning=1)
  WHERE bbox.xmin <= -119.58 AND bbox.xmax >= -119.60
    AND bbox.ymin <=   37.75 AND bbox.ymax >=   37.73
) TO 'out/building.parquet' (FORMAT PARQUET);
```
Docs example filters with `bbox.xmin BETWEEN a AND b` (point-ish). Use the overlap form above so buildings crossing the edge are kept. The `bbox` struct column is in every file. Pinned id in the path makes this the repeatable route. `pip install duckdb` is not installed on this PC (checked, not installed by me). Docs also mention a `latest.ddb` and a STAC `catalog.json` `latest` field. [O] (STAC fetch returned HTTP 429 once.)

### Columns that matter
**building** [O, schema v2.0.0]: `id, geometry (Polygon/MultiPolygon), subtype, class, has_parts, names, level, height (m, >0), num_floors, num_floors_underground, min_height, min_floor, is_underground, roof_shape, roof_height (m), roof_direction, roof_orientation, roof_material, roof_color, facade_color, facade_material, sources[]` (`sources[].dataset` tells you OSM / Microsoft / Esri / Google / USGS 3DEP, `.license`, `.confidence`). Enum values for class, subtype, roof_shape are on separate pages I did not open.
**building_part** [O]: `building_id` (parent), `height, min_height, num_floors, roof_shape, roof_height, roof_direction, roof_orientation, roof_material, roof_color`. Use when `has_parts` is true: draw parts, not the outline.
**transportation/segment** [O]: `id, geometry (LineString), subtype (road|rail|water), class, subclass, subclass_rules, road_surface[] (.value), road_flags[], width_rules[] (.value m, .between), level_rules[], speed_limits[], access_restrictions[], connectors[], names`.
- `class` (road, 17 values [O]): motorway, trunk, primary, secondary, tertiary, residential, living_street, unclassified, service, pedestrian, footway, steps, path, track, cycleway, bridleway, unknown.
- `subclass` [O]: link, sidewalk, crosswalk, parking_aisle, driveway, alley, cycle_crossing.
- `road_surface` values [O]: unknown, paved, unpaved, gravel, dirt, paving_stones, metal.
- `road_flags` values [O]: is_bridge, is_tunnel, is_link (deprecated), is_under_construction, is_abandoned, is_covered, is_indoor. So bridge and tunnel DO exist, as flags, not as a separate column. (My first page read missed this; the enum page has it.) `level_rules` gives stacking order.
- `width_rules[].value` is edge to edge in metres, carriageway includes shoulder. Fill rate not published. [O]
**base/water** [O]: `id, geometry, subtype, class, is_intermittent, is_salt, level, names, source_tags, wikidata`. subtype values [O]: canal, human_made, lake, ocean, physical, pond, reservoir, river, spring, stream, wastewater, water. Geometry mixes polygons and lines (streams).
**base/land_use** [O]: `class, subtype, surface, elevation, names, source_tags`; geometry can be Line, Point, Polygon. Class/subtype enums not opened.
**base/land_cover** [O]: `subtype, cartography`. Polygons from ESA WorldCover. Subtype enum not opened.
**base/infrastructure** [O]: `class, subtype, height, surface, level, names, source_tags, wikidata`.
- subtype (18) [O]: aerialway, airport, barrier, bridge, communication, emergency, manhole, pedestrian, pier, power, quay, recreation, tower, transit, transportation, utility, waste_management, water.
- class (200+, mapping to subtype not shown) [O]. Useful ones: `power_line, minor_line, power_pole, power_tower, pylon, utility_pole, communication_line, communication_pole, communication_tower, mobile_phone_tower, cable, catenary_mast, substation, transformer, water_tower, fence, wall, hedge, guard_rail, cable_barrier, jersey_barrier, retaining_wall, bollard, gate, street_lamp, watchtower, silo, storage_tank, bell_tower, chair_lift, gondola, zip_line, pipeline, bridge_support, viaduct`.
- Query: `WHERE subtype IN ('power','tower','utility','barrier','communication') OR class IN ('fence','wall','hedge')`. Check subtype/class pairing on a real sample before coding (not done).
- Geometry type per class (line vs point) not verified.

### License and attribution [O: https://docs.overturemaps.org/attribution/]
- Buildings: ODbL. Sources OSM, Esri Community Maps (CC BY 4.0), Microsoft ML footprints (ODbL), Google Open Buildings (CC BY 4.0), USGS 3DEP, others.
- Transportation: ODbL. Sources OSM, TomTom.
- Base: ODbL. Sources OSM, ESA WorldCover (CC BY 4.0), ETOPO1, GLOBathy (CC0, assumed).
- Divisions: ODbL. Places: mostly CDLA-Permissive-2.0 (not needed here). Addresses: per-country.
- Attribution text: "© OpenStreetMap contributors" plus the other source credits; in print: "© OpenStreetMap contributors, Overture Maps Foundation".
- Store `sources[].dataset` per feature in the manifest so credits can be built per site.

---

## 2. OpenStreetMap direct

### Overpass [O: wiki.openstreetmap.org/wiki/Overpass_API]
- Endpoint: `https://overpass-api.de/api/interpreter` (also overpass.private.coffee). Policy: under 10,000 queries/day and 1 GB/day, 10 min total processing, no parallel scripts, send a User-Agent, wait 30 s after HTTP 429/406. Default timeout 3 min [O].
- My test (Yosemite Valley, a ~1 km box, 2 tries 20 s apart): both returned HTTP 502 "at capacity", with text "This public endpoint is intended for browser-based and human-operated tools. For automated or high-volume use, run a local Overpass instance." [O, my own test, no data received]. So a build tool should not depend on it.
- Query (not proven to return data, server was down; syntax is standard Overpass QL):
```
[out:json][timeout:60];
(
  way["highway"]({s},{w},{n},{e});
  way["power"~"^(line|minor_line|cable)$"]({s},{w},{n},{e});
  node["power"~"^(pole|tower|portal)$"]({s},{w},{n},{e});
  way["barrier"~"^(fence|wall|hedge|retaining_wall)$"]({s},{w},{n},{e});
  way["natural"="tree_row"]({s},{w},{n},{e});
);
out geom tags;
```
Order is south,west,north,east (opposite of Overture CLI). Use `POST data=...`.

### Repeatable offline routes
- **Geofabrik extract + osmium/pyosmium:** PBF per region, updated daily, ODbL, free, no key, no API terms page found [O: download.geofabrik.de]. Download once, pin by file date, clip with `osmium extract -b W,S,E,N region.osm.pbf -o site.osm.pbf`, then `osmium tags-filter site.osm.pbf w/highway w/power n/power w/barrier w/natural=tree_row`. osmium CLI is not on Windows PyPI wheels as far as I know; pyosmium wheel availability for cp313 win not confirmed (PyPI fetch 404). [M/not verified]. US state extracts are large (hundreds of MB to GB): one fetch per state, then reuse.
- **QuackOSM [O: github README]:** `pip install quackosm[cli]`, Python >=3.10, Apache-2.0, output GeoParquet. `quackosm --geom-filter-bbox W,S,E,N --osm-tags-filter '{"highway": true, "power": true, "barrier": true}' --osm-extract-source geofabrik`. It downloads a Geofabrik/OSM.fr/BBBike PBF, then filters with DuckDB. Windows support not stated on README. Not run. Best fit for a Python stage.
- **osmnx:** queries Overpass under the hood, so it has the same availability problem. Fine for roads only. Not opened this session.
- **Planet snapshot:** pin by PBF filename date; Overture is already a dated snapshot of OSM, which is the easier pin.

### When OSM direct is needed
- Overture is built from OSM plus other sources and normalises tags, so extra tags are lost (`source_tags` only exists on base types). Road `lanes`, `width` (when not in `width_rules`), `tunnel`, `bridge:structure`, `layer`, `maxheight` are on OSM. `natural=tree_row` is not in the Overture infrastructure class list [O]. Overture lags OSM by weeks.

---

## 3. Building height fallbacks
Order to use: (1) Overture `height`, (2) `num_floors` x 3.0 m + roof_height if present [I: standard storey height, not a sourced value], (3) Microsoft height where covered, (4) class default (house 6 m, other 9 m) [I].
- **Overture merge rules [O]:** heights are merged between matched sources, OSM has highest priority, heights of 900 m or more are dropped. Overture's first height release (2023) added lidar heights for 6M+ US buildings from USGS 3DEP, ~34,000 km2 [M, search result about the whitepaper; PDF too big to open].
- **Share of buildings with height:** no published figure found. Release notes: 2,533,842,612 buildings, 4,486,107 parts in 2026-09/10 [O, release notes page]. The only way to know is to count `height IS NOT NULL` in your bbox. Do that on the first fetch and write it in the manifest. Not verified.
- **Microsoft Global ML Building Footprints [O: github README]:** CDLA-Permissive-2.0 (commercial ok). Some buildings have `height` (m, ML estimate from imagery); `height` is null when not measured (since 2026-11-12). Coverage GeoJSON `buildings-with-height-coverage.geojson`. Format: gzipped line-delimited GeoJSON by country and quadkey, index `dataset-links.csv`. No key. Overture already merges Microsoft footprints, so check whether height already arrives via Overture before fetching separately [I].
- **GlobalBuildingAtlas [O: github README]:** LoD1 and height data, tiles on Hugging Face and mediaTUM. Height and LoD1 are CC BY-NC 4.0, code has Commons Clause: no commercial use. Polygons-only set is ODbL. Skip if the product may be sold.
- **Google Open Buildings v3 [O]:** footprints only, no height; CC BY 4.0 or ODbL. Covers Africa, South Asia, SE Asia, Latin America, not the US. The 2.5D Temporal dataset (which has heights) page was not opened. Not verified.
- **3DEP lidar-derived height (US):** not tested. Would need a separate fetch of point clouds or a DSM minus DTM from the USGS 3DEP S3 bucket (public domain per USGS, [M]). Heavy; only worth it if Overture height is mostly empty on US sites.

---

## 4. Hazards: coverage and other US sources
- **OSM counts (taginfo, global, opened):** `power=pole` 21.2M, `power=tower` 18.7M, `power=minor_line` 1.68M, `power=line` 1.20M, `power=portal` 326k, `barrier=fence` 9.83M (9.82M ways). Source https://taginfo.openstreetmap.org/api/4/key/values?key=power
- **Power line coverage [M, search result only]:** a 2026 arXiv paper (2605.04289) compares OSM line mileage to EIA circuit-miles: 765 kV about half captured, 115 kV over-counted 2.9x, 15 to 30 percent of line ways lack a voltage tag. OpenInfraMap total about 1.1M km of lines worldwide. No published figure for minor_line (distribution) completeness or pole spacing. Treat distribution lines and poles as patchy: good in some US metros, thin in rural areas. [I]
- **Fences:** huge count but mostly urban and farm edges tagged by hand; no coverage study found. Do not rely on it for a hazard layer.
- **HIFLD transmission lines:** the public HIFLD Open portal was discontinued 2025-08-26. Archives exist at DataLumos (Data Rescue Project) and source.coop/seerai/hifld [M]. Original license terms not confirmed. Do not make this a default; OSM `power=line` is the live source.
- **FAA Digital Obstacle File:** zipped .dat of known obstacles (towers, poles, wires above a height threshold), US plus parts of the Pacific, Caribbean, Canada, Mexico, 56-day cycle, daily variant exists [M, search summary]. The FAA page returned 403 to my fetcher, so URL, fields, and terms of use are unopened. Likely public US-government data but not confirmed. Good for tall masts and towers (the main hazard at 120 m), not for wires or fences.

---

## 5. Road widths
- **Overture:** `width_rules[].value` metres, edge to edge, optional (fill rate unknown). [O]
- **OSM tags [O: Key:width wiki]:** `width` metres (carriageway kerb to kerb, excludes sidewalks; consistency not guaranteed), `est_width`, `width:lanes`, `lanes`, `shoulder:width`, `sidewalk:*:width`, `cycleway:*:width`. Taginfo: of ~110M highway combos counted, `width` appears with highway on 3.5M ways, `lanes` 20.3M, `surface` 78.8M, `bridge` 6.7M [O]. So `width` is on a few percent of roads; `lanes` is far better.
- **Default carriageway width (m)** [I, my table, not from a standard; US urban design norms are 3.0 to 3.6 m per lane]. Rule: if no width, use `lanes` x 3.4 (US) else this table:

| class | width m |
|---|---|
| motorway / trunk | 7.5 per direction, 15 total |
| primary | 10 |
| secondary | 8 |
| tertiary | 7 |
| residential / unclassified | 6 |
| living_street | 4.5 |
| service / driveway / alley | 3.5 |
| parking_aisle | 6 |
| track | 3 |
| path / bridleway | 1.5 |
| footway / sidewalk / cycleway | 2 |
| pedestrian | 6 |
| steps | 1.5 |

Mark every defaulted width in the output so it can be audited.

---

## Verified by opening
- Overture release calendar, getting-data, attribution, building, building_part, segment, base infrastructure/water/land_cover/land_use pages, and enum pages: infrastructure subtype and class, road_class, road_subclass, road_flag, road_surface, width_rule(s), water_subtype
- Overture release notes (2026-09-23), overturemaps-py README and docs/cli.md, PyPI JSON for overturemaps
- S3 listing of `release/2026-11-18.0/` (themes and types)
- OSM wiki: Overpass_API, Key:width. Taginfo: power values, barrier=fence, highway key combinations
- GitHub READMEs: QuackOSM, GlobalBuildingAtlas, Microsoft GlobalMLBuildingFootprints. Geofabrik download page. Google Open Buildings page
- My Overpass test: HTTP 502 twice (no data)

## Not verified
- Anything run: no overturemaps/DuckDB/QuackOSM execution, so Python 3.13 on Windows is metadata-only; bbox query plans and download sizes unmeasured
- `--type` names other than building, and infrastructure class-to-subtype pairing and geometry types
- Share of Overture buildings with height (no published number found)
- Overpass query output (server at capacity); osmnx page; pyosmium Windows cp313 wheel; osmium on Windows
- FAA DOF page (403), its license; HIFLD license; 3DEP route; Google 2.5D Temporal; Overture building class/roof_shape enums, land_use and land_cover enums
- arXiv power-line figures and the Overture 2023 lidar-heights whitepaper are search-result only
- Default width table and storey height are my estimates, not sourced
