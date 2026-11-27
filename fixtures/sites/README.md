Golden site fixtures for the package tests. The gate builds each package offline from `raw/` and compares it with `expected/` by tolerance.

`hocking_hills_gorge`: the 126 m square with the most relief inside the Hocking Hills example site (75 m in 127 m, slopes up to 83 degrees). 127 vertices at 1 m, fetch margin 16 m. The raw window was fetched for real from USGS 3DEP 1 m on 2026-11-27 with `fetch request.json --slot elevation`, twice, with the same hashes. `expected/` is what `process` wrote from it.

Regenerate `expected/` only on purpose, after a change that is meant to change the package, and say why in the commit.

The root `.gitignore` ignores every `sites/` folder, this one too, so its files were added with `git add -f`. A new file here needs the same.
