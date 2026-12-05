---
updated: 2026-12-05
lane: ap
branch: asset-pull
worktree: .wt/ap
status: lane note written 2026-12-05 on D-060. Part 1 (the offline core) is dispatched. Nothing run in Unreal yet
---
# Lane ap: the asset pull

**The ask:** D-060. The owner wants great improvements in how assets are pulled from Quixel to make the best scenes. Free Quixel only (D-040).

## What exists

Read on 2026-12-05. The recipe is [[Fab Asset Pull]].

- **Today's way:** an agent searches Fab by keyword, installs three per group by title, frames them on a flat plane and picks by eye ([[x2c megascans ground surfaces]], [[x2d megascans ground scatter]]). The scripts were one-offs under `.runs/` and are not in git. A title does not tell the look: three "forest" picks came out desert red.
- **Where a pick lives:** a row in `pipeline/src/site2sim/rules/land_use.json` (scan id, title, listing, published date). The build finds a scan by the folder its id ends in and fails with the listing's link when it is missing (`scatter_rules.missing_message`).
- **What a fresh project needs today:** someone to read those errors and install each listing by hand. No one command does it.
- **Known before any download** ([[Fab Asset Pull]], sections 1 and 7): category, tags, the scan area in the description, the license and AI flags, and from the first install call the scan id and the tiers. The 4K tier is the one with a height map.
- **Never measured:** any pick's albedo, tiling or colour fit.

## The shape

Two verbs in a new generic kit, `tools/fab-kit/`. Editor calls go only through `uekit mcp`. Site2Sim's own data sits in `tools/site2sim-ue/assets/`.

| Verb | What it does |
|---|---|
| `pull` | Reads the catalogue and the listings a rule file names, installs what the project lacks, waits for the editor's done line, saves twice, checks the folders, and reports any new top-level content folder. Run twice, the second run changes nothing |
| `scout` | For each need: search every page (free, Quixel sellers, type, category), read details of the survivors, rank by numbers, read the scan id and tiers from the first install call, install the top few, measure them, and write a ranked table with the reasons |

**Data files:**
- `needs_<site>_<topic>.json`: one row per need. The paint layer or plant group it serves, the listing type, query words, wanted and unwanted tags, the region family, the least scan size, an albedo band where a source gives one, the tier, and how many to install.
- `catalogue.json`: one row per pulled asset. Listing id, title, seller, scan id, folder name, tier, kind, license and the free flag, the AI flags, the published date, the pulled date, and the measures. No local paths. This is the record of source, date and license for every asset the default path uses.

**The rank, in order:** hard filters first (free on both tiers, not a limited-time offer, not AI generated, a Quixel seller, scan size at least the need's). Then a score: wanted tags and region family up, unwanted tags (desert, tropical, snow and the like) down, category match, texel density. After install the measures decide: mean albedo inside the need's band, colour distance between the layers of one set, and how visible the tiling is.

## Part 1: the offline core (no Unreal)

1. Pure functions with tests, one file per concern: `parse_scan_area`, `scan_id_from_filename`, `tier_files`, `hard_filter`, `score`, `rank`, `plan_installs(catalogue, on_disk)`, `batch(installs, 15, pause)`, `mean_albedo` (linear), `delta_e` (CIEDE2000), `tiling_score` (the highest autocorrelation peak outside a 5 percent window at zero lag).
2. Small fixture replies cut from `.runs/x2c` and `.runs/x2d` (a search page, 6 details, a first install call), under `tools/fab-kit/tests/fixtures/`. Public listing facts only.
3. The two verbs against a session object, with a fake session in the tests (the kit's `tests/fakes.py` pattern) and a `--dry` that prints the plan and touches nothing.
4. The catalogue seeded with every scan the rule file already names (7 surfaces, 13 scatter classes), so `pull --dry` on a project that has them all plans 0 installs.
5. The first needs file, `needs_hocking_hills_ground.json`: the plants of [[Ground Plants Library]] that are not installed (the ferns, wood sorrel, violet wood sorrel, sedge, moss clusters, wild grass), leaf and twig litter, sandstone talus in three sizes, stream cobbles, a mossy forest floor surface, a damp mud surface and a dirt trail surface.
6. The kit's tests join the gate (`tools/gate.json`). One true PASS and one true FAIL per measure: a flat grey image against a repeated square for the tiling score, a known Lab pair for the colour distance.

## Part 2: the real run (Unreal, after part 1 is merged)

1. `pull --dry`, then `pull`, in the owner's project: expects 0 installs.
2. Prove the texture read on one installed surface: export its base colour and height from the editor to a scratch folder and measure them.
3. `scout` on the needs file. Installs in batches of 15 with a pause. Caps: 40 details per need, 3 installs per need, 4 GB in all.
4. Measure every installed surface, the 7 picked ones too, and write the table here: mean albedo against the band, tiling score, colour distance to the forest floor pick.
5. Fill the scan ids into the cover rows of [[gp ground plants]] step 3 and the catalogue. A data change.
6. A stage level with each new plant, rock and litter piece in a row beside a 1 m cube, under the light preset, and one frame per group. If time allows.

## Checks

- The gate, with the kit's tests in it.
- `pull` twice changes nothing. A catalogue row without source, date or license fails.
- After any install: `git status` shows no untracked file under `ue/Content`.
- Video memory under 7.8 GB, and no editor left running.

## Not in this lane

Changing a pick the build already uses (a new pick goes to the owner with frames). Anything paid. Decals and atlases, which the research could not find a listing type for. Using the aerial image's colour as a score: the research says it keeps D-022 as a tie-break, and it is the owner's call. Packaging the kit for other projects.

## Reuse check

The Fab toolset does the search and the install. scikit-image has CIEDE2000 (`skimage.color.deltaE_ciede2000`) but is not a dependency: the formula is about 40 lines of numpy, and a test holds it to published pairs. No library function was found for the tiling score, so it is `numpy.fft`.

## Seams

A need is a row. The rank's weights are data in the needs file. Each measure is one pure function, so a better tiling measure replaces one file. The session object is the only thing that talks to the editor, so a later route (the Fab web API, another asset store) replaces it and keeps the verbs.

## Stop clause

Stop and report if the toolset asks for a sign-in, if an install needs a click, if Fab answers "too many requests" three times in a row, if a download passes 4 GB in all, or if video memory passes 7.8 GB.

## Part 1 result

Built 2026-12-05 on branch `asset-pull`, offline, no editor.

- **The kit:** `tools/fab-kit/`. One file per concern: `fkscan` (scan area, scan id, tier files), `fkrank` (hard filter, score, rank), `fkplan` (install plan, batches, folders on disk), `fkmeasure` (linear mean albedo, CIEDE2000 in numpy, tiling score), `fkverbs` (pull, scout), `fksession` (the real editor session, the only code that talks to the editor), `fabkit.py` (the command line). Weights, tier sizes, region words, caps and pauses are data in `tuning.json`.
- **Data:** `tools/site2sim-ue/assets/catalogue.json` (20 rows, every scan the rule file names, each with source, license and published date, no local paths) and `needs_hocking_hills_ground.json` (13 needs, 3 installs at most each, surfaces at the 4K tier for the height map).
- **Measures:** CIEDE2000 matches 15 published Sharma, Wu and Dalal pairs to 4 decimals. Tiling is the circular autocorrelation peak outside a 5 percent window (the 2 x 2 copy is implicit in the circular form). Flat grey scores 0, a repeated square 1, noise under 0.15. Albedo takes the sRGB curve off first (half black, half white reads 0.5).
- **Run it, dry** (from the worktree root, `--content` is the project's Content folder):
  - `python tools/fab-kit/fabkit.py pull --dry --content <Content>` prints the plan and changes nothing.
  - `python tools/fab-kit/fabkit.py scout --dry` lists each need's queries and install cap and makes no editor call.
  - Both end on `PASS|FAIL fabkit <verb> (time) - note` and leave a record under `.runs/`. `scout --no-install` searches, reads and ranks without installing.
- **Proof:** `pull --dry` against a Content folder that holds every pack plans 0 installs. With one surface folder removed from a copy it plans exactly 1. The catalogue check has a true FAIL for a missing source, license, date, a local path and a duplicate listing.
- **Gate:** `PASS gate all (136.7s) - 833 tests, 15 skipped, lint clean`, exit 0. A `fabkit` step joined the `all` verb. One of the skips is the fabkit test that reads a real Content folder: it runs when `S2S_PROJECT_CONTENT` is set, and was run once with it set and passed.

**Not verified** (all of it needs an editor): every Fab toolset call from the real session (tool names and argument shapes are copied from the old one-off scripts), the wait for an install by the asset registry or the `Fab workflow completed` log line, the save through `save_directory('/Game/Fab')` (a new top-level folder outside `/Game/Fab` would not be saved), the backoff against a real 429, the file names of plant and scan installs beyond the ones in the old run folders, and the texture export (`export_base_color` returns nothing yet, so scout measures nothing: that is part 2 step 2). The rank weights are first guesses, untested against real search results.
