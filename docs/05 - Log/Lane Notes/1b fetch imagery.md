---
updated: 2026-12-29
lane: 1b
status: built and run on branch fetch-imagery, not merged
---
# Lane 1b: fetch imagery (three image service modules)

Three modules for the three ArcGIS image services, one slot each, all on the contract in [[1b fetch]]. They share one helper, `pipeline/src/site2sim/fetch/imageserver.py`: read the service's own description, work out the window on its native grid, export in chunks, stitch, check what came back.

| Slot | Module | Source |
|---|---|---|
| `imagery` | `naip_usgs` | USGS National Map NAIP image service |
| `biome` | `landfire_evt` | LANDFIRE 2024 Existing Vegetation Type, CONUS |
| `forest_type` | `usfs_bigmap` | USFS BIGMAP forest type group 2018, CONUS |

## Commands

From `pipeline/`, with `S2S_SITES_DIR` and `S2S_CACHE_DIR` set. Each was run twice.

```
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot imagery
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot biome
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot forest_type
```

## How the grid is chosen

The service never resamples for us by choice, but it will resample to anything we ask. So each export asks for the source's own grid: its projection, its pixel size, its pixel lattice, nearest neighbour. The window is snapped to whole native pixels, cut into chunks, and each reply is checked for size, number type and band count before it is stitched. The record's `extra.asked` says what was asked (projection, pixel size, interpolation, chunk count and size, the service's stated limit) and `service_resampled: true`.

- **NAIP.** The service mosaic is web mercator at 0.3 units, which is not the imagery's own grid. The catalog shows the items under this site: two quarter-quads (`m_3908236_ne_17_030_20230525` and `..._se_...`), both UTM 17N, NAD83, 0.3 m, 4 bands, acquired 2023-05-25. The module asks each item for its own info, checks that both sit on one pixel lattice (they do: 120 m apart in x = 400 pixels, 6936.9 m in y = 23123 pixels), and exports in EPSG:26917 at 0.3 m on that lattice, locked to those two items. A web mercator export would have resampled every pixel onto a grid of about 0.23 m on the ground. The UTM grid is the imagery's own, so the export can be a copy of source pixels. The lock keeps the overview levels and any later year out of the export.
- **LANDFIRE.** Native EPSG:5070 (Conus Albers), 30 m, origin at the service extent's top left corner.
- **BIGMAP.** Native EPSG:3857, 30 unit pixels. That is 30 web mercator units, about 23 m on the ground at this latitude, not 30 m.

## Measured, Hocking Hills

| | `naip_usgs` | `landfire_evt` | `usfs_bigmap` |
|---|---|---|---|
| Projection | EPSG:26917 | EPSG:5070 | EPSG:3857 |
| Pixel size | 0.3 m | 30 m | 30 units |
| Window | 8528 x 8528 | 95 x 96 | 110 x 110 |
| Type | uint8, 4 bands | int16, nodata -9999 | uint16 |
| Chunks asked | 16 of 2132 px | 1 | 1 |
| File bytes | 103,459,462 | 6,420 (+1,362 classes.json) | 3,667 (+449) |
| Seconds, run 1 and 2 | 64.0, 61.0 | 2.8, 3.0 | 2.4, 3.3 |
| File sha256, both runs | `0af2e9c9a798` | `3e3204ba27ef` | `4ed4d768065f` |
| Data sha256, both runs | `f5e8a6653c4a` | `e581f2868d81` | `4bdbf8186438` |
| Reruns match | yes | yes | yes |

NAIP year 2023 (acquired 2023-05-25), native pixel 0.3 m. Band means (red, green, blue, nir): 86.49, 106.68, 105.68, 177.24. No cell has all four bands 0. A first, earlier NAIP run, made before the last lint fixes, gave the same file hash.

### LANDFIRE classes in the window (9120 cells)

| Code | Name | Share |
|---|---|---|
| 7321 | South-Central Interior Mesophytic Forest | 44.7% |
| 7303 | Northeastern Interior Dry-Mesic Oak Forest | 23.6% |
| 9312 | Northeastern North American Temperate Forest Plantation | 11.7% |
| 7317 | Allegheny-Cumberland Dry Oak Forest and Woodland | 6.4% |
| 7299 | Developed-Roads | 5.4% |
| 7905 | Eastern Cool Temperate Urban Deciduous Forest | 2.3% |
| 7977 | Eastern Cool Temperate Pasture and Hayland | 1.8% |
| 9315 | Northern & Central Native Ruderal Forest | 1.4% |
| 9817 | Northern & Central Ruderal Meadow | 0.7% |
| 7292 | Open Water | 0.6% |
| 9224 | South-Central Interior Small Stream and Riparian Forest | 0.4% |
| 7925 | Eastern Cool Temperate Developed Deciduous Forest | 0.3% |
| 7926 | Eastern Cool Temperate Developed Evergreen Forest | 0.2% |
| 7297, 7296, 7907, 7929, 7908 | Developed medium and low intensity, urban mixed forest, developed herbaceous, urban herbaceous | 0.1% each |
| 7927, 9317, 7906, 9314 | Developed mixed forest, ruderal shrubland, urban evergreen forest, ruderal flooded and swamp forest | under 0.05% each |

22 codes. The research agent's box (a smaller one) found six of them. The window here is the full fetch window.

### BIGMAP classes in the window (12,100 cells)

| Code | Name | Share |
|---|---|---|
| 500 | Oak / hickory group | 74.4% |
| 0 | not named by the service | 17.9% |
| 100 | White / red / jack pine group | 6.5% |
| 160 | Loblolly / shortleaf pine group | 1.2% |
| 400, 700, 800 | Oak / pine, Elm / ash / cottonwood, Maple / beech / birch groups | under 0.05% each (2, 1, 1 cells) |

Value 0 is not in the service's list of codes (100 to 999). `classes.json` stores it as `null` and the record's `extra.unnamed_codes` says `[0]`. It is likely non-forest, which fits the 17.9%, but the service does not say so. Which codes may go unnamed is a number in `tuning.py`. Any other unnamed code fails the fetch.

## Where the class names come from

- **LANDFIRE.** The service has no attribute table (`hasRasterAttributeTable` false, `rasterAttributeTable` empty). Its legend has the names but no codes, in an order that is not the order of the values. So the names come from the product's own attribute table, `https://www.landfire.gov/sites/default/files/CSV/2024/LF2024_EVT.csv` (1069 rows, the same file the product metadata points to as "the CSV"), and every name used is checked against the service legend. A code missing from the table, or a name the legend does not list, fails the fetch. The table's hash is in the record.
- **BIGMAP.** The service description lists code and name pairs (34 of them). Those are used. The legend has names but no codes, and has 33 labels (no "Other western hardwoods").

## Terms: where each was read, 2026-11-27

- **NAIP.** The service description says the National Map downloads "public domain, NAIP compressed orthoimagery", and the service's copyright text is "USGS, USDA, The National Map: Orthoimagery". The USGS "Copyrights and credits" page says "USGS-authored or produced data and information are considered to be in the U.S. Public Domain" and asks for credit, for example "courtesy of the U.S. Geological Survey". `license_url` is that page. NAIP itself is made by the USDA Farm Service Agency. I did not read a USDA page on NAIP terms.
- **LANDFIRE.** landfire.gov has no terms page I could open. The disclaimer link from the research gives 404, and its Policies page only links to department policies. The official product metadata, `.../metadata/2024/CONUS/LF2024_EVT_CONUS.xml`, says "Access Constraints: None" and "Use Constraints: None", with a liability disclaimer from USGS EROS (no warranty). The citation page `landfire.gov/data/citation` gives the credit form. The USGS EROS data citation page says most EROS data are federally created and in the public domain, but does not name LANDFIRE, so the record says "no access or use constraints stated in the product metadata" and not "public domain". `license_url` is the metadata file.
- **BIGMAP.** The service's own metadata (`.../ImageServer/metadata`) says "As a work of the United States Government, these data are within the public domain of the United States" and that the Forest Service "waives copyright and related rights in the work worldwide through the CC0". `license_url` is that metadata address.

All three are registered.

## Findings that changed the build

- **The NAIP service refuses big exports.** It states a largest export of 4000 x 4000. A 2843 x 2843 request gave HTTP 500 after 25 s, with and without the lock. 2000, 2300, 2500 and 2700 worked. The cap in `tuning.py` is 2500, and the chunks are cut equal, so the window of 8528 pixels goes as 4 x 4 chunks of 2132.
- **An empty reply body** made rasterio try to open a memory file for writing. Found by a test, fixed: an empty reply is a loud failure.
- **`test_request.py`** asserted the example request's modules. It now lists the four.

## Tests

`pipeline/tests/fetch/test_imageserver.py` (descriptions from saved replies, grid snapping and window bounds worked by hand, the chunk plan, the stitch, error reply, empty body, wrong size, type and band count) and `test_imagery_modules.py` (the attribute table, the legend, the BIGMAP name list, the NAIP catalog, each module's record through the real run path against a fake service that cuts exports from a small raster, reruns, and each loud failure: no cover, window outside the extent, nodata only, blank cells, an unknown code, shifted item grids, a wrong band count). Gate: see the report. Moving the chunk offsets the wrong way turned the stitch test red, so the check can fail.

## Not verified

- That the service did not resample when asked for the item's own lattice. The record says `service_resampled: true`. The window is aligned to the lattice, so nearest neighbour should copy source pixels, but no comparison against the source JPEG 2000 was made.
- NAIP band order. The catalog says sensor type CNIR and the band means (the fourth is the highest) fit red, green, blue, nir, but no band metadata was read.
- Whether code 0 in BIGMAP is non-forest.
- LANDFIRE and BIGMAP stated accuracy beyond the lines recorded. No accuracy statement for NAIP.
- Any USDA page on NAIP terms, and any landfire.gov terms page (none found).
- The service's limit between 2700 and 2843 pixels, and whether it is by pixels, bytes or time.
- That the NAIP lock ids stay stable when the service reloads its catalog. A changed id would fail loudly, since the catalog is queried each run.
- The half-pixel question: the site frame is WGS84 and these grids are NAD83. Same lane 1c question as for elevation.

## 2026-12-29: smaller pieces from USGS, and a second source (D-074)

**Why USGS fails.** The service draws an export before it sends a byte: 27 s at 512 px, 40 to 52 s at 1066 px. The old pieces of 2132 px ran into its gateway's time limit every time (504). Even 512 px pieces timed out later the same day.

**`naip_usgs` now asks for 800 px pieces, four at once.** The tests pass. A whole live window has **not** come through: the one try got a 502 on a piece after about 4 minutes.

**`naip_mirror` is new.** It reads the original tiles from Microsoft's Planetary Computer, only the blocks under the window. A search gives the tiles, the finest pixels win, then the newest year, and years are never mixed. For the first site that is 25 May 2023 at 0.3 m, the tiles USGS serves (2025 is there too, at 0.6 m). The free key it needs is never written to the record.

**Is it the same image?** The grid is, to the exact pixel. The values are not quite: against the USGS crop in `fixtures/sites/hocking_hills_gorge` each value differs by -4 to 3, evenly and at random. By fine detail the crop carries that noise and the mirror does not (variance higher by about 11, where such noise adds 10.5). Where the noise comes from is not known. At 0.9 m cells the vegetation index moves by 0.004 on average and the green mask by 0.0001.
