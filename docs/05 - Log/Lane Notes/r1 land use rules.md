---
updated: 2026-11-29
lane: r1
branch: land-use-rules
worktree: .wt/r1
status: dispatched 2026-11-29
---
# Lane r1: the land-use rule file

**The ask:** the owner's go on the three ideas from [[Geo Plugin Prior Art]] (D-041). This is the first: a rule table the user edits, the way Landscaping System maps a land-use class to a paint layer and a shape class to an asset. Today that mapping is hard-coded.

**What it is:** the mapping from land-use class to paint layer, and from paint layer to assets, moves out of Python into one JSON file. The default file gives the package it gives today, byte for byte. A user points a request at their own copy.

## What exists

Read on 2026-11-29, nothing run.

- **Class to layer** is in `process/ground_tuning.py`: the surface table `SURFACES` (`:11-19`, seven paint layers with id, name, colour, may_be_empty), road widths per Overture class (`:50-55`), paved classes and surface tags (`:56-60`), bridge and tunnel skips (`:62`), car parks (`:65`), the water files and skipped classes (`:67-68`), and the vector file names (`:69-71`). Read by `ground.py`, `ground_rules.py`, `ribbons.py`, and by several checks.
- **Layer to ground material** is `process/surface_tuning.py:24` (`SURFACE_ASSETS`, one Megascans surface per layer, with source, license, date).
- **Layer to scatter assets** is `process/scatter_tuning.py:70` (`CLASSES`, one row per scatter class: scan, listing, the layers it sits on, branch, density and the rest).
- **What stays in code:** the thresholds and ramps in `ground_tuning.py:24-46` (rule numbers, not a class mapping), the stack order in `ground_rules.py:72` (it is the rule set's module), the scatter graph's `PARAMETERS`, `BRANCHES` and the per-site `PATCHES`.
- **Importers:** `grep -rn "ground_tuning\|surface_tuning\|scatter_tuning"` lists them all. Keeping the module names as the accessors means they need no change.
- **Request keys** are a fixed set, `request.py:22`.

## Scope

1. **The file:** `pipeline/src/site2sim/rules/land_use.json`, shipped with the package as the default. Three sections: `surfaces` (the table and the class rules for roads, car parks and water), `ground_material` (layer to surface), `scatter` (class rows). Field names as today's Python keys.
2. **A schema** for it in `schemas/land_use_rules.schema.json`. Loading a bad file fails with a message that names the key and the file.
3. **One loader,** `process/land_use_rules.py`. `ground_tuning`, `surface_tuning` and `scatter_tuning` read their tables from it, so every importer keeps working unchanged.
4. **The request** takes an optional `rules` key, a path relative to the request file. With no key, the default file. When a request names a file, the manifest records its path and sha256. A schema bump for that one optional field is fine, one schema only. With no key nothing else in the package may change.
5. **The proof:** with the default file, the real site's package and the golden fixture come out byte-identical to main's, apart from the schema version string if step 4 bumped it. Measure first: process main twice and list any file that differs between those two runs, and leave only those out of the compare.
6. **A true change and a true fail:** a test user file that widens one road class changes the asphalt mask and nothing outside the ribbon's reach. A file with a misspelt layer name fails with a named error.

## Checks

- `python tools/gate.py` from the worktree root, bare. PASS line and exit 0.
- New tests in `tests/package/test_land_use_rules.py`, five runs green.
- The real site: copy the main checkout's `sites/hocking_hills/raw` into the worktree's own `sites/hocking_hills/raw` (195 MB). Build the package once from main's code (a detached checkout of `main` in your own scratch folder, or `git stash` of nothing: your call) and once from the branch, then compare every file's sha256. Report the count of files compared and the count that differ. Never write the main checkout's `sites/`.

## Not in this lane

The tree asset table (`process/tree_assets.py`) and the species mixes (`tree_tuning.py`), which lane n1 and later lane D touch. Any threshold or ramp. Anything in `ue/` or `tools/site2sim-ue/`. A user interface for the file.

Other lanes run beside this one: n1 (trees, in `trees.py`, `tree_place.py`, `tree_tuning.py`, the tree checks) and g1 (the world anchor, in `request.py`, `frames/`, the manifest's frame block). Keep off their files. `request.py` and the site schema will conflict a little with g1 at merge, and the golden fixture's expected files with both: the orchestrator resolves those after each merge.

## Reuse check

Landscaping System's checkbox table is the model. A JSON file with a JSON schema is the plain standard, and `jsonschema` is already how the package schemas are checked (`package/schema.py`).

## Stop clause

Time box 90 minutes. Stop and report if more than one schema needs a bump, or if any byte differs on the real site with the default file and the cause is not found within 20 minutes.

## The build the owner will play

None. Nothing in the level changes. The owner can open the JSON file and see every class and asset in one place.
