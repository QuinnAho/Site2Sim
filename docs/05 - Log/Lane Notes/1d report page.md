---
updated: 2026-11-27
lane: 1d
branch: report
worktree: .wt/report
status: done, merged on 2026-11-27 on the owner's word (D-019)
---
# Lane 1d: the report page

**The ask:** the owner picked the first site on 2026-11-27 and said to continue (D-016). The orchestrator reads that as the go for the data lanes. This lane is the demo of milestone 1: a page where the layers line up.

**What it is for:** one page a person opens to see a site package: every layer over every other, what the checks measured, and where the data came from. It is how the owner judges a site before anything is built in the engine.

## What exists

- The package contract, version 0.1.0: `site.json` lists every layer with its file, number type, units, statistics and source. `validation/report.json` holds every check with its measured value. Field names are in [[1c package]], "Result, step 1".
- All raster layers share one grid, so pictures of them stack pixel on pixel with no maths in the page.
- On the real site today the package has one layer, the height. Lane 1c step 2 is adding canopy, imagery, two class maps, slope and clipped vectors while this lane runs.
- The rule from [[Validation]]: no number appears on the page that is not in the report file.
- An earlier page in this repo, the flight preview (`pipeline/src/site2sim/flightlog/preview.py`), is one self-contained file with no outside scripts.

## Scope

1. **`report`**: `uv run python -m site2sim report <site folder>`. It writes `report/index.html` and its pictures inside the package, and prints the path.
2. **It is driven by the manifest.** It draws whatever raster and vector layers `site.json` lists, with a small style table per kind of layer: height as shaded relief with a height tint, canopy and slope as colour ramps, imagery in true colour and in infrared colour, class maps with a legend that carries the class names, vectors as lines and outlines. A layer it has no style for is listed as "no picture", not dropped silently.
3. **One map, stacked layers.** A checkbox and an opacity slider per layer, the site square, a scale bar and a north arrow. Zoom with the wheel and drag to pan. Hovering shows the site coordinates in metres and the latitude and longitude.
4. **Beside the map:** the site's facts from the manifest (centre, size, relief, vertical datum, the datum step and its stated accuracy), the checks table from the report (id, rule, measured, threshold, stage, pass or fail, with the verdict line on top), and the sources with their licenses and credit lines.
5. **Self-contained:** plain HTML, CSS and JavaScript written by the generator. No outside script, font or map tile, so it opens from disk with no network.
6. **A rerun gives the same files,** apart from one line that says when it was made.

## Files the builder may touch

A new `pipeline/src/site2sim/report/` package, `cli.py` (one new verb), tests under `pipeline/tests/report/`, and the Result section of this note.

## Acceptance checks

- `python tools/gate.py` passes on the committed branch.
- Tests build the page for the golden fixture and for a small synthetic package with every kind of layer, then check: every listed layer has a picture or a "no picture" line, every number in the checks table equals the report file's, the page loads no outside address, and a rerun gives the same bytes.
- Run for real on the Hocking Hills package. Reported: the files written with their sizes, and the seconds.
- A layer that is listed but whose file is missing makes `report` fail loudly.

## Eyes before merge

The page is something seen, so it stays on its branch until the owner has opened it. The orchestrator makes screenshots for the note.

## Reuse check

pillow and numpy make the pictures. The page is hand-written HTML with no framework: one consumer, one page. A web map library would add a dependency and want tiles.

## Not in this lane

Changing the package or the checks. A tile pyramid. A 3D view. Frames from the engine. Comparing two runs.

## Stop clause

Stop and report if a full-size picture of a layer passes 8 MB, if the page needs an outside library to stay usable, or if the manifest lacks something the page must show.

## Result

Built on branch `report`, 2026-11-27.

**Command:** `uv run python -m site2sim report <site folder>`. It writes `report/index.html` and one picture per raster layer inside the package, prints each file with its size, and exits 1 with a `FAIL report` line if a listed layer's file is missing, if `validation/report.json` is missing, or if a picture passes 8 MB.

**Code:** `pipeline/src/site2sim/report/`: `style.py` (pure rules: kind of layer, ramps, hillshade, class tables, grid and lattice maths), `tuning.py` (colours, light, limits), `pictures.py`, `vectors.py`, `page.py`, `template.html` (the page, plain HTML, CSS and JS), `__init__.py` (the run). `cli.py` gained the verb only.

**Real run** on a scratch copy of the Hocking Hills package (`sites/` untouched). Only the height layer existed in the package at the time, so the page shows height only:

| File | Bytes |
|---|---|
| `report/height.png` (2017 x 2017 shaded relief with height tint) | 4,972,639 |
| `report/index.html` | 14,014 |

2.5 s for the run. The picture is under the 8 MB limit, so the stop clause did not fire. A headless browser at 1366 px showed the map, legend, facts, checks and the PASS line with no console error output.

| Acceptance check | Verdict |
|---|---|
| `python tools/gate.py` | PASS gate all (8.8s) - 219 tests, lint clean |
| Every listed layer has a picture or a "no picture" line | PASS, synthetic package (float, 4-band uint8, class table, GeoParquet, a 2-band layer) |
| Every number in the checks table equals the report file's | PASS, synthetic (scalar, dict, list, text, null) and golden gorge |
| No outside address loaded | PASS, tested by pattern on both pages |
| Rerun gives the same bytes | PASS: same bytes with a fixed time, and with a later time only the `made` line differs |
| Listed layer with a missing file fails loudly | PASS, error and CLI exit 1 |

**A layer it does not know** (for example two bands of float) is listed in the layer panel as "no picture" with the reason, and never drawn. A field it does not know in a manifest entry is ignored. The kind comes from the entry (id, units, optional class table under `classes`, `class_table`, `table`, `legend` or `codes`, or a `.json` or `.csv` beside the file), the band count and the number type. A whole-number single band with no table is drawn as classes, with the code's name given as "not in the table".

**Not verified:**
- Canopy, imagery, class maps, slope and vectors on the real site: the files did not exist yet. They are proven on a 24 x 24 synthetic package only.
- The exact shape of the class table in the real manifest: guessed from the step 2 scope, several shapes accepted.
- Pointer latitude and longitude against a known point in a browser: the lattice maths is tested, the page's JavaScript is not.
- Wheel zoom, pan and the sliders by hand: not tried in a browser.
- Other browsers than one Chromium build, and print layout.
- Eyes before merge: the owner has not opened the page.

### Update after the rebase onto the 0.2.0 manifest

- **Class maps** read their table from the entry's `classes.file`. Each code gets a stable colour (golden-angle hue by code). The legend lists each code present with its name and its share of the site, biggest first. A null name shows as "not named by the source". "class code" units count as a class layer.
- **Vectors** come from the top-level `vectors[]`. One checkbox per file with the kept count beside the name, and "kept of raw" in the legend. Segment, building, flowlines and waterbodies start on. Land use, land cover and infrastructure polygons draw as dashed outlines. A file with zero kept features (building_part) is listed as "no picture".
- **Checks table:** a failed check that is not gating reads "measured, over its starting value" on an amber row, and the verdict line keeps its green PASS with an amber edge. Floats show 4 significant digits, whole numbers as they are, and the test compares against the same rounding. The threshold header no longer wraps.
- **Site facts** gained the imagery date, the canopy source and one registration line from the report.
- **Address options:** `#layers=a,b,c` opens the page with only those layers on. Unchecked layers hide their legend and slider.
- **Real run** on `sites/hocking_hills`, 4.2 s: height.png 4,972,639, canopy.png 2,155,366, imagery_true.jpg 1,538,645, imagery_ir.jpg 1,620,300, biome.png 57,375, forest_type.png 7,415, slope.png 2,649,735, index.html 94,424 bytes. All seven raster layers and eight vector files drawn, building_part listed without a picture. Screenshots at 1366 x 900 are in `.runs/previews/` (`report-terrain.png`, `report-imagery.png`, `report-biome.png`).
- **Still not verified:** wheel zoom, pan, sliders and the pointer readout in a live browser, other browsers, print layout, and whether the owner likes the class colours.

### Update for the 0.3.0 manifest (ground surfaces and trees)

- **The crash:** two new measured checks have a null threshold and nested measured values. Null now shows as a dash, a nested dict as `{c: [1.5, 22.97], d: 3}`, and the rule that every number equals the report file's still holds in the tests.
- **Ground:** `ground.class_layer` is one layer, "ground surfaces", in the class table's own colours, with a legend of name and share from `ground.surfaces[].share` and the method sentence beside it. Each surface's weight is its own layer (class colour, opacity is the weight), off by default in a collapsed group of seven.
- **Trees:** `layers/trees.parquet` is drawn into two transparent grid-sized pictures, "trees, detected, 15963" (yellow) and "trees, filled, 31907" (cyan), a dot per tree sized by the crown radius (tuning: 0.5 of the radius, 1.3 px least). The legend shows the method sentence, the seed and the count drawn. If the drawn count differs from the manifest's, the legend says so.
- **Site facts** gained the share of each ground surface, and the tree counts with density per hectare of canopy (read from the `trees.stand` check).
- **Unknown things:** an unknown top-level block is ignored, a layer with a kind the page does not know or no file is listed as "no picture". Both are in the synthetic test.
- **Real run** on `sites/hocking_hills`, 8.2 s: ground_surfaces.png 95,824, the seven weights 32 to 532 KB, trees_detected.png 120,797, trees_filled.png 185,568 bytes. All under 8 MB. Screenshots in `.runs/previews/`: `page_ground.png`, `page_trees.png`, `page_trees_detected.png`.
- **Not verified:** the whole-site view shows the dots as texture, the crown sizes read only when zoomed in. The weight layers were not looked at one by one. Wheel zoom and sliders by hand. The owner has not opened the page.

### Update for the validation rungs (report file 0.2.0, package 0.4.0)

- **Four outcomes** in the checks table, from the file's `result` (older reports fall back to `passed`): pass (green word), "measured, over its starting value" (amber row), FAIL for a gating fail (red row), and "no result: <reason>" (grey italic row with a dashed edge, never green or red). The reason is the check's own `why` text.
- **Validation panel** above the checks, from `rungs`: per rung what it compares, against what, what it can claim and what it cannot, then its numbers. A registration pair with `site`, `nw`, `ne`, `sw`, `se` blocks shows them side by side in metres east and north with "(weak)" marked. The real file's registration checks are still flat (one shift each), and they show as lines of numbers.
- **References** from `site.json` sit beside the sources, marked "used only by checks".
- **Number test:** a number inside a text copied from the file counts as in the file. The test also checks the Validation panel against the report's numbers.
- **Measured cells** with a dict show one key per line so they stay narrow. Screenshots: `.runs/previews/page_validation.png`, `page_checks.png`.
- **Not verified:** the side-by-side quarters on a real report, since the real file has none yet. Not seen in a live browser by hand.

