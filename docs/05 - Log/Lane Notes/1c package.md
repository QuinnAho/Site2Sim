---
updated: 2026-11-27
lane: 1c
branch: package
worktree: .wt/package
status: step 1 in progress
---
# Lane 1c: process, package, validate

**The ask:** the owner picked the first site on 2026-11-27 and said to continue (D-016). The orchestrator reads that as the go for the data lanes.

**What it is for:** the site package is the contract between the data work and the engine ([[Architecture]], contract 1). This lane builds it: every layer on one site grid, exactly what the engine step reads, a manifest that says where everything came from, and a validator that fails loudly.

## Steps

1. **One layer, end to end.** Height only: raw window to the site grid, the engine's files, the manifest and its schema, the validator on a check registry, a golden fixture, injected faults. This step fixes the contract.
2. **The other layers on the grid:** canopy, imagery, biome, vectors, and slope. The generated attribution file.
3. **Derived layers:** ground masks by rules, and the tree table.
4. **Validation rungs V1 to V3** of [[Validation]] with their faults.

Steps 2 to 4 get their scope written here when they start.

## What exists

- Raw elevation for Hocking Hills in `sites/hocking_hills/raw/elevation/`: `elevation.tif` (EPSG:26917, 1 m, float32, 2559 x 2559, nodata -999999, no empty cell) and its `fetch.json` record ([[1b fetch]]).
- The fetch contract: `pipeline/src/site2sim/fetch/__init__.py` (`Record`, `Source`, `FileEntry`, `file_sha256`, `array_sha256`, `atomic_dir`) and `request.py` (`Request` with `frame`, `layout`, `site_half_m`, and `request_hash`).
- The frame maths: `frames/grid_transform.py` (pixel centres on the landscape's vertices, row 0 at the north edge), `frames/height_encoding.py` (`encoding_for_relief`, `HeightEncoding`), `frames/landscape_layout.py`, `frames/engine_coords.py`.
- Proven in Unreal on a fixture ([[x3 landscape probe]]): a 16-bit height image, north up, no flip.
- The manifest's blocks and a sketch of `site.json`: [[Architecture]], "The site package, as it should be".
- The validation report's fields and a check's four stages: [[Validation]], "The report" and "A check's life".

## Step 1 scope

1. **`process`**: `uv run python -m site2sim process <request.json>`. It reads `raw/` and writes the package beside it. In this step it makes one layer.
2. **The height layer:** the raw elevation window resampled to the site grid, `layers/height.tif`, float32 metres, cloud-optimised, no empty cell. The resampling uses GDAL through rasterio. Which datum shift it applied between the source's projection and the site frame is recorded, with the accuracy PROJ states for it.
3. **The engine's files:** `unreal/height.png` (16-bit, through `HeightEncoding`) and `unreal/build.json` with everything the engine step needs and nothing it has to work out: the layout, the scales, the landscape's location, the height encoding, north up and no flip.
4. **The manifest** `site.json`, schema version 0.1.0, with the blocks of [[Architecture]]: request, frame, layers, provenance, determinism, checks. Its JSON Schema lives in `schemas/`.
5. **`validate`**: `uv run python -m site2sim validate <site folder>`. Every check is registered in a check registry with an id, a rule in words, a severity and a stage. It writes `validation/report.json` in the format of [[Validation]], prints one PASS or FAIL line and exits 0 only on pass. The registry and the report format carry no site-specific names, so another project can use them.
6. **The checks of this step:** the manifest fits its schema. Every listed file exists with its hash. The layer's grid is exactly the site grid. Heights are finite, with no empty cell and a sane range. `height.png` decodes back to the layer within half a step. `build.json` agrees with the request. Every layer has a source, a license and a credit line. The raw records belong to this request.
7. **A golden fixture** in `fixtures/`: a 127-vertex site cut from the real Hocking Hills terrain, with its raw window and record. The gate builds its package offline and compares it with stored results by tolerance. A rerun on the same machine must be bit-identical.
8. **Injected faults,** each caught by a named check: the layer shifted by half a cell, a license blanked, one byte of a file changed, latitude and longitude swapped in the request, the height image flipped north to south. Heights in feet is listed as not caught here: that is rung V1.

## Names are an interface

The verbs `process` and `validate`, the package's folder names, and the manifest's field names. After this step they change only through a Decision Log entry, with a schema version bump.

## Acceptance checks for step 1

- `python tools/gate.py` passes on the committed branch, with no network.
- Run for real: `process examples/hocking_hills.json`, then `validate` on the result: PASS. Reported: the layer's size, min, max, the Z scale and height step chosen, the seconds, the hashes.
- Run twice: the same hashes for every output.
- Each injected fault turns `validate` red, with the check's id in the line.
- The largest difference between the height layer and the raw window, sampled at the raw window's own cell centres inside the site, is reported. Expected: centimetres, since both are 1 m grids.

## Reuse check

rasterio and GDAL do the resampling and write the cloud-optimised file. pyproj names the datum shift. `jsonschema` (MIT) checks the manifest: it is the one new dependency. pillow writes the 16-bit image.

## Known before starting

- The source grid is NAD83 and the site frame is WGS84. PROJ's default shift between them is good to about a metre. This step records what was applied. Measuring it against other layers is rung V2.
- Heights stay in the source's vertical datum, NAVD88. A geoid offset is needed only when something brings ellipsoid heights, so it is left empty with that reason.
- Bit-identical output is promised for a rerun on the same machine only. Another machine may differ in the last bits of a resampled float.

## Not in this lane step

Any other layer, masks, trees, the attribution file, the report page (1d), rungs V1 to V6, anything Unreal.

## Stop clause

Stop and report if the resampled layer differs from the raw window by more than 0.5 m anywhere on smooth ground, if the cloud-optimised writer is not in the locked GDAL, or if a hand-worked value and the code disagree and the reason is not found in 10 minutes.
