---
updated: 2026-11-27
lane: 1a
branch: grid
worktree: .wt/grid
status: done, merged 2026-11-27
---
# Lane 1a: grid and frame maths

**The ask:** go given by the owner on 2026-11-27, with lanes 0b and x2.

**Why it comes first:** every layer, the landscape and every replayed flight depend on these few formulas. A half-pixel shift or a flipped axis here is wrong everywhere and hard to see, so they are pure functions with hand-worked tests before anything uses them.

## What exists

- `pipeline/` with a locked `uv` environment: numpy, pyproj, rasterio, shapely.
- `pipeline/tests/test_environment.py` already proves the site frame string works in pyproj.
- The formulas and their sources: [[Georeferencing and Frames]] and [[UE 5.9 Landscape Import]].

## Scope

All in `pipeline/src/site2sim/frames/`, pure functions, no file or network access.

1. **Site frame.** The projection string for a site centred on a latitude and longitude (transverse Mercator, scale 1, WGS84, centre rounded to 6 decimals), and the two transforms between geographic and site coordinates.
2. **Landscape layout.** The valid layouts under World Partition (at most 16 components per axis, 1 or 2 sections per component, 7 to 255 quads per section), and the choice of layout for a wanted size. A 2 km site at 1 m is 2017 vertices: 16 x 2 x 63 + 1.
3. **Grid transform.** The raster transform whose pixel centres sit exactly on the landscape vertices, centred on the site origin, row 0 at the north edge.
4. **Height encoding.** Metres to the landscape's 16-bit values and back, the choice of Z scale for a site's relief, and the precision that gives.
5. **Engine coordinates.** Site metres to engine centimetres with the Y flip (X east, Y south, Z up), and a compass heading to engine yaw.

## Files the builder may touch

`pipeline/src/site2sim/frames/` and `pipeline/tests/frames/`. Nothing else.

## Acceptance checks

- `python tools/gate.py` passes on the committed branch.
- Every test prints the values it checks, and its expected value is worked by hand in a comment.
- The Z scale rule is: relief in metres x 100 / 512, plus 10 percent headroom, rounded up to a multiple of 5, and never under 5. Relief of 100, 600 and 2000 m gives Z scales of 25, 130 and 430, with steps of 0.195, 1.02 and 3.36 cm.
- A height equal to the landscape's centre height encodes to 32768, and values outside the range clamp.
- Encoding then decoding any height inside the range is off by at most half a step.
- The centre of pixel (i, j) under the grid transform is the vertex position, for the 4 corners and the centre of a 2017 grid.
- A point 0.0090 degrees north and 0.0100 degrees east of a centre at 45 N, 6 E lands at about 788.34 m east and 1000.24 m north, which is engine X = 78,834 cm and Y = -100,024 cm. (The first version of this note said 1000.19 m, which is the value for a point due north. The builder's hand-worked test caught it.)
- Headings 0, 90, 180 and 270 give yaws of -90, 0, 90 and 180.

## Reuse check

pyproj does the projection. numpy does the array work. Nothing else is needed, and no new dependency.

## Not in this lane

Fetching data, reading or writing rasters, the manifest, anything Unreal.

## Stop clause

Stop and report if a hand-worked value and the code disagree and the reason is not found in 10 minutes.

## Result

Merged on 2026-11-27. Five modules in `pipeline/src/site2sim/frames/` and 50 tests. The gate on main: `PASS gate all - 67 tests, lint clean`. When two layouts give the same vertex count, the one with fewer components wins. Not verified: the Y flip and the yaw sign on a real landscape, which is the Unreal lanes' job.
