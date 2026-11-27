Golden site fixtures for the package tests. The gate builds each package offline from `raw/` and compares it with `expected/` by tolerance.

`hocking_hills_gorge`: the 126 m square with the most relief inside the Hocking Hills example site (75 m in 127 m, slopes up to 83 degrees). 127 vertices at 1 m, fetch margin 16 m. The raw window was fetched for real from USGS 3DEP 1 m on 2026-11-27 with `fetch request.json --slot elevation`, twice, with the same hashes. The reference window (`raw/ref_elevation/`, Copernicus GLO-30, 8 x 6 cells) was fetched for real on 2026-11-27 with `fetch request.json --slot ref_elevation`, twice, with the same hashes. Only the checks read it, and the gorge has no open ground, so rung V1 says "no result" here. `expected/` is what `process` wrote from it all.

Regenerate `expected/` only on purpose, after a change that is meant to change the package, and say why in the commit.

The root `.gitignore` ignores only the `sites/` folder at the repo root, so files here are tracked like any other.
