---
updated: 2026-11-27
lane: 1b
status: built on branch fetch-canopy, not merged
---
# Lane 1b: fetch, canopy

Module `meta_chm_v2` (slot `canopy`, version 1): the Meta and WRI CHMv2 canopy height map as a native window, no resampling. Part of step 2 of [[1b fetch]].

## Commands

From `pipeline/`, with `S2S_SITES_DIR` and `S2S_CACHE_DIR` at the repo root's `sites/` and `cache/`:

```
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot canopy   # run 1, then run 2
uv run --locked python -m site2sim fetch ../examples/hocking_hills.json --slot elevation # hashes check
```

## What it does

- Tile maths is pure: zoom 10 web mercator tile, quadkey, and every tile a lon/lat box touches (one, two or four). Tiles are read as windows over http range requests, never downloaded whole.
- `raster.py` now keeps the source's number type and accepts a source with no nodata tag. Whole-number outputs use the horizontal predictor, floats keep the float one. Elevation output is unchanged.
- The request file `examples/hocking_hills.json` now names `canopy` as well. Its request hash changed because of that, the elevation file and data hashes did not.

## Measured

| | Value |
|---|---|
| Tile | `0320010303`, the only one the window touches |
| Projection | EPSG:3857, pixel 1.1943286 m in mercator units (about 0.92 m on the ground here) |
| Window | 2725 wide x 2736 high pixels, bounds -9189937.92, 4781820.47 .. -9186683.37, 4785088.15 |
| Type | uint8, no nodata tag, DEFLATE with horizontal predictor, tiled 512 |
| Min, max, mean | 0, 34, 18.06 m |
| Share of cells above 3 m | 90.2 % |
| Cells at 255 | 0 |
| Bytes read | 2,230,541 compressed block bytes under the window. Wire bytes not counted |
| Seconds | 4.2 (run 1), 2.9 (run 2) |
| Output | `canopy.tif`, 1,491,637 bytes |
| Hashes, both runs | file `c3d7f75cac84`, data `e0927d86126b` |
| Elevation after the change | file `89dd35cf7f8f`, data `1117bb628dd6`, unchanged |
| Gate | PASS, 104 tests, 8 skipped, lint clean |

## Where it was verified

- **Units:** whole metres. The paper (arXiv 2603.06382, html version, Data Record) says "canopy height values encoded in integer meters for each pixel". The tile itself carries no unit. The window holds 0 to 34, which fits Ohio hardwood forest.
- **Terms:** the AWS registry page for the dataset lists the licence as CC BY 4.0, links the deed, and gives the citation form used in `credit`. The Creative Commons deed page was opened and says to give credit, link the licence and say if changes were made. The DINOv3 licence covers code and weights, not these map files.
- **Tile layout:** header read from the real tile: COG, 32768 x 32768, uint8, 512 blocks, EPSG:3857, no nodata tag.

## Not verified

- The numeric no-data value. The paper says cloud-occluded pixels are encoded by "the no data value" and gives no number. This window has no 255 and no other odd value, so no hole could be seen. The module cannot tell a no-data cell from a height, so it only counts cells at 255 in the record.
- Whether 255 is a cap. The paper reads as no cap, and says tall canopy is underestimated.
- Per-pixel imagery dates. They are in `metadata/<quadkey>.geojson`, 15 MB of polygons for this tile, not cheap, so not read. The record gives the address.
- Stated accuracy. The registry page gives none.
- Bytes on the wire.
- A real two or four tile mosaic. Only tested on small made files and the tile maths.
- The ground pixel size. 0.92 m is worked from the mercator scale at 39.4 N, not measured.
