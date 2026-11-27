# Site2Sim

Site2Sim turns a real-world site into a simulation-ready 3D environment. Give it coordinates, and it builds a georeferenced Unreal Engine level from open map data, so a drone can be flown there in simulation and real flights can be replayed in place.

It is early. The data side works for one public example site: it fetches eight open sources, puts every layer on one site grid, derives ground masks and a tree table, writes the files the engine will read, and checks the result. Nothing builds a level yet.

## How it works

```
request -> fetch -> process -> validate        Python, outside the engine
                       |
                 site package                  the only contract
                       |
          build -> bake -> verify              Unreal Engine 5.9, editor Python
```

- **Python decides, Unreal builds.** The pipeline fetches open data (elevation, tree heights, land cover, roads and buildings), puts every layer on one site grid and writes a site package. The Unreal step reads only that package.
- **Every stage is a slot with swappable modules.** A new idea is one new module, tried against the same checks as the current one.
- **Every claim has a check.** One gate script decides whether work is done.

The first target is natural landscape seen from a drone at 2 to 120 m above ground.

## Layout

| Folder | What |
|---|---|
| `pipeline/` | The Python package and its tests |
| `tools/` | The gate, and the kit that runs Unreal headless |
| `ue/` | The Unreal Engine 5.9 project |
| `examples/` | Request files for public example sites |
| `schemas/` | The JSON Schemas of the site package and its reports |
| `fixtures/` | Small public test data that is allowed in git |
| `data/` | Downloaded example data. Not in git, see `data/README.md` |
| `docs/` | Design notes, research and the decision log. It is an Obsidian vault, start at `docs/00 - Start Here.md` |

## Run the checks

Needs Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/).

```
cd pipeline
uv sync
cd ..
python tools/gate.py
```

The last line is `PASS` or `FAIL`. Tests that need the example data skip when it is absent, and the line says how many.

## Build a site package

The example site is a 2 km square in Hocking Hills State Park, Ohio. The first command downloads about 130 MB into `sites/`, which is not in git.

```
cd pipeline
uv run python -m site2sim fetch ../examples/hocking_hills.json
uv run python -m site2sim process ../examples/hocking_hills.json
uv run python -m site2sim validate ../sites/hocking_hills
uv run python -m site2sim report ../sites/hocking_hills
```

`fetch` keeps each source's window untouched, with its hash, license and credit line. `process` writes the layers, the ground masks, the tree table and the engine's files. `validate` prints one `PASS` or `FAIL` line and a report. `report` writes one page, `sites/hocking_hills/report/index.html`, where every layer stacks over every other, with the checks and the sources beside the map.

## See a real flight

`data/README.md` lists two public example flights and the commands to fetch them. This turns one into a track table, frames and a page to open:

```
cd pipeline
uv run python -m site2sim.flightlog ../data/flights/gopro_karma/karma.mp4 --out ../data/flights/gopro_karma/out
```

## Data and licenses

Every data layer records its source and license. Nothing research-only or non-commercial sits in the default path. Files under `fixtures/` carry a note on where they came from. Third-party asset packs are never committed.

The code has no license yet.
