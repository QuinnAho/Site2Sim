---
updated: 2026-11-27
lane: 1d
branch: report
worktree: .wt/report
status: in progress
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
