---
updated: 2026-11-27
lane: 1b
status: built and proven on Hocking Hills, branch fetch-vectors, waiting for merge
---
# Lane 1b: fetch vectors

Part of [[1b fetch]], step 2. Two modules, two slots: `hydrography` (`usgs_3dhp`) and `vectors` (`overture`). Both are registered, and both are in `examples/hocking_hills.json`.

## Commands

From `pipeline/`, with the sites, cache and data folders set by environment:

```
uv add overturemaps
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot hydrography   # run 1, run 2
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot vectors       # run 1, run 2
```

## Measured

| | `usgs_3dhp` | `overture` |
|---|---|---|
| Files | `flowlines.geojson` 62,614 B, `waterbodies.geojson` 6,951 B | 7 GeoParquet files, 1,434,395 B in all (largest `land_cover` 1,039,231 B) |
| Rows in the fetch window | 28 flowlines, 3 water bodies | 83 buildings, 0 building parts, 226 segments, 44 water, 22 land use, 4 land cover, 147 infrastructure |
| Seconds, run 1 and 2 | 0.9, 0.8 | 15.0, 13.8 |
| Reruns match | yes, both files (`61eb97994a12`, `e90f08d5eff4`) | yes, all 7 files (first is `building` `38fda6d93df8`) |
| Pin | none on offer. The record keeps the service's own line, "Data refreshed September 4, 2026" | release `2026-11-18.0`, explicit, in `tuning.py` |

- **Hydrography paging:** `resultOffset` and `resultRecordCount` 2500, ordered by `OBJECTID`, until the reply stops saying `exceededTransferLimit`. Here one page per layer. Features are sorted by id and written one per line with sorted keys, so reruns give the same bytes. Zero features is a valid answer and the record counts them. All 31 features come from the NHD fallback (`workunitid` NHD), not elevation-derived lines.
- **Overture release pin:** the installed `overturemaps` 2.1.1 takes `-r/--release` on `download` and `release` in `core.record_batch_reader`. The module uses the second with an explicit id and checks it against `get_available_releases()` first. If the id is gone the module fails and writes nothing. Files are kept about 60 days, so the pin holds until about 2027-01. The schema breaks on 2026-12-16.
- **Overture type names, confirmed by running the tool:** `building`, `building_part`, `segment`, `water`, `land_use`, `land_cover`, `infrastructure` all work. The research guessed `segment` and `infrastructure` right. The tool also lists address, bathymetry, division, division_area, division_boundary, land, place and connector.
- **Stable files:** rows sorted by `id`, the dataset-wide bbox taken out of the geo metadata (as the tool's own writer does), zstd, written by pyarrow in one go.
- **No clipping and no reprojection.** Both keep lon/lat as the source gives it. An empty type still writes a file with its schema (`building_part`).

## What is mapped inside the 2016 m site square

Counted by projecting to the site frame and clipping to the square for this note only, saved files are not clipped. Lengths are in site metres.

| Layer | Count and size | Notes |
|---|---|---|
| 3DHP flowlines | 20 pieces, 8,807 m | Queer Creek 1,519 m, unnamed channel lines 6,523 m, waterbody connectors 766 m |
| 3DHP water bodies | 2 | Hocking Hills Reservoir 70,568 m2, one small unnamed lake 135 m2 |
| Overture buildings | 41, 7,206 m2 footprint | 17 cabins, 7 roofs, 1 hotel, 16 unclassed. 14 have a height. 0 have parts |
| Overture segments | 188, about 33,000 m | path 14,893 m (50), service 6,698 m (45), bridleway 3,370 m (4), secondary road 2,908 m (3), parking aisle 1,753 m (18), footway 930 m (12), sidewalk 883 m (24), steps 480 m (26), cycleway 463 m, track 462 m, residential 147 m, unknown 60 m, crosswalk 5 m |
| Overture water | 35 | 24 streams, 4 waterfalls, 2 rivers, 4 swimming pools, 1 reservoir (78,703 m2). Named: Lower Falls, Upper Falls, Devil's Bathtub, Queer Creek, Rose Lake, Broken Rock Falls, Old Man's Creek |
| Overture land use | 19 | nature reserve 2 (3.95 km2 of the park and the state forest), camp site 1 (151,554 m2), pitch 3, playground 3, grass 8, cemetery 1, pedestrian 1 |
| Overture land cover | 3 | forest 2, shrub 1 |
| Overture infrastructure | 110 | parking 18, bridge 17, waste disposal 21, drinking water 11, toilets 10, information 10, bench 5, retaining wall 4, and one each of helipad, water tower, observation tower, dam, charging station, fence, gate |

**Named places:** Hocking Hills State Park Visitor Center, State Park Office, Ranger Station, Hocking Hills Lodge & Conference Center, Naturalist Cabin, Group Camp Picnic Shelter, Pump House, Old Man's Cave Campground, Hocking Hills Archery Range, Saint John the Baptist Cemetery, Rose Lake Dam, Rose Lake Parking Area. Trails: Buckeye Trail (3,191 m), Buckeye Bypass Trail, Gorge Overlook Trail, Rose Lake Trail, Old Man's Cave to Whispering Cave Loop, Broken Rock Trail, Long Tunnel Trail, A-Frame Bridge. Roads: State Route 664 South (1,291 m), State Route 374 (1,135 m), Lodge Road (1,467 m), Culp Road.

So the site is a busy park, not empty: a lodge and cabin cluster, a campground, a lake, a gorge with streams and falls, about 33 km of paths and service roads, and car parks.

## Where the terms were read

- **3DHP:** the service page `3DHP_all/MapServer?f=pjson` on 2026-11-27. It says "All data are open and non-proprietary", asks that products derived from the data acknowledge the U.S. Geological Survey, and warns it is not for site-specific regulatory determinations. The credit line is its `copyrightText`. The USGS copyrights and credits page says USGS-authored data is in the U.S. public domain. Recorded as public domain, with that page as the license address. The service page itself names no license, so the public domain reading rests on the USGS page.
- **Overture:** `https://docs.overturemaps.org/attribution/` on 2026-11-27. Base, buildings and transportation are each ODbL. Per source: OpenStreetMap ODbL, Microsoft ML Buildings ODbL, TomTom (no license listed), ESA WorldCover CC BY 4.0. The record keeps, per file, the theme license and the count of rows by (dataset, license) from each row's own `sources`. Here every file is ODbL-1.0 except `land_cover`, which is ESA WorldCover CC-BY-4.0. The credit line is built from the datasets seen. A dataset whose credit text was not read fails the fetch loudly. ODbL is share-alike on the database, so a product that ships these rows needs a legal read before release. Not done here.
- The saved fixtures are 3DHP replies (public domain). No Overture rows are in the repo: the tests build their own.

## The new dependency

`overturemaps` 2.1.1 (MIT), all from wheels. It pulled in `pyarrow` 26.0.1 (Apache-2.0, 89 MB installed, the 27.6 MB wheel), `orjson` 3.13.0 (MPL-2.0 and Apache-2.0 or MIT), `pyfiglet` 1.0.4 (MIT, 8 MB, for a banner), `tqdm` 4.70.1 (MPL-2.0 and MIT). About 98 MB installed in all, under the 200 MB stop, no GPL. `uv.lock` is committed. The module imports `overturemaps.core` only inside two small functions, so tests and the other modules do not load it.

## Reuse check

The `overturemaps` package does the download (STAC index, S3 range reads, bbox filter), which is the best known tool. The hydrography module uses the standard library GET already in `download.py`. `geopandas` and `duckdb` were not added.

## Checks

- `python tools/gate.py` on the committed head: PASS, 125 tests, lint clean. 21 are new. Breaking the paging stop and the sort each turned 3 or 4 of them red, so they can fail.
- One existing assertion changed: `test_request.py` checked that the example request names only the elevation module, and it now names three.

## Not verified

- The 3DHP data refresh date is recorded as the service's own sentence. A rerun on another day can differ if the service refreshes.
- Reruns for Overture hold only while `2026-11-18.0` is published. Not tested against a release going away.
- Counts inside the square come from a throwaway script, not a module. Building, road and water classes were not compared with the imagery or terrain.
- Whether Overture's ODbL rows may be shipped in a product. Not a legal read.
- Overture `building_part`, `land` and `connector` for this site are empty or not fetched. `land` was not asked for.
- Paging past one page is tested with a fake service only. No real window here needed a second page.
- Offline behaviour of `overturemaps` when its STAC catalog returns 429, as the research once saw.
