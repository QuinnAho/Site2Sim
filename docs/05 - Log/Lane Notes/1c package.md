---
updated: 2026-11-27
lane: 1c
branch: none open (the steps were on package, layers, masks and rungs)
worktree: none open
status: steps 1 to 4 merged on 2026-11-27. rung V3 waits for labelled points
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

**Corrected while building** (see the result below):

- Item 1: `process` also removes a stale `validation/`, since its report described the package being replaced. It writes `layers/`, `unreal/` and `site.json` all or nothing and never touches `raw/`.
- Item 3: `build.json` got its own JSON Schema, `schemas/build.schema.json`, beside the manifest's and the report's.
- Item 4: the manifest also carries the `classes` block from [[Architecture]], empty for now, and `request_sha256` at the top.
- Item 6: two more checks. `frame.matches_request` recomputes the frame block from the request. `height.matches_raw` measures the layer against its raw window (the acceptance number). It is stage "measured", so it reports but does not gate.
- Item 8: four more faults, so every gating check has one: the provenance block missing, an empty cell, the landscape placed on the raster corner, the Z scale off by 10%. "Shifted by half a cell" is the layer's grid origin moved half a cell with the hashes rewritten.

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

## Result, step 1

Built on branch `package`, 2026-11-27.

**Code** (under `pipeline/src/site2sim/`):

- `process/`: `site_grid.py` is the generic raw-raster-to-site-grid step: `RasterRule`, the site grid, the datum record, the warp and the COG writer. `height.py` is the height layer: one `RULE` and one line in `LAYERS`. The next raster layer is one more file like it. `tuning.py` holds the warp and COG numbers.
- `package/`: the folder and file names and the all-or-nothing write (`__init__.py`), the engine's files (`unreal.py`), the manifest (`manifest.py`) and the schema loader (`schema.py`).
- `checks/`: the generic registry with the four stages, and the report. No site names in them.
- `validate/`: the site checks (`package_checks.py`), the faults (`faults.py`), the thresholds (`tuning.py`), and the glue that writes the report.
- `schemas/` at the repo root: `site.schema.json`, `build.schema.json`, `report.schema.json`.
- `fixtures/sites/hocking_hills_gorge/`: the request, the real raw window and its record, and `expected/`. 134 KB.
- `cli.py`: the verbs `process <request.json>` and `validate <site folder>`.

**How the resampling works.** It uses GDAL's warp through rasterio, bilinear, one thread, and the exact transformer (tolerance 0). GDAL's default 0.125-pixel approximation moved heights by up to 18 mm. The PROJ operation is chosen once with pyproj, passed to GDAL as `COORDINATE_OPERATION`, and written to the manifest. What the manifest says was applied is what GDAL applied.

**Datum.** PROJ applies `NAD83 to WGS 84 (1)` (EPSG:1188), a zero shift with a stated accuracy of 4 m. It passes over 14 better grid-based operations because PROJ's network is off and their grids are not installed. All of this is in the layer's `datum_operation` block.

**Commands** (from `pipeline/`):

```
uv run python -m site2sim process ../examples/hocking_hills.json      # run 1, then run 2
uv run python -m site2sim validate <sites>/hocking_hills               # after each
```

**The real run was not on the shared `sites/` folder.** On the shared folder `process` refused with `FAIL process: raw/elevation was fetched for another request (39b04792b7b2, this one is cff3ae1153ae)`. The canopy builder re-fetched elevation at 12:50 with a request naming `{elevation, canopy}`. The file is byte-identical (`89dd35cf7f8f`), but `request_sha256` covers the whole module map. The seven raw records on disk now carry four different request hashes, so no single request owns them all. `raw/` was not touched. Instead, elevation was fetched again into a scratch sites folder with the example request (same tile, same file hash `89dd35cf7f8f`), and `process` and `validate` ran there. Every layer after this one will hit the same refusal, so the fetch contract needs a per-slot hash (the geometry plus that slot's module). That is a call for the fetch lane.

| Measured, Hocking Hills | Value |
|---|---|
| Height layer | 2017 x 2017, float32, 1 m, 10,774,559 bytes COG (deflate, float predictor, 512 blocks, overviews 2 and 4) |
| Min, max | 218.70 m, 326.06 m (relief 107.36 m) |
| Z scale, step | 25, so one step is 0.1953125 cm (1.953 mm). z0 272.382 m. Range 208.38 to 336.38 m |
| Location | (-100800, -100800, 27238.17) cm, on vertex 0, the north-west corner |
| Layer against raw, at the raw cells' own centres inside the site (4,062,749 cells) | max 0.152 m on smooth ground (2,125,749 cells whose 3 x 3 neighbourhood is under 15 degrees), RMS 0.038 m, 99th percentile 0.117 m, max 5.19 m on the cliffs |
| Height image round trip | 0.5 steps at worst, 0 clamped |
| Seconds | process 3.6 (run 1), 3.0 (run 2). validate 4.9 and 4.5 |
| Hashes, both runs | `height.tif dd5a3ea2ddd1`, `height.png 59335ddc77ae`, `build.json 70097a7f84a0`, `site.json aa05f10d199d` |

The smooth-ground maximum is 15 cm, not the few centimetres expected. It is under the 0.5 m stop clause. The difference is two bilinear interpolations stacked on curved ground: the layer interpolates the raw grid, and the check interpolates the layer again. A plane gives 0 (a test proves it), so it is not a half-cell slip. On the gorge fixture the same number is 4.8 cm.

**Golden fixture.** `hocking_hills_gorge`: centre 39.42392, -82.54772 (665 m west and 675 m south of the example's centre), radius 63, 127 vertices (1 x 2 x 63), margin 16 m. Relief 75.02 m, slopes up to 83 degrees. It was fetched for real twice with the same hashes (`ba3032f2e603`, 60,743 bytes). Its package has Z scale 20, a step of 1.5625 mm, and a location of (-6300, -6300) cm. The root `.gitignore` ignores every `sites/` folder, so the fixture was added with `git add -f` (noted in its README). An `!fixtures/sites/` line in the root `.gitignore` would fix that for good.

| Acceptance check | Verdict |
|---|---|
| `python tools/gate.py` on the committed branch, no network in tests | `PASS gate all - 153 tests, lint clean` |
| Real run: process then validate | `PASS validate hocking_hills - 10 checks, 10 passed (4.9s)` (scratch sites folder, see above) |
| Run twice, same hashes | PASS: all four outputs identical. In the gate, three builds of the gorge (fresh, rerun in place, fresh again) are identical |
| Golden fixture against stored results, offline | PASS: height diff 0.0 m (tolerance 1 mm), image 0 steps (tolerance 1), JSON fields equal |
| Each injected fault turns validate red with the check's id in the line | PASS, 9 of 9 on the gorge in the gate. By hand on a copy of the real package: `height_image_flipped` gives `FAIL validate hocking_hills - failed: unreal.height_roundtrip`, and `lat_lon_swapped` gives `FAIL validate hocking_hills - failed: frame.matches_request, layer.grid, unreal.build_matches, raw.belongs_to_request` |
| Only checks a fault names are proven or gating | PASS. True FAIL seen: marking `height.matches_raw` gating turned the test red with `no fault proves ['height.matches_raw']` |

| Fault | Stands for | Caught by |
|---|---|---|
| `half_cell_shift` | pixel centre taken for pixel corner | `layer.grid` |
| `license_blanked` | terms not carried over | `layers.attribution` |
| `one_byte_changed` | a file changed after it was listed | `files.hashes` |
| `lat_lon_swapped` | axis order | `raw.belongs_to_request`, `frame.matches_request` |
| `height_image_flipped` | a north-south flip | `unreal.height_roundtrip` |
| `manifest_block_missing` | a writer that forgot a block | `manifest.schema` |
| `empty_cell` | a hole in the layer | `height.values` |
| `location_at_corner` | the actor on the raster corner, not vertex 0 | `unreal.build_matches` |
| `z_scale_off_10pct` | a wrong height encoding | `unreal.height_roundtrip`, `unreal.build_matches` |
| heights in feet | | not caught here, rung V1 |

**The contract, version 0.1.0.** The folders are `raw/` (fetch's), `layers/`, `unreal/` and `validation/`, plus `site.json`.

| File | Top-level fields |
|---|---|
| `site.json` | `schema_version`, `site_id`, `request_sha256`, `request` (the request's canonical form), `frame` (`crs`, `origin`, `vertical_datum`, `geoid_offset_m`, `geoid_offset_reason`, `pitch_m`, `landscape`, `grid`), `layers[]`, `classes[]`, `provenance` (`inputs`, `parameters`, `tools`, `outputs`), `determinism` (`scope`, `bit_identical`, `not_identical`, `across_machines`), `checks` |
| a layer in `layers[]` | `id`, `file`, `sha256`, `data_sha256`, `module`, `module_version`, `dtype`, `units`, `resampling`, `empty_cells`, `stats`, `datum_operation`, `raw` (`slot`, `module`, `module_version`, `file`, `record`), `source` (copied from the raw record) |
| `unreal/build.json` | `schema_version`, `site_id`, `request_sha256`, `engine_axes`, `landscape` (`components`, `sections`, `quads_per_section`, `vertices`), `scale_cm` (`x`, `y`, `z`), `location_cm` (`x`, `y`, `z`), `rotation_deg`, `heightmap` (`file`, `sha256`, `width`, `height`, `bit_depth`, `row0`, `col0`, `flip_x`, `flip_y`), `height_encoding` (`z0_m`, `scale_z`, `mid_value`, `steps_per_scale`, `step_cm`, `min_m`, `max_m`, `formula`), `vertical_datum` |
| `validation/report.json` | `schema_version`, `header` (`run_id`, `date`, `commit`, `subject`, `data_versions`, `tool_versions`), `checks[]` (`id`, `rule`, `severity`, `stage`, `measured`, `threshold`, `unit`, `passed`, `where`, `evidence`, `seconds`), `summary` (`verdict`, `line`, `counts`, `gating_failed`, `other_failed`, `duration_s`, `changed_since_last`, `not_verified`) |

**Not verified**

- The real run on the shared `sites/hocking_hills/` folder. It ran on a scratch copy fetched with the example request, for the reason above.
- The golden comparison on another machine. Only this machine has run it, so the 1 mm and 1 step tolerances are untested across machines until CI runs the gate.
- How the engine reads `build.json` and `height.png`. No Unreal code yet. The location on vertex 0 and the Z rule come from the x3 probe and the frame maths, not from an import of this package.
- The datum shift's real size here. PROJ applied a zero shift stated at 4 m. Measuring it is rung V2.
- The PROJ grid shifts that were passed over. Their files are not installed and the network is off, by design.
- The overview levels inside the COG. They were written, but nothing reads them yet.

## Result, the record's hash

The raw record now holds `site_sha256` (site id, centre, radius, pitch and fetch margin, nothing else) and `schema: 1`, in place of `request_sha256`. `process` and the check `raw.belongs_to_request` refuse a record only when its site hash differs or its module is not the one the request names for that slot. The manifest keeps `request_sha256` for the whole request. The golden fixture's record was fetched again for real (the GeoTIFF came back byte-identical, `ba3032f2e603`) and `expected/` was regenerated, since `site.json` embeds the record's hash. A test holds the case that started this: a record from a one-slot request is accepted by a seven-slot request, and refused on another margin or another module.

Real run on the shared folder, after fetching all seven slots again (the seven windows keep the same file and data hashes as before):

- `ok   process: hocking_hills, 3.5 s`
- `PASS validate hocking_hills - 10 checks, 10 passed (5.4s)`
- `fetch`: `ok` for all seven slots, exit 0.

The shared folder now passes `process` and `validate`.

## Step 2 scope: the other layers on the site grid

Written by the orchestrator on 2026-11-27, after step 1 and the fetch lane's step 2 were merged. All seven raw windows are on disk for Hocking Hills, each with a record that holds the site's hash.

1. **Canopy:** `layers/canopy.tif`, float32 metres on the site grid, bilinear, from the canopy window (whole metres, web mercator, about 0.95 m on the ground here).
2. **Imagery:** `layers/imagery.tif`, 4 bands (red, green, blue, near infrared), uint8, on the 1 m site grid. The source is 0.3 m, so the cells are averaged, not picked.
3. **Biome and forest type:** `layers/biome.tif` and `layers/forest_type.tif`, the 30 m class codes on the site grid by nearest neighbour, each with its table of code and name beside it.
4. **Slope:** `layers/slope.tif`, degrees, from the height layer on the site grid. It is the first derived layer: a module that reads layers, not a raw window.
5. **Vectors:** every fetched vector file clipped to the site square and written in the site frame's metres under `layers/vectors/`, as GeoParquet with the projection in its metadata. No merging of sources and no choice between them yet.
6. **The attribution file:** `ATTRIBUTION.md`, generated from the layers' own source blocks: every source, its license and its credit line. Never written by hand.
7. **The manifest** lists every layer. A vector layer has no number type or resampling, so the schema grows by optional fields and goes to 0.2.0. Nothing is renamed.
8. **Checks:** every raster on the site grid, values in a sane range per layer (canopy 0 to 100 m, slope 0 to 90 degrees, imagery not blank and 4 bands, class codes only from their table), every vector inside the square with valid geometry, the attribution file naming every layer's source. Each new gating check gets a fault.
9. **One measured check, the start of rung V2:** the shift, in metres east and north, that lines the canopy layer up best with the vegetation index from the imagery. The canopy comes from a WGS84 grid and the imagery from a NAD83 grid, and the datum step between them is a zero shift stated at 4 m, so this is the first real measure of how well the layers register. It reports a number and cannot fail the build yet.
10. **The golden fixture** gains the raw canopy, imagery, biome, forest type and hydrography windows of the gorge square, fetched for real. No Overture rows go in git: their license is share-alike, so tests make their own small files. The fixture stays under 1.2 MB.
11. **One small repair:** the manifest hashes the lock file as its bytes, which differ with a checkout's line endings. Hash it with line endings normalised, so the same lock gives the same manifest everywhere.

**Acceptance checks:** the gate passes with no network. On the real site, `process` then `validate` pass, and a rerun gives the same hashes. Reported for each layer: size, number type, min, max and mean, seconds. Reported for the vectors: features kept per file inside the square. Reported for the registration check: the shift and how sharp the best match is. Each new fault turns its check red.

**Not in step 2:** ground masks, the tree table, wetness, the report page, rungs V1 and V3, anything Unreal, a finer imagery grid.

**Stop clause:** stop and report if the registration shift comes out over 3 m, since every layer after this would inherit it, if averaging the imagery needs more than 8 GB of memory, or if a hand-worked value and the code disagree and the reason is not found in 10 minutes.

**Corrected while building** (see the result below):

- Item 3: the code tables sit beside their layers as `layers/biome.classes.json` and `layers/forest_type.classes.json`, the source's own table rewritten in the package's JSON form. The manifest's `classes` block stays empty: it is for the ground classes of step 3.
- Item 5: the vectors are one file per raw file, so the hydrography gives `flowlines` and `waterbodies` and Overture its seven types. Overture's `bbox` column is recomputed in the site frame, since the raw one is in lon/lat.
- Item 7: vectors go in their own optional `vectors[]` block, not in `layers[]`. A 0.1.0 reader expects every entry of `layers[]` to be a raster with a number type, so putting vectors there would break it. Slope stays in `layers[]` with `resampling: "none"` and the height layer's `raw`, `datum_operation` and `source`, plus two new optional fields, `derived_from` and `method`. Also new and optional: `attribution` at the top, and `bands` and `classes` on a layer. Layer `stats` gained `mean`, and `bands` for the imagery.
- Item 8: one check per rule, so seven new checks. "Every raster on the site grid" was already `layer.grid`, which loops over all layers; a new fault proves it on canopy.
- Item 11 was already in place: `lock_sha256` hashes the lock with `\r\n` turned into `\n`, and a test holds it since step 1. Nothing changed.

## Result, step 2

Built on branch `layers`, 2026-11-27.

**Code** (under `pipeline/src/site2sim/`):

- `process/site_grid.py`: the warp now takes several bands and integer layers. Each band is warped straight from the file (`rasterio.band`), so GDAL reads the source in chunks under a 256 MB working limit. Integer layers are warped in float32 with NaN for "no value", then rounded back. The writer names the bands and never marks the fourth one as alpha (the raw NAIP file does). `DerivedRule` is the rule for a layer made from layers.
- One file per layer: `canopy.py`, `imagery.py`, `biome.py`, `forest_type.py`, `slope.py` (Horn's 3 x 3 rule, the one gdaldem uses, with the edge extended by odd reflection, so a plane reads its true slope at the edge too). `vector_grid.py` is the generic vector step. `hydrography.py` and `overture.py` are one `VectorRule` each.
- `process/__init__.py`: a raster layer is built when the request names its slot, a derived layer when its inputs exist. Height is the one layer a package cannot be without.
- `package/attribution.py` writes `ATTRIBUTION.md` from the layers' source blocks, one section per distinct source.
- `validate/layer_checks.py`: the seven new checks. `validate/registration.py`: the pure shift search.

**Height layer:** byte-identical, `dd5a3ea2ddd1` on the real site, and the gorge's `expected/layers/height.tif` did not change.

**Commands** (from `pipeline/`, the shared `sites/` folder):

```
uv run python -m site2sim process ../examples/hocking_hills.json     # run 1, then run 2
uv run python -m site2sim validate <sites>/hocking_hills              # after each
```

- `ok   process: hocking_hills, 28.3 s` (run 1), 30.2 s (run 2). Peak working set 606 MB, peak commit 802 MB. Most of the time is the imagery average.
- `PASS validate hocking_hills - 17 checks, 16 passed, not gating: registration.canopy_ndvi (16.9s)`, and 13.3 s on run 2.
- Run twice: all 21 outputs have the same hashes.

| Layer | Size, type | Min | Max | Mean | File | Resampling, datum step |
|---|---|---|---|---|---|---|
| height | 2017 x 2017 float32 | 218.70 m | 326.06 m | 285.33 m | 10.8 MB, `dd5a3ea2ddd1` | bilinear, NAD83 to WGS 84 (1), 4 m |
| canopy | 2017 x 2017 float32 | 0.00 m | 33.00 m | 18.13 m | 12.6 MB, `77d6813471a4` | bilinear, none (WGS 84 already) |
| imagery | 2017 x 2017 x 4 uint8 | 46 | 254 | 118.59 (red 86.2, green 106.4, blue 105.6, nir 176.1) | 13.5 MB, `0bbd2161e135` | average, NAD83 to WGS 84 (1), 4 m |
| biome | 2017 x 2017 int16 | 7292 | 9817 | 18 of 22 codes used | 173 KB, `7b4b0f11265c` | nearest, NAD83 to WGS 84 (1), 4 m |
| forest_type | 2017 x 2017 uint16 | 0 | 800 | 7 of 7 codes used | 70 KB, `c7100e2556f0` | nearest, none (WGS 84 already) |
| slope | 2017 x 2017 float32 | 0.00 deg | 86.14 deg | 13.70 deg | 16.2 MB, `4bc2503e7e3d` | none, from height |

Vectors, features kept inside the square of the raw ones: flowlines 20 of 28, waterbodies 2 of 3, building 41 of 83, building_part 0 of 0, segment 188 of 226, water 35 of 44, land_use 19 of 22, land_cover 3 of 4, infrastructure 110 of 147. 418 features in all.

**Registration, canopy against the imagery's vegetation index:** the canopy sits **0.54 m east and 2.02 m south** of the imagery (2.09 cells). The peak r is 0.629 against 0.625 unshifted, and the sharpness (peak-to-sidelobe ratio) is 1.75, so the best match is broad and weak. Box high-pass filters of 9, 15 and 31 cells all put the peak 2 cells south too, with 0 to 1.6 m east. The search runs 5 m each way, and the peak is not on its edge.

What it means for the datum question: it is under the 3 m stop clause, but over the 1.5-cell starting threshold of rung V2, so the check reports a fail that does not gate. It cannot separate the datum step from the sources' own placement. The imagery went through PROJ's zero NAD83 to WGS 84 shift (stated at 4 m). The canopy was already WGS 84, but it is a model made from satellite imagery of about 2016, whose own placement error is not stated. So 2 m is a measured offset between two sources, not a datum error. Telling them apart needs the grid-based NAD83 shift (its files are not installed) or a third layer. Streams against the terrain's low lines is the next measure of rung V2.

**New checks** (all gating except the last) and the faults that turn them red, all in the gate on the gorge package plus a synthetic Overture slot:

| Check | Fault | Stands for |
|---|---|---|
| `canopy.values` | `canopy_in_cm` | canopy heights in centimetres |
| `slope.values` (range, and recomputed from height within 0.001 deg) | `slope_in_percent` | percent rise taken for degrees |
| `imagery.values` | `imagery_blank` | a black fill where the image should be |
| `classes.codes` | `class_code_unknown` | a code the source's table does not have |
| `vectors.geometry` | `vector_outside_square`, `vector_invalid` | a missing clip or frame mix-up, a self-crossing polygon |
| `attribution.file` | `attribution_source_dropped` | a source left out of `ATTRIBUTION.md` |
| `layer.grid` (step 1) | `canopy_half_cell_shift` | the grid slip on a layer that is not height |
| `registration.canopy_ndvi` | none, it is "measured" | |

Known and not caught, listed in `NOT_CAUGHT`: a layer's data moved 3 cells on a correct grid (the registration check measures it but does not gate), and vectors left in lon/lat (numbers like -82.5, 39.4 fall inside a 1 km square in metres).

**Schema:** `site.json` is at 0.2.0. Only optional fields were added: `vectors[]`, `attribution`, and `bands`, `classes`, `derived_from` and `method` on a layer. A test holds that a 0.1.0 manifest still fits. Nothing was renamed.

**Golden fixture:** the gorge's canopy, imagery, biome, forest type and hydrography windows were fetched for real (imagery 450 KB). The square holds no hydrography feature (Queer Creek's one flowline reaches the fetch window but not the square), so the vector faults and tests use small synthetic GeoParquet files built in the tests. The fixture is 820 KB. `expected/` was regenerated on purpose. Gate: `PASS gate all (20.2s) - 238 tests, lint clean`.

**Not verified**

- The golden comparison of the new layers on another machine. The imagery tolerance (1 step) and the float tolerance (1 mm, used for slope degrees too) are guesses until CI runs it.
- Whether the 2 m canopy offset is the datum, the canopy model's own placement, or both.
- How any reader other than pyarrow and this code reads the GeoParquet files (QGIS, GDAL's own driver, the engine). The files follow GeoParquet 1.1 with the site frame as PROJJSON, but no other reader opened them.
- Each new fault was turned red in the gate only. None was injected by hand into the real package.
- The `build.json` hash on the real site, `127759be2bd1`, was not compared with main's run. Its inputs (the request and `height.png`) did not change, and `height.png` is byte-identical (`59335ddc77ae`).

## Step 3 scope: ground masks by rules, and the tree table

Written by the orchestrator on 2026-11-27, after step 2 was merged. On the site grid there are now height, slope, canopy, 4-band imagery, the two class maps and nine clipped vector files.

**The ground surfaces, a first cut.** Seven, so one landscape paint layer is left spare. They are a starting table for a temperate forest park, meant to be changed by looking at the result:

| Id | Name | Where the rules put it first |
|---|---|---|
| 1 | `forest_floor` | under tree canopy |
| 2 | `grass` | green and open: a high vegetation index with low canopy |
| 3 | `bare_soil` | open, not green, not paved, on gentle ground |
| 4 | `rock` | very steep ground, such as the gorge walls, whatever grows above it |
| 5 | `gravel` | mapped tracks, paths and service roads |
| 6 | `asphalt` | mapped paved roads and car parks |
| 7 | `water_bed` | ground under water: flat terrain that the imagery and the mapped water agree is water |

1. **The rules** are pure functions from the layers to one score per surface and cell, then to weights. Each cell's weights sum to exactly 255. Edges are soft over a cell or two, not stair-stepped. Every threshold is tuning data. Research and starting values: [[Land Cover Mapping]], section 1, read and not measured.
2. **Vectors help, the terrain decides.** A mapped road or track becomes a ribbon of its class with a width from its kind. The mapped water outlines are coarse here, so water is flat terrain confirmed by the imagery or the mapped water, not the outline itself.
3. **Outputs:** `layers/surface_<name>.tif` for each surface, one `layers/surface_class.tif` with the strongest surface per cell for looking at, and `unreal/layer_<name>.png` for the engine, 8-bit, north up, the height image's size. `build.json` lists the paint layers in order. The manifest's `classes` block holds the table: id, name and a colour.
4. **The tree table:** two kinds of tree, kept apart by an `origin` column. **Detected** trees are tree tops as local maxima of the smoothed canopy layer, with a height and a crown radius. **Filled** trees are added inside canopy until the stand reaches a target number of canopy trees per hectare, set per forest type group with one default (130 to start, a general forestry figure from the orchestrator, not from an opened source). They are placed by a seeded rule with a minimum spacing from every other tree, never on a ribbon, a building or water, at the canopy's height lowered by a small seeded amount and never raised. Every tree gets a species group drawn from the forest type and biome maps with the request's seed. The same seed gives the same table, and another seed leaves the detected trees where they are and changes the filled trees and the species. `layers/trees.parquet` in site metres, and `unreal/trees.csv` in engine units with the ground height under each tree and the `origin` column. The search window grows with tree height, and every rule is tuning data. scipy is the one new dependency, BSD, on the take list of [[Third Party]]. Smaller trees and the understory are not in this table: they are the engine's scatter step later.
5. **The manifest and schemas** grow by optional fields: 0.3.0. `build.json` gains its paint layers and the tree file, so its own version goes up too. Nothing is renamed.
6. **Checks, each gating one with a fault:** every cell's weights sum to 255. No surface is empty everywhere unless its rule says it may be. The engine's layer images equal the layers. Trees stand inside the square, on cells with canopy, with heights that match the canopy layer under them, and no two closer than the smallest spacing. The tree count is the same on a rerun with the same seed and differs with another seed only in species, not in place.
7. **Measured, not gating:** the share of the site per surface, trees per hectare of canopy, and the height distribution of trees against the canopy layer's. These go in the report for a person to judge. There are no labelled points yet, so nothing here can call the masks right (rung V3).
8. **The golden fixture** grows with the new outputs, regenerated on purpose.

**Acceptance checks:** the gate passes with no network. On the real site `process` then `validate` pass and a rerun gives the same hashes. Reported: the share per surface, the tree count and density, the tallest tree against the canopy maximum, the seconds for masks and for trees, and peak memory.

**Not in step 3:** a trained model, wetness, lidar points, placing anything in the engine, the materials, rung V3's labelled points, a choice of tree assets.

**Stop clause:** stop and report if forest floor comes out under 50% or over 98% of a site that is plainly forest with roads and a lake, if the total of detected and filled trees is under 20,000 or over 400,000, or if the detected trees are under 5,000, or if a hand-worked value and the code disagree and the reason is not found in 10 minutes.

**Corrected while building** (see the result below):

- Item 4 and the stop clause: the first cut asked for detected tops only, at 20,000 or more. The research recipe found 15,963 on the real site (43 per hectare of canopy) and the build stopped there. The canopy map is a smooth model with whole-metre values, so 34% of canopy cells sit on flats and neighbouring crowns merge. Squeezing more tops out of it (no smoothing gave 35,479) would make tops from noise. The orchestrator chose to keep the recipe as written and add filled trees to a target density, marked as placed, not found. The clause now counts both kinds, with a floor of 5,000 on the detected ones.
- Item 6: the checks as built are nine gating ones and two measured ones, listed in the result. "The tree count is the same on a rerun with the same seed" is one check that rebuilds the table from the package and compares it.

## Result, step 3

Built on branch `masks`, 2026-11-27.

**Code** (under `pipeline/src/site2sim/`), one rule per file:

- `process/ground_rules.py`: rule set 1, pure. A score per surface and cell, then a priority stack, so the weights of a cell always sum to 1. `process/weights.py` turns them into 8-bit weights that sum to exactly 255 (largest remainder). `process/ribbons.py` turns the vectors into ribbons, car parks, mapped-water distance and a building mask. `process/ground.py` is the glue. The numbers are in `process/ground_tuning.py`.
- `process/tree_tops.py` (detected), `process/tree_fill.py` (filled), `process/species.py` (the seeded species draw), `process/trees.py` (the glue and the files). The numbers are in `process/tree_tuning.py`.
- `validate/ground_checks.py` and `validate/tree_checks.py`, eleven faults added to `validate/faults.py`. The engine's files are in `package/unreal.py` (8-bit paint images and the optional build blocks), and the manifest blocks are in `package/manifest.py`.

**Commands** (from `pipeline/`, the shared `sites/` folder):

```
uv run python -m site2sim process ../examples/hocking_hills.json     # run 1, then run 2
uv run python -m site2sim validate <sites>/hocking_hills              # after each
```

- `ok   process: hocking_hills, 34.9 s` (run 1), 33.9 s (run 2). Masks 4.5 and 4.6 s, trees 1.6 and 2.3 s. Peak working set 629 MB, peak commit 1059 MB.
- `PASS validate hocking_hills - 28 checks, 27 passed, not gating: registration.canopy_ndvi (16.5s)`, and 16.4 s on run 2. Validate peaks at 955 MB working set, since `trees.seeded` rebuilds the table twice.
- Run twice: all 38 outputs have the same hashes. Among them `layers/trees.parquet 4455c79eeafb`, `unreal/trees.csv 4c538c5699a3`, `layers/surface_class.tif dc3007b05487`, `unreal/build.json 244404bbdce0`, `site.json 00aa23d038b3`. `height.png` is unchanged (`59335ddc77ae`).

**Share of the site per surface:** forest floor 87.8%, grass 4.7%, bare soil 1.5%, rock 1.5%, gravel 1.0%, asphalt 1.8%, water bed 1.8%. Forest floor is inside the stop clause's 50 to 98%.

**Trees:** 47,870 in all: 15,963 detected and 31,907 filled, on 368.2 ha of canopy. That is 43.4 detected per hectare and 130.0 in all, so detected trees are 33% of the stand. Heights p10, p50 and p90 are 19.0, 23.0 and 26.0 m for detected trees, 13.0, 18.8 and 22.6 m for filled trees, and 14.7, 21.0 and 24.8 m for the canopy cells of 3 m or more. Filled trees run lower because they are lowered by up to 15% and land in lower canopy between the tops. The tallest tree is 32.91 m and the canopy maximum is 33.00 m: the top of the highest crown is the cell nearest the middle of its smoothed flat, which is 9 cm below the single highest cell. The closest pair is 2.24 m apart (the floor is 2 m). The total is inside the new stop clause (20,000 to 400,000), and so is the detected count (5,000 or more).

**The rules** (every number is in the tuning files):

| Rule | What it does | Numbers |
|---|---|---|
| Priority stack | Asphalt takes its score of the cell first, then gravel, water bed and rock take theirs of what is left. Forest floor takes the canopy share of the rest, and grass and bare soil split the remainder by greenness. | |
| Asphalt | Ribbons of mapped roads whose surface tag says paved (or whose class is a paved class when there is no tag), plus car park polygons. | Full width per class: secondary 7, tertiary 6.5, residential 5.5, service 4, track 3, cycleway and bridleway 2, path, footway and steps 1.5, others 3 m. Edge fade 1 m. Bridge, tunnel and off-ground spans are dropped. |
| Gravel | Ribbons of the other mapped roads, tracks and paths. | Same widths. |
| Water bed | Flat, open ground that the imagery (green against near infrared) or the mapped water polygons (within 15 m) confirm. | Flat 1 at 0.2 deg to 0 at 1 deg. Open 1 at 0.5 m of canopy to 0 at 1.5 m. Water index ramp 0.03 to 0.08. |
| Rock | Very steep ground, whatever grows above it. | Slope ramp 40 to 55 deg. |
| Forest floor | Canopy share of what is left. | Canopy ramp 2 to 4 m, Gaussian blur of 1 cell. |
| Grass and bare soil | Green against grey for the open rest. | Vegetation index ramp 0.05 to 0.18, Gaussian blur of 1 cell. |
| Detected trees | Local maxima of the canopy after a Gaussian blur, each the highest in a window whose radius grows with height. Each flat is collapsed to the cell nearest its middle, and pairs under 2 m are thinned. | Blur sigma 1 cell. Window radius 0.1 x height, 2 to 5 m. Trees 3 m or taller. |
| Filled trees | Candidate canopy cells in seeded random order, each taken only if no tree stands within 4 m. Off ribbons, water and buildings, up to the target per forest group. Moved up to 0.49 m off the cell centre (clipped to the square), at the canopy's height lowered by up to 15%. | 130 per hectare for every group. Spacing 4 m. |
| Crowns | 0.2 x height, capped at 0.6 x the distance to the nearest tree. Detected crowns see only detected trees, so the seed never changes them. | 1 to 8 m. |
| Species | A seeded draw from the forest type group's mix, in parts per thousand. Where the forest type map names no group, the biome's group is used, then oak and hickory. | The mixes are set by hand from the group names, not from a source. |

**New checks and the faults that turn them red** (all in the gate on the gorge with its synthetic Overture slot, true PASS and true FAIL both seen):

| Check | Stage | Fault | Stands for |
|---|---|---|---|
| `ground.weights_sum` | gating | `weights_off_by_one` | a cell that sums to 256 |
| `ground.surfaces_present` (and the class layer is the strongest surface, the shares are the layers') | gating | `forest_floor_emptied` | a rule that never fires |
| `unreal.paint_layers` | gating | `paint_layer_flipped` | a paint image flipped north to south |
| `trees.placement` (origin, inside the square, on canopy, 2 m spacing, count) | gating | `tree_outside_square`, `trees_duplicated`, `tree_origin_blanked` | a tree off the site, a row written twice, the origin lost |
| `trees.heights` | gating | `tree_height_doubled` | heights not from the canopy |
| `trees.filled_clear` | gating | `filled_trees_on_road` | filled trees on a road or the lake |
| `trees.density` | gating | `filled_trees_dropped` | a fill that never ran |
| `unreal.trees_csv` | gating | `trees_csv_north_as_y` | a forest mirrored north to south |
| `trees.seeded` (rebuilds the table, then checks that seed + 1 moves only the fill and the species) | gating | `tree_species_reshuffled` | species not drawn from the seed |
| `ground.shares` | measured | | |
| `trees.stand` | measured | | |

**Schema:** `site.json` is at 0.3.0 and `build.json` at 0.2.0, by optional fields only. `site.json` gains the `ground` block (module, method, inputs, parameters, surfaces with files, hashes and shares, class layer) and the `trees` block (modules, seed, files, counts, groups, height distributions, species, parameters). `classes` now holds the surface table. `build.json` gains `paint_layers` (in table order, 8-bit, north up, summing to 255) and `trees`. A test holds that a 0.2.0 manifest and a 0.1.0 build file without them still fit. Nothing was renamed. The manifest's tool list gains `scipy`.

**Golden fixture:** `expected/` gained the seven surface layers, the class layer, the seven paint images and the tree files. It was regenerated on purpose twice: once for the new outputs, and once when filled trees were kept inside the square. The fixture is 882 KB. On the gorge the masks give forest floor 92.8% and rock 7.2%, with 81 detected and 129 filled trees on 1.6 ha. Gate: `PASS gate all (40.4s) - 287 tests, lint clean`.

**Fixed while building:**

- On the gorge, two filled trees stood a few centimetres outside the square, because the jitter moved edge cells past the outer vertices. The jitter is now clipped to the outer vertices. `trees.placement` caught it.
- The first gravel score was counted twice against asphalt. A hand-worked test caught it.

**After looking:** I wrote the class map beside the true-colour imagery for the whole site, cut out the lake, a car park and a stretch of the gorge at full resolution, and drew the tree points over the canopy. The lake is water bed and follows the flattened terrain. The car parks are asphalt, with their tree islands as forest. The gorge walls and the steep stream valleys are rock bands. The open lawns are grass. Nothing was wrong over a large area, so no rule or number was changed after looking. Small things seen and left alone:

- Roofs read as bare soil.
- The main road has bare-soil shoulders where the paved width is wider than the 7 m ribbon.
- Mapped footpaths show as thin gravel lines through the forest.

**Not verified**

- Whether the masks are right. No labelled points exist (rung V3), so nothing here measures it. The checks prove only that the weights are well formed and follow their rules.
- The thresholds. They are the research note's starting values set against this one site's own numbers (the lake, the car parks and the mapped lawns), not tuned on labelled data.
- The filled trees' density. 130 per hectare is a general forestry figure from the orchestrator, not from an opened source and not a measure of this site.
- The species mixes. They are set by hand from the group names, with no species data behind them.
- How many real trees the detected ones miss. The canopy model resolves about 43 tops per hectare.
- How the engine reads the paint images, `trees.csv` or the new build blocks. No Unreal code yet.
- The golden comparison of the masks and trees on another machine. The 1-step tolerance on the weights is a guess until CI runs it.
- Each new fault was turned red in the gate only, not injected by hand into the real package.

## Step 4 scope: rungs V1 and V2 of the validation ladder

Written by the orchestrator on 2026-11-27, after step 3 was merged. The package now holds heights, six other raster layers, nine vector files, seven ground masks and a tree table, with 28 checks. All of those checks ask "was it built right". This step adds the first that ask "does it match the real place", by comparing with data the build did not use ([[Validation]]).

1. **A reference the build does not use.** A new fetch module, `copernicus_glo30`, in a slot of its own, `ref_elevation`: the open 30 m global surface model, window read like the terrain. Its terms are read and recorded like any source. The process stage never reads this slot. Only checks do, and the manifest lists it as a reference, not as a layer.
2. **Rung V1, terrain:** the package's heights against the reference, on open ground only (little canopy, gentle slope, no water), with the package averaged down to the reference's cells. Reported: the bias, the RMSE, the count of cells compared, and the shift east and north that lines the two up best. The reference includes treetops and uses another vertical datum, so the check states what part of a bias is expected.
3. **V1's faults,** each on a copy of the golden package: heights raised by 5 m, heights multiplied by 0.3048 (feet read as metres), and a geoid offset of the size found here added to every height (ellipsoid heights taken as heights above sea level). Each must turn V1 red.
4. **Rung V2, registration,** as more pairs of layers that see the same thing through different sources. The canopy against the imagery's vegetation index exists. Add: water as flat terrain against water as the imagery sees it, mapped roads against the bare ribbons in the imagery, and the mapped streams against the terrain's low lines. Each reports a shift in metres and how sharp the match is, for the whole site and for its four quarters, so a rotation or a scale error shows as quarters that disagree.
5. **V2's faults:** one layer moved by 3 cells, and the vectors rotated by 2 degrees about the centre. Each must turn a V2 check red, or be listed as not caught with the reason.
6. **Stages, honestly:** a check starts as "measured". It may call itself "proven" only when it is green on the true site and red on its fault. It gates only when its threshold is the value measured here plus a stated margin. A check whose match is too weak to trust says so and stays "measured".
7. **The report** gains a short section per rung: what was compared against what, the numbers, and what the rung can and cannot claim. V1 cannot measure the accuracy of 1 m lidar terrain: it catches gross errors only, and it says so.
8. **The golden fixture** gains its reference window, fetched for real.

**Acceptance checks:** the gate passes with no network. On the real site `fetch`, `process` and `validate` pass. Reported: V1's bias, RMSE, cell count and best shift, every V2 pair's shift and sharpness with its quarters, each fault with the check that caught it, which checks ended at which stage and why, and the seconds `validate` takes.

**Not in step 4:** rung V3 (it needs points labelled by eye and kept away from the builder, which is the owner's call), rungs V4 to V6, any correction of a layer's position, the grid-based datum shift, wetness.

**Stop clause:** stop and report if V1's bias on the true site is over 5 m or its RMSE over 10 m, since that would mean the heights or the datum are wrong, if the reference cannot be read as a window, or if a hand-worked value and the code disagree and the reason is not found in 10 minutes.

**Corrections to the scope, by the builder of step 4:**

- Item 3: V1's faults run on a bare synthetic site (`open_ground_sites` in the package tests), not on the golden gorge. The gorge has no cell with canopy at 2 m or less, so V1 has nothing to compare there. A fourth fault was added, the terrain moved 30 m east, so the shift check has a fault of its own.
- Item 5: the gorge has no mapped feature and no water inside its square, so no V2 pair there has anything to move. Both V2 faults were run by hand on a copy of the example site and are listed in `NOT_CAUGHT` with what they showed.
- Items 7 and 8 were not built by the first builder (time box). The finishing pass in the result below built both.
- The reference record also keeps the geoid heights at the site centre, read from the PROJ CDN grids, so V1 states the datum gap from a figure and its source rather than a guess.

## Result, step 4

Built on branch `rungs`, 2026-11-27.

**Code** (under `pipeline/src/site2sim/`):

- `fetch/copernicus_glo30.py`, slot `ref_elevation`: tile names for the 1 degree cells, the window read with `read_window`, float32 kept. Terms read on the Copernicus data space COP-DEM page ("available worldwide with a free license", and the notice for adapted data, used as the credit) and the AWS registry page. It also samples two PROJ CDN grids at the site centre, EGM2008 (`us_nga_egm08_25.tif`) and GEOID18 (`us_noaa_g2018u0.tif`). Their own tags say "Derived from work by NGA. Public Domain" and the same for NOAA, and the record keeps those tags.
- `process/__init__.py` lists the reference slots in `REFERENCES` and checks them like any raw slot, but builds nothing from them. `package/manifest.py` writes them to a new optional `references` block in `site.json`, apart from `layers`. The schema has the block as optional. `SCHEMA_VERSION` went to 0.4.0 in the finishing pass below.
- `validate/terrain.py` (V1's pure rules), `validate/pairs.py` (V2's fields and the site-and-quarters match on the existing `best_shift`), `validate/rung_checks.py` (the glue, one check per function). Numbers are in `validate/tuning.py`.
- `validate/faults.py`: a `subject` field on `Fault`, four V1 faults that change the raw elevation window and rebuild the package (so it agrees with itself and its raw window), and two V2 faults in `BY_HAND`.

**Commands** (from `pipeline/`, the shared `sites/` folder):

```
uv run python -m site2sim fetch ../examples/hocking_hills.json --slot ref_elevation   # twice
uv run python -m site2sim process ../examples/hocking_hills.json                      # twice
uv run python -m site2sim validate <sites>/hocking_hills                              # after each
```

- Fetch: `ok ref_elevation: copernicus_glo30 v1, ref_elevation.tif 27704 bytes, sha256 f80cd267b232, data 7569cbe93b80`, 4.6 s and 3.5 s, the same hashes both times. 107 x 83 cells, 241.58 to 351.73 m.
- Process: 32.7 s and 39.2 s. The height layer is still `dd5a3ea2ddd1`, and `site.json` is `01c0d22155f2` both times.
- Validate: `PASS validate hocking_hills - 34 checks, 30 passed, not gating: registration.canopy_ndvi, registration.water_terrain, registration.roads_imagery, registration.streams_terrain (28.3s)`, and 27.6 s on run 2. It took 16 s before this step. V1 takes 1.2 s, and the three V2 pairs take 6.5 s together.

**V1 on the example site:** 46 open reference cells (5.5% of the site is open ground: canopy 2 m or less, slope 10 degrees or less, outside the water mask). The reference minus the package is **+0.90 m**. The expected datum gap is **+0.70 m**: the geoid sits at -34.02 m under NAVD88 and at -34.72 m under EGM2008 at the centre, from the PROJ grids, with NAD83 and WGS 84 taken as one ellipsoid as the build does. Treetops add 0 to 0.11 m, the canopy layer's mean on the compared cells. That leaves **+0.19 m**. **RMSE 3.11 m**, spread 3.10 m. The Copernicus page states under 4 m (90%), which is about 2.4 m RMSE. **Best shift: the package sits 2.4 m east and 9.3 m south of the reference (0.32 cells).** The spread rises 1.06 m one cell off the best shift, so the shift is placed. The stop clause (bias over 5 m, RMSE over 10 m) is not met.

**V2 on the example site** (metres east, north of the partner, then the sharpness):

| Pair | Site | NW | NE | SW | SE |
|---|---|---|---|---|---|
| roads against the imagery's bare ribbons | -1.6, -0.1, 5.52 | -1.6, -0.5, 3.80 | -1.0, +0.7, 5.44 | -1.9, +0.2, 4.26 | weak, 2.21 |
| the terrain's flats against the imagery's water | weak: -3.8, +1.2, 1.87 | weak 2.03 | weak 2.30 | weak 2.94 | weak 1.51 |
| streams against the terrain's low lines | weak: -10.1, +14.2, 2.82 | weak: -12.1, +10.3 | weak: -19.4, +12.5 | weak: -31.9, +27.4 | weak: -7.2, +26.3 |

Roads: 1.56 cells, just over the 1.5 cell starting value, and the three trusted quarters sit 1.3 m apart. The peak r is 0.248 against 0.247 unshifted, so the lobe is broad. The sharpness measures how the lobe stands above far shifts, not how well the peak is placed inside it. Water and streams are weak, so they report no result. The streams lean 10 to 30 m north-west in every quarter, which fits the older coarse hydrography, but not sharply enough to trust. Canopy against the vegetation index is unchanged (0.54 m east, 2.02 m south, sharpness 1.75).

**Faults and their catchers:**

| Fault | Subject | Caught by | Value on the fault |
|---|---|---|---|
| `heights_up_5m` | synthetic open site | `terrain.v1_bias` | residual -5.00 m |
| `heights_in_feet` | synthetic open site | `terrain.v1_bias`, `terrain.v1_rmse` | +208.4 m, RMSE 208.4 m |
| `geoid_left_out` (adds -34.02 m, the GEOID18 height found here) | synthetic open site | `terrain.v1_bias` | +34.02 m |
| `heights_moved_30m_east` | synthetic open site | `terrain.v1_shift` | 30.7 m east, 1.40 cells |
| `imagery_moved_3_cells` | example site, by hand | not caught by a gating check | roads -1.6 to -4.6 m east, canopy +0.5 to -2.5 m east |
| `vectors_rotated_2deg` | example site, by hand | not caught by V2 | roads turns weak (5.52 to 2.10, every quarter weak) |

Each V1 fault turns only its V1 checks red, since the package agrees with itself. On the true synthetic site V1 reads +0.704 m against the 0.702 m gap, RMSE 0.02 m and a shift of 0.0 cells. The rotation also turns `vectors.geometry`, `trees.filled_clear` and `trees.seeded` red. That is only because the turn is applied after the clip, so it is not a V2 catch.

**Stages:**

| Check | Stage | Why |
|---|---|---|
| `terrain.v1_bias` | proven | Green on the example site (+0.19 m against 2 m) and red on three faults in the gate. The 2 m is the measured 0.19 m plus 1.8 m: about 1 m for the datum figure's ellipsoid assumption, and two standard errors of the mean (2 x 3.1 / sqrt 46 = 0.9 m). It does not gate, because the golden gorge has no open ground: a gating V1 would fail it with no result. |
| `terrain.v1_rmse` | proven | Green (3.11 m against 5 m, a 1.9 m margin over the measured value) and red on feet and the geoid fault. Not gating, for the same reason. |
| `terrain.v1_shift` | proven | Green (0.32 cells against 0.5, a 0.18 cell margin, under 2 steps of the 0.1 cell search) and red on the 30 m move. Not gating, for the same reason. |
| `registration.roads_imagery` | measured | Red on the true site at the 1.5 cell starting value by 0.06 cells. A threshold of 2.6 m (the measured 1.56 m plus 1 m) would be green there and red on the 3-cell fault by hand, but no gate fixture carries a mapped road to prove it. |
| `registration.water_terrain` | measured | Weak on the example site (sharpness 1.87). |
| `registration.streams_terrain` | measured | Weak on the example site (sharpness 2.82). |

**What the rungs can claim here:** V1 says the 1 m heights carry no gross error that a 30 m surface model can see: no wrong datum over about 2 m, no feet, no shift of half a cell (12 to 15 m). It cannot measure the lidar's own accuracy, and it says so in its evidence. V2 says the mapped roads and the imagery agree within 1.6 m. It says nothing yet about water or streams, and the rotation fault shows up only as a weak match, not as quarters that disagree. On the synthetic pairs, a 2 degree turn also makes every quarter weak, while every quarter's peak sits 9.8 cells from the others.

**Finishing pass** (same branch, 2026-11-27, a second builder):

- **A third outcome, "no result".** `checks/registry.py` gains `no_result(...)`: a check that ran but could not measure. It is not a pass, not a fail and not "not run". It never gates and never counts as passed. Each report row gains `result` (`pass`, `fail`, `no_result`, `not_run`) beside `passed`, which keeps its meaning (a no result row has `passed` false, a proposed one null). The counts gain `no_result`, the summary a `no_result` list, and the verdict line names the two non-gating groups apart. Report schema 0.2.0, optional fields only.
- **Used by the rungs.** Every weak V2 pair says no result with its reason. `registration.canopy_ndvi` now uses the same weak rule (`registration.weak_reason`, one tuning number `REG_MIN_PSR` 3.0, renamed from `V2_MIN_PSR`). V1 says no result with fewer than `V1_MIN_CELLS` (30) open cells, with the count and the minimum in its measure, and when it lacks the canopy or slope layer. A broken reference (missing, wrong hash, another site) is still a fail. V1's shift says no result when its search runs off the window or the spread does not rise.
- **Site schema 0.4.0** for the references block, in `package/__init__.py`, the schema and the tests.
- **The gorge's reference window**, fetched for real twice (`ref_elevation.tif` 1729 bytes, sha256 `e02a331413a7` both times, 8 x 6 cells). The gorge request names the slot, so `expected/` was regenerated. The fixture is 888,502 bytes. V1 there: 0 open cells against 30, no result.
- **V2's faults in the gate**, as pure tests on a synthetic 720 m road site with the roads pair's own tuning: the image rolled 3 cells east moves the shift from +0.00 to -3.00 m east. The vectors turned 2 degrees put the four quarters 17.87 m apart (17.8 m by hand), all four trusted, over the 10 m limit. Both stay in `NOT_CAUGHT`, since no pair gates and the gorge maps no road.
- **The report's rung sections** (`validate/rung_report.py`): a `rungs` list in `validation/report.json`, one block for V1 and one for V2, with what was compared against what, each check's stage, result and key numbers, and what it can and cannot claim. V1 says it catches gross errors only.

Real runs from `pipeline/`, `process ../examples/hocking_hills.json` then `validate`, twice: process 40.3 s and 39.3 s, validate 27.6 s and 27.9 s, the same line both times:

`PASS validate hocking_hills - 34 checks, 30 passed, over their starting value (not gating): registration.roads_imagery, no result: registration.canopy_ndvi, registration.water_terrain, registration.streams_terrain (27.9s)`

| Check | Stage | Outcome on the example site |
|---|---|---|
| `terrain.v1_bias` | proven | pass, +0.19 m against 2 m, 46 cells |
| `terrain.v1_rmse` | proven | pass, 3.11 m against 5 m |
| `terrain.v1_shift` | proven | pass, 0.32 cells against 0.5 |
| `registration.canopy_ndvi` | measured | no result, sharpness 1.75 under 3.0 |
| `registration.water_terrain` | measured | no result, sharpness 1.87 under 3.0 |
| `registration.roads_imagery` | measured | fail, 1.56 cells against 1.5 (sharpness 5.52) |
| `registration.streams_terrain` | measured | no result, sharpness 2.82 under 3.0 |

On the golden gorge all three V1 checks and the canopy, water and streams pairs say no result, and the roads pair is not run (no mapped road). Gate: `PASS gate all - 320 tests, lint clean`.

- **Nothing to compare is no result, not a pass.** There were 11 places in `validate/` that returned a pass for a check that compared nothing: the four ground checks, the canopy, slope and imagery value checks, the canopy pair, the tree table's shared `NONE` (seven checks), V1's "no reference asked for", and V2's missing inputs. All of them now say no result with their reason.
- **A new gating check, `layers.complete`.** Every slot the request names must have produced its files: raster layers, vector files, ground masks, paint images, tree table and csv, the engine files, and a reference's raw record. The list comes from the build's own rule tables. It is proven by the `layer_dropped` fault (canopy removed: `1 of 35 expected files missing: layers/canopy.tif`). A height-only request expects height, slope and the two engine files. Real site: `PASS validate hocking_hills - 35 checks, 31 passed, over their starting value (not gating): registration.roads_imagery, no result: registration.canopy_ndvi, registration.water_terrain, registration.streams_terrain (23.4s)`.

**Not verified**

- The V2 fault tests run on the pair's measure with synthetic fields, not through a whole package with imagery and mapped roads. No gate fixture carries a mapped road yet.
- `ground.shares` and `trees.stand` always pass once their block exists. They print numbers, they compare nothing.
- The report page builder (on another branch) does not read `result` or `rungs` yet.
- No check here gates, so none of the six new checks can fail a build yet.
- The NAD83 to WGS 84 ellipsoid difference is taken as zero, as the build does. It is likely about a metre, and it sits inside the bias margin, but it was not measured.
- The V2 faults were run by hand only, once each, and the copies were deleted afterwards.
- Whether the roads' 1.6 m west lean is the imagery or the Overture lines.
