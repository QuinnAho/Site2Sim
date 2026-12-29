"""injected faults: the ways a site package really goes wrong, each applied to a copy of a true one.

a fault is applied consistently (hashes rewritten after it) unless the fault is a broken hash,
so the check it names has to see the mistake itself and not trip over a stale hash.
a fault nothing catches is a missing check. the list grows the way a test suite does.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import rasterio
import shapely
from rasterio.transform import Affine
from shapely import affinity

from site2sim.fetch import RECORD_NAME, array_sha256, file_sha256
from site2sim.package import ATTRIBUTION, BUILD_JSON, HEIGHT_PNG, MANIFEST, read_json, write_json
from site2sim.package.manifest import ground_cover_block, ground_materials_block, scatter_assets_block
from site2sim.package.unreal import read_png8, read_png16, write_png8, write_png16
from site2sim.process import tree_place as place
from site2sim.process.engine_cover import read_rgba8, unpack, write_rgba8
from site2sim.process.ground import CLASS_FILE, paint_file, surface_file
from site2sim.process.ground_cover import group_stats
from site2sim.process.ground_tuning import SURFACES
from site2sim.process.site_grid import GridLayer, SiteGrid, write_cog
from site2sim.process.tree_tuning import MIN_TREE_M
from site2sim.process.trees import CSV_COLUMNS, TREES_CSV, TREES_FILE
from site2sim.process.tuning import COG_OVERVIEW_FOR, COG_OVERVIEW_RESAMPLING, VECTOR_COMPRESSION
from site2sim.process.weights import strongest
from site2sim.request import parse_request


@dataclass(frozen=True)
class Fault:
    id: str
    stands_for: str
    caught_by: tuple[str, ...]
    apply: Callable[[Path], None]
    # the package it is proved on: the golden fixture, or a synthetic one with open ground, since the
    # golden gorge has none and rung v1 compares open ground only, or the gorge on a world anchor
    subject: str = "golden"


def rehash(folder: Path) -> None:
    """rewrite every hash the package lists, png into build.json first, then all into site.json."""
    folder = Path(folder)
    b = read_json(folder / BUILD_JSON)
    b["heightmap"]["sha256"] = file_sha256(folder / HEIGHT_PNG)
    for p in b.get("paint_layers", []):
        p["sha256"] = file_sha256(folder / p["file"])
    if "trees" in b:
        b["trees"]["sha256"] = file_sha256(folder / b["trees"]["file"])
    if "checkpoints" in b:
        b["checkpoints"]["sha256"] = file_sha256(folder / b["checkpoints"]["file"])
    if "wet" in b:
        b["wet"]["sha256"] = file_sha256(folder / b["wet"]["file"])
    for f in b.get("ground_cover", {}).get("files", []):
        f["sha256"] = file_sha256(folder / f["file"])
    write_json(folder / BUILD_JSON, b)
    m = read_json(folder / MANIFEST)
    for lay in m["layers"]:
        lay["sha256"] = file_sha256(folder / lay["file"])
        with rasterio.open(folder / lay["file"]) as ds:
            a = ds.read()
            lay["data_sha256"] = array_sha256(a[0] if ds.count == 1 else a)
        if "classes" in lay:
            lay["classes"]["sha256"] = file_sha256(folder / lay["classes"]["file"])
    ground = m.get("ground", {})
    for e in [*ground.get("surfaces", []), *([ground["class_layer"]] if ground else [])]:
        with rasterio.open(folder / e["file"]) as ds:
            e["data_sha256"] = array_sha256(ds.read(1))
    trees = [m["trees"], m["trees"]["csv"]] if "trees" in m else []
    for e in [*m.get("vectors", []), *([m["attribution"]] if "attribution" in m else []),
              *ground.get("surfaces", []), *[s["png"] for s in ground.get("surfaces", [])],
              *([ground["class_layer"]] if ground else []), *trees,
              *m.get("provenance", {}).get("inputs", []), *m.get("provenance", {}).get("outputs", [])]:
        e["sha256"] = file_sha256(folder / e["file"])
    write_json(folder / MANIFEST, m)


def _rewrite_layer(folder: Path, layer_id: str, change) -> None:
    """rewrite one raster layer as change(data, transform) gives it, with its own bands and overviews."""
    lay = next(x for x in read_json(Path(folder) / MANIFEST)["layers"] if x["id"] == layer_id)
    p = Path(folder) / lay["file"]
    with rasterio.open(p) as ds:
        data, tr, crs = ds.read(), ds.transform, ds.crs.to_string()
    data = data[0] if data.shape[0] == 1 else data
    data, tr = change(data, tr)
    grid = SiteGrid(data.shape[-1], data.shape[-2], tr, crs)
    empty = int(np.count_nonzero(~np.isfinite(data))) if data.dtype.kind == "f" else 0
    overview = COG_OVERVIEW_FOR.get(lay["resampling"], COG_OVERVIEW_RESAMPLING)
    write_cog(p, GridLayer(data, grid, empty, {}), tuple(lay.get("bands", ())), overview)


def _rewrite_height(folder: Path, change) -> None:
    _rewrite_layer(folder, "height", change)


def _set_stats(folder: Path, layer_id: str) -> None:
    # a consistent fault: the listed min and max follow the changed layer, so only the range rule can see it
    def upd(m):
        lay = next(x for x in m["layers"] if x["id"] == layer_id)
        with rasterio.open(Path(folder) / lay["file"]) as ds:
            a = ds.read(1)
        lay["stats"].update(min=float(np.nanmin(a)), max=float(np.nanmax(a)))
    _edit_json(folder, MANIFEST, upd)


def _rewrite_vector(folder: Path, vector_id: str, change) -> None:
    """replace row 0's geometry of one vector file with change(geometry), keeping the file's metadata."""
    v = next(x for x in read_json(Path(folder) / MANIFEST)["vectors"] if x["id"] == vector_id)
    p = Path(folder) / v["file"]
    t = pq.read_table(p)
    geoms = list(shapely.from_wkb(t.column("geometry").to_numpy(zero_copy_only=False)))
    if not geoms:
        raise ValueError(f"vector file {vector_id} has no feature to change")
    geoms[0] = change(geoms[0])
    wkb = pa.array([shapely.to_wkb(g, byte_order=1) for g in geoms], pa.binary())
    t = t.set_column(t.column_names.index("geometry"), t.schema.field("geometry"), wkb)
    pq.write_table(t, p, compression=VECTOR_COMPRESSION)


def _edit_json(folder: Path, rel: str, change) -> None:
    p = Path(folder) / rel
    d = read_json(p)
    change(d)
    write_json(p, d)


def half_cell_shift(folder: Path) -> None:
    # the grid's corner moved half a cell east and south: pixel centre taken for pixel corner
    _rewrite_height(folder, lambda d, tr: (d, tr @ Affine.translation(0.5, 0.5)))
    rehash(folder)


def license_blanked(folder: Path) -> None:
    _edit_json(folder, MANIFEST, lambda m: m["layers"][0]["source"].update(license=""))
    rehash(folder)


def one_byte_changed(folder: Path) -> None:
    # no rehash: a file that changed after it was listed is exactly the fault
    p = Path(folder) / HEIGHT_PNG
    b = bytearray(p.read_bytes())
    b[len(b) // 2] ^= 0xFF
    p.write_bytes(bytes(b))


def lat_lon_swapped(folder: Path) -> None:
    def swap(m):
        c = m["request"]["centre"]
        c["lat"], c["lon"] = c["lon"], c["lat"]
    _edit_json(folder, MANIFEST, swap)


def height_image_flipped(folder: Path) -> None:
    p = Path(folder) / HEIGHT_PNG
    write_png16(p, np.ascontiguousarray(np.flipud(read_png16(p))))
    rehash(folder)


def manifest_block_missing(folder: Path) -> None:
    _edit_json(folder, MANIFEST, lambda m: m.pop("provenance"))


def empty_cell(folder: Path) -> None:
    def hole(d, tr):
        d = d.copy()
        d[d.shape[0] // 2, d.shape[1] // 2] = np.nan
        return d, tr
    _rewrite_height(folder, hole)
    rehash(folder)


def location_at_corner(folder: Path) -> None:
    # the actor put on the raster's outer corner instead of the first vertex, half a pitch out
    def move(b):
        half = b["scale_cm"]["x"] / 2
        b["location_cm"]["x"] -= half
        b["location_cm"]["y"] -= half
    _edit_json(folder, BUILD_JSON, move)
    rehash(folder)


def anchor_offset_half_pitch(folder: Path) -> None:
    # the offset written from the unsnapped centre, half a pitch off the grid it should describe
    def move(m):
        m["frame"]["anchor"]["offset_m"]["east"] += m["frame"]["pitch_m"] / 2
    _edit_json(folder, MANIFEST, move)


def z_scale_off(folder: Path) -> None:
    def scale(b):
        b["scale_cm"]["z"] *= 1.1
        b["height_encoding"]["scale_z"] *= 1.1
    _edit_json(folder, BUILD_JSON, scale)
    rehash(folder)


def canopy_half_cell_shift(folder: Path) -> None:
    # the same slip as half_cell_shift, on a layer that is not height, so the grid check covers them all
    _rewrite_layer(folder, "canopy", lambda d, tr: (d, tr @ Affine.translation(0.5, 0.5)))
    rehash(folder)


def canopy_in_cm(folder: Path) -> None:
    _rewrite_layer(folder, "canopy", lambda d, tr: (d * 100, tr))
    _set_stats(folder, "canopy")
    rehash(folder)


def slope_in_percent(folder: Path) -> None:
    # rise over run times 100 instead of the angle: a steep cliff reads hundreds
    _rewrite_layer(folder, "slope", lambda d, tr: ((np.tan(np.radians(d)) * 100).astype(d.dtype), tr))
    _set_stats(folder, "slope")
    rehash(folder)


def imagery_blank(folder: Path) -> None:
    # a black fill where the image should be, as a failed download or a mask taken for data gives
    _rewrite_layer(folder, "imagery", lambda d, tr: (np.zeros_like(d), tr))
    rehash(folder)


def class_code_unknown(folder: Path) -> None:
    def poke(d, tr):
        d = d.copy()
        d[d.shape[0] // 2, d.shape[1] // 2] = 9999  # no table here has 9999
        return d, tr
    _rewrite_layer(folder, "biome", poke)
    rehash(folder)


def vector_outside_square(folder: Path) -> None:
    # a feature moved a full site width east, as a frame mix-up or a clip that never ran gives
    v = read_json(Path(folder) / MANIFEST)["vectors"]
    vid = next(x["id"] for x in v if x["features"]["kept"])
    width = 4 * read_json(Path(folder) / MANIFEST)["request"]["radius_m"]
    _rewrite_vector(folder, vid, lambda g: affinity.translate(g, xoff=width))
    rehash(folder)


def vector_invalid(folder: Path) -> None:
    # a self-crossing bow-tie polygon, the classic invalid ring
    v = read_json(Path(folder) / MANIFEST)["vectors"]
    vid = next(x["id"] for x in v if x["features"]["kept"])
    _rewrite_vector(folder, vid, lambda g: shapely.Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)]))
    rehash(folder)


def attribution_source_dropped(folder: Path) -> None:
    # the last source's section cut out of the file, as a hand edit or a stale copy gives
    p = Path(folder) / ATTRIBUTION
    text = p.read_text(encoding="utf-8")
    p.write_bytes(text[: text.rindex("\n## ")].encode("utf-8") + b"\n")
    rehash(folder)


def _surfaces(folder: Path) -> tuple[np.ndarray, SiteGrid]:
    ws = []
    for s in SURFACES:
        with rasterio.open(Path(folder) / surface_file(s["name"])) as ds:
            ws.append(ds.read(1))
            grid = SiteGrid(ds.width, ds.height, ds.transform, ds.crs.to_string())
    return np.stack(ws), grid


def _write_surfaces(folder: Path, w8: np.ndarray, grid: SiteGrid) -> None:
    """every surface layer, its paint image, the class layer and the listed shares, all consistent."""
    folder = Path(folder)
    for i, s in enumerate(SURFACES):
        write_cog(folder / surface_file(s["name"]), GridLayer(w8[i], grid, 0, {}), (), "NEAREST")
        write_png8(folder / paint_file(s["name"]), w8[i])
    cls = strongest(w8, tuple(s["id"] for s in SURFACES))
    write_cog(folder / CLASS_FILE, GridLayer(cls, grid, 0, {}), (), "NEAREST")

    def shares(m):
        for e, row in zip(m["ground"]["surfaces"], w8, strict=True):
            e["share"] = float(row.mean(dtype=np.float64) / 255)
    _edit_json(folder, MANIFEST, shares)


def weights_off_by_one(folder: Path) -> None:
    # one cell's grass weight one too high, as a rounding that skipped the 255 rule gives
    w8, grid = _surfaces(folder)
    r, c = w8.shape[1] // 2, w8.shape[2] // 2
    i = [s["name"] for s in SURFACES].index("grass")
    w8[i, r, c] = min(255, int(w8[i, r, c]) + 1) if w8[i, r, c] < 255 else 254
    _write_surfaces(folder, w8, grid)
    rehash(folder)


def forest_floor_emptied(folder: Path) -> None:
    # a rule that never fires: every forest weight handed to grass, the sum still 255
    w8, grid = _surfaces(folder)
    names = [s["name"] for s in SURFACES]
    f, g = names.index("forest_floor"), names.index("grass")
    w8[g] = w8[g] + w8[f]
    w8[f] = 0
    _write_surfaces(folder, w8, grid)
    rehash(folder)


def paint_layer_flipped(folder: Path) -> None:
    p = Path(folder) / paint_file("forest_floor")
    write_png8(p, np.ascontiguousarray(np.flipud(read_png8(p))))
    rehash(folder)


def _trees(folder: Path) -> tuple[dict, dict]:
    t = pq.read_table(Path(folder) / TREES_FILE)
    return t.drop_columns(["geometry"]).to_pydict(), t.schema.metadata


def _csv(d: dict, north_sign: float = -1.0) -> str:
    # the placement columns come from the placement rules on the table's own columns, on flat ground at the
    # row's own ground, so a fault in the old columns leaves the placement a true one
    pl = place.place(d["height_m"], d["crown_radius_m"], d["species"], d["east_m"], d["north_m"], seed=1,
                     ground_at=lambda e, n: np.asarray(d["ground_m"], np.float64))
    # the trunk columns are the table's own, the trunk's base the placement's on that flat ground
    lines = [",".join(CSV_COLUMNS)]
    rows = zip(d["origin"], d["east_m"], d["north_m"], d["ground_m"], d["height_m"], d["crown_radius_m"],
               d["species"], pl.variant, pl.yaw_deg, pl.scale, pl.base_m, d["trunk_east_m"],
               d["trunk_north_m"], d["lean_deg"], d["lean_toward_deg"], d["rule"], strict=True)
    for i, (o, e, n, g, h, cr, sp, v, yaw, sc, base, te, tn, lean, tow, rule) in enumerate(rows):
        lines.append(f"{i},{o},{e * 100:.1f},{north_sign * n * 100:.1f},{g * 100:.1f},{h * 100:.1f},"
                     f"{cr * 100:.1f},{sp},{v},{yaw:.3f},{sc:.6f},{base * 100:.1f},{te * 100:.1f},"
                     f"{north_sign * tn * 100:.1f},{base * 100:.1f},{lean:.4f},{tow:.3f},{rule}")
    return "\n".join(lines) + "\n"


def _write_trees(folder: Path, d: dict, meta: dict, north_sign: float = -1.0) -> None:
    """the tree table, its csv and the listed counts, all consistent with d."""
    folder = Path(folder)
    d = dict(d)
    d["id"] = list(range(len(d["origin"])))
    pts = zip(d["east_m"], d["north_m"], strict=True)
    wkb = pa.array([shapely.to_wkb(shapely.Point(e, n), byte_order=1) for e, n in pts], pa.binary())
    t = pa.table({**{k: pa.array(v) for k, v in d.items()}, "geometry": wkb})
    pq.write_table(t.replace_schema_metadata(meta), folder / TREES_FILE, compression=VECTOR_COMPRESSION)
    (folder / TREES_CSV).write_bytes(_csv(d, north_sign).encode("utf-8"))
    n = len(d["origin"])
    _edit_json(folder, BUILD_JSON, lambda b: b["trees"].update(count=n))

    def counts(m):
        det = sum(o == "detected" for o in d["origin"])
        m["trees"].update(count=n, counts={"detected": det, "filled": n - det})
    _edit_json(folder, MANIFEST, counts)


def _change_trees(folder: Path, change, north_sign: float = -1.0) -> None:
    d, meta = _trees(folder)
    change(d)
    _write_trees(folder, d, meta, north_sign)
    rehash(folder)


def tree_outside_square(folder: Path) -> None:
    width = 4 * read_json(Path(folder) / MANIFEST)["request"]["radius_m"]
    _change_trees(folder, lambda d: d["east_m"].__setitem__(0, d["east_m"][0] + width))


def trees_duplicated(folder: Path) -> None:
    # a row written twice, as a fill that forgot its own trees gives
    _change_trees(folder, lambda d: [d[k].append(d[k][0]) for k in d])


def tree_origin_blanked(folder: Path) -> None:
    _change_trees(folder, lambda d: d.__setitem__("origin", [""] * len(d["origin"])))


def tree_height_doubled(folder: Path) -> None:
    _change_trees(folder, lambda d: d.__setitem__("height_m", [h * 2 for h in d["height_m"]]))


def filled_trees_on_road(folder: Path) -> None:
    # the first filled trees moved onto a ribbon or water with canopy over it, as a fill that ignored the
    # masks gives. each stands at its new cell's canopy height on its ground, so only the clear rule sees it
    folder = Path(folder)
    w8, grid = _surfaces(folder)
    names = [s["name"] for s in SURFACES]
    with rasterio.open(folder / "layers/canopy.tif") as ds:
        canopy = ds.read(1)
    with rasterio.open(folder / "layers/height.tif") as ds:
        height = ds.read(1)
    hard = np.zeros(canopy.shape, bool)
    for n in ("gravel", "asphalt", "water_bed"):
        hard |= w8[names.index(n)] > 0
    cells = np.argwhere(hard & (canopy >= MIN_TREE_M))[::5]
    tr = grid.transform

    def move(d):
        # with the crown module nothing is filled, so every seventh tree stands in for the leftover trees
        filled = [i for i, o in enumerate(d["origin"]) if o == "filled"]
        filled = filled or list(range(0, len(d["origin"]), 7))
        for i, (r, c) in zip(filled, cells, strict=False):
            d["east_m"][i] = tr.c + (c + 0.5) * tr.a
            d["north_m"][i] = tr.f + (r + 0.5) * tr.e
            d["height_m"][i] = float(canopy[r, c])
            d["ground_m"][i] = float(height[r, c])
    _change_trees(folder, move)


def filled_trees_dropped(folder: Path) -> None:
    # the fill that never ran. with the crown module few trees are filled, so every second crown is lost
    def drop(d):
        keep = [i for i, o in enumerate(d["origin"]) if o == "detected"]
        if len(keep) > 0.9 * len(d["origin"]):
            # the crown module fills little: a drop of only the leftover trees would hide inside the tolerance
            keep = list(range(0, len(d["origin"]), 2))
        for k in d:
            d[k] = [d[k][i] for i in keep]
    _change_trees(folder, drop)


def crown_radius_doubled(folder: Path) -> None:
    # a diameter written as the radius
    _change_trees(folder, lambda d: d.__setitem__("crown_radius_m", [r * 2 for r in d["crown_radius_m"]]))


def trees_csv_north_as_y(folder: Path) -> None:
    # unreal's y points south. writing north as +y mirrors the forest north to south
    _change_trees(folder, lambda d: None, north_sign=1.0)


def tree_species_reshuffled(folder: Path) -> None:
    # species drawn without the seed, as an unseeded random pick gives
    _change_trees(folder, lambda d: d.__setitem__("species", d["species"][1:] + d["species"][:1]))


def cliff_trunks_left_on_face(folder: Path) -> None:
    # every leaning tree's trunk written at its crown top again, as a writer that took the trunk from the old
    # x and y gives. the rule column still says moved and the lean agrees with the trunk, so the slope sees it
    def back(d):
        for i, (r, o) in enumerate(zip(d["rule"], d["origin"], strict=True)):
            if r == "n1_moved" and o == "detected":
                d["trunk_east_m"][i], d["trunk_north_m"][i] = d["east_m"][i], d["north_m"][i]
                d["lean_deg"][i], d["lean_toward_deg"][i] = 0.0, 0.0
    _change_trees(folder, back)


def understory_stem_on_road(folder: Path) -> None:
    # lane us: the golden table rebuilt with the understory on at a fifth of the stand table, then its first
    # stem moved onto a ribbon, water or a building, as a placement that ignored the blocked mask gives
    from site2sim.process.trees import UNDERSTORY, arrow_table
    from site2sim.validate.subject import SitePackage
    from site2sim.validate.tree_checks import blocked_cells, rebuild

    folder = Path(folder)
    pkg = SitePackage(folder)
    t = rebuild(pkg, pkg.request.seed, understory=True, understory_scale=0.2)
    d = arrow_table(t).drop_columns(["geometry"]).to_pydict()
    _, meta = _trees(folder)
    r, c = np.argwhere(blocked_cells(pkg))[0]
    tr = _surfaces(folder)[1].transform
    i = int(np.flatnonzero(t.origin == UNDERSTORY)[0])
    d["east_m"][i], d["north_m"][i] = tr.c + (c + 0.5) * tr.a, tr.f + (r + 0.5) * tr.e
    _write_trees(folder, d, meta)
    _edit_json(folder, MANIFEST, lambda m: m["trees"].update(understory={"on": True, **t.understory}))
    rehash(folder)


def understory_stem_on_cliff(folder: Path) -> None:
    # lane us: the golden table rebuilt with the understory on at a fifth of the stand table, then its first
    # stem moved onto a free cell steeper than the cliff rule's footing limit, as a placement that ignored
    # the slope gives
    from site2sim.process.nature_tuning import STABLE_SLOPE_MAX_DEG
    from site2sim.process.trees import UNDERSTORY, arrow_table
    from site2sim.validate.subject import SitePackage
    from site2sim.validate.tree_checks import blocked_cells, rebuild

    folder = Path(folder)
    pkg = SitePackage(folder)
    t = rebuild(pkg, pkg.request.seed, understory=True, understory_scale=0.2)
    d = arrow_table(t).drop_columns(["geometry"]).to_pydict()
    _, meta = _trees(folder)
    steep = (pkg.rasters["slope"][0] > STABLE_SLOPE_MAX_DEG) & ~blocked_cells(pkg)
    r, c = np.argwhere(steep)[0]
    tr = _surfaces(folder)[1].transform
    i = int(np.flatnonzero(t.origin == UNDERSTORY)[0])
    d["east_m"][i], d["north_m"][i] = tr.c + (c + 0.5) * tr.a, tr.f + (r + 0.5) * tr.e
    _write_trees(folder, d, meta)
    _edit_json(folder, MANIFEST, lambda m: m["trees"].update(understory={"on": True, **t.understory}))
    rehash(folder)


def trunk_offset_on(folder: Path):
    """lane tp: the golden table rebuilt with the trunk offset on and written as a true package, the table
    returned. not a fault by itself, the start of one."""
    from site2sim.package.manifest import trunk_offset_block
    from site2sim.process.trees import arrow_table
    from site2sim.validate.subject import SitePackage
    from site2sim.validate.tree_checks import rebuild

    folder = Path(folder)
    pkg = SitePackage(folder)
    t = rebuild(pkg, pkg.request.seed, trunk_offset=True, trunk_direction="downslope")
    d = arrow_table(t).drop_columns(["geometry"]).to_pydict()
    _, meta = _trees(folder)
    _write_trees(folder, d, meta)
    _edit_json(folder, MANIFEST, lambda m: m["trees"].update(trunk_offset=trunk_offset_block(t)))
    rehash(folder)
    return t


def trunk_offset_on_road(folder: Path) -> None:
    # lane tp: the trunk offset on, then its first offset base moved onto a ribbon, water or a building, as a
    # draw that ignored the blocked mask gives. its lean is worked again from the new base
    from site2sim.process import nature_cliffs
    from site2sim.process.trunk_offset import RULES
    from site2sim.validate.subject import SitePackage
    from site2sim.validate.tree_checks import blocked_cells

    folder = Path(folder)
    trunk_offset_on(folder)
    pkg = SitePackage(folder)
    blocked = blocked_cells(pkg)
    tr = _surfaces(folder)[1].transform

    def onto(d):
        i = next(k for k, r in enumerate(d["rule"]) if r in RULES)
        cells = np.argwhere(blocked)
        e, n = d["east_m"][i], d["north_m"][i]
        ce, cn = tr.c + (cells[:, 1] + 0.5) * tr.a, tr.f + (cells[:, 0] + 0.5) * tr.e
        k = int(np.argmin(np.hypot(ce - e, cn - n)))
        d["trunk_east_m"][i], d["trunk_north_m"][i] = float(ce[k]) + 0.25, float(cn[k]) + 0.25
        lean, toward = nature_cliffs.lean_of(d["trunk_east_m"][i], d["trunk_north_m"][i], e, n,
                                             d["height_m"][i])
        d["lean_deg"][i], d["lean_toward_deg"][i] = float(lean), float(toward)
    _change_trees(folder, onto)


def _change_raw_elevation(folder: Path, change, move=None) -> None:
    """change the raw elevation window, fix its record and build the package again from it.

    the mistake sits in the source, so the package agrees with itself and its raw window, and only a
    comparison with something the build did not use can see it. the folder must be named for the site.
    """
    from site2sim.process import run_process

    folder = Path(folder)
    req = parse_request(dict(read_json(folder / MANIFEST)["request"]))
    if folder.name != req.site_id:
        raise ValueError(f"a raw fault rebuilds the package, so the folder must be named {req.site_id}")
    rec_path = folder / "raw" / "elevation" / RECORD_NAME
    rec = read_json(rec_path)
    entry = rec["files"][0]
    p = rec_path.parent / entry["name"]
    with rasterio.open(p) as ds:
        profile, data = ds.profile, ds.read(1)
    good = data != profile["nodata"] if profile.get("nodata") is not None else np.isfinite(data)
    data = np.where(good, change(data), data).astype(data.dtype)
    if move is not None:
        profile["transform"] = move(profile["transform"])
    with rasterio.open(p, "w", **profile) as ds:
        ds.write(data, 1)
    entry.update(sha256=file_sha256(p), bytes=p.stat().st_size, data_sha256=array_sha256(data))
    write_json(rec_path, rec)
    run_process(req, root=folder.parent)


def heights_up_5m(folder: Path) -> None:
    _change_raw_elevation(folder, lambda d: d + 5.0)


def heights_in_feet(folder: Path) -> None:
    # feet read as metres the other way round: a metre source divided down, every height times 0.3048
    _change_raw_elevation(folder, lambda d: d * 0.3048)


def heights_moved_30m_east(folder: Path) -> None:
    # the source's grid origin 30 m off, about one reference cell: the whole terrain slides east
    _change_raw_elevation(folder, lambda d: d, lambda tr: Affine.translation(30.0, 0.0) * tr)


def geoid_left_out(folder: Path) -> None:
    # ellipsoid heights taken as heights above the datum: each is off by the geoid height there, the size
    # the reference record found at the site centre (about -34 m at the example site)
    m = read_json(Path(folder) / MANIFEST)
    ref = next(r for r in m["references"] if r["id"] == "ref_elevation")
    n = read_json(Path(folder) / ref["record"])["extra"]["geoid_at_centre"][m["frame"]["vertical_datum"]]
    _change_raw_elevation(folder, lambda d: d + n["geoid_m"])


def checkpoint_height_off(folder: Path) -> None:
    # one checkpoint 3 height steps high, as a z worked out from the float layer instead of the image gives
    folder = Path(folder)
    b = read_json(folder / BUILD_JSON)
    step = b["scale_cm"]["z"] / b["height_encoding"]["steps_per_scale"]

    def lift(d):
        d["heights"][0]["z_cm"] += 3 * step
    _edit_json(folder, b["checkpoints"]["file"], lift)
    rehash(folder)


def wet_png_flipped(folder: Path) -> None:
    # the wet image written upside down, as a writer that forgets the north-up row order gives
    p = Path(folder) / "unreal/wet.png"
    write_png8(p, np.flipud(read_png8(p)).copy())
    rehash(folder)


def wet_png_wrong_size(folder: Path) -> None:
    # the wet image one row and one column short of the paint layers, with build.json's size kept honest
    p = Path(folder) / "unreal/wet.png"
    img = read_png8(p)[:-1, :-1].copy()
    write_png8(p, img)
    _edit_json(folder, BUILD_JSON, lambda b: b["wet"].update(width=img.shape[1], height=img.shape[0]))
    rehash(folder)


def _cover_edit(folder: Path, change) -> None:
    """change(images) on the decoded cover images, written back, build.json's size and mean kept honest."""
    folder = Path(folder)
    block = read_json(folder / BUILD_JSON)["ground_cover"]
    paths = [folder / f["file"] for f in block["files"]]
    images = [read_rgba8(p) for p in paths]
    images = change(images) or images
    for p, img in zip(paths, images, strict=True):
        write_rgba8(p, img)

    def sync(b):
        for f, img in zip(b["ground_cover"]["files"], images, strict=True):
            f.update(width=img.shape[1], height=img.shape[0])
        covers = unpack(images, [g["group"] for g in b["ground_cover"]["groups"]])
        for g in b["ground_cover"]["groups"]:
            g.update(group_stats(covers[g["group"]]))
    _edit_json(folder, BUILD_JSON, sync)
    rehash(folder)


def cover_png_flipped(folder: Path) -> None:
    # the cover images written upside down, as a writer that forgets the north-up row order gives
    _cover_edit(folder, lambda ims: [np.flipud(i).copy() for i in ims])


def cover_png_wrong_size(folder: Path) -> None:
    # the cover images one row and one column short of the paint layers, with build.json's size kept honest
    _cover_edit(folder, lambda ims: [i[:-1, :-1].copy() for i in ims])


def cover_outside_bound(folder: Path) -> None:
    # a group with cover on ground its paint layers do not hold, as a writer that drops the bound gives
    folder = Path(folder)
    b = read_json(folder / BUILD_JSON)
    layers = next(g["layers"] for g in b["ground_cover"]["groups"] if g["group"] == "lawn")
    weights = sum(read_png8(folder / p["file"]).astype(np.int32)
                  for p in b["paint_layers"] if p["name"] in layers)

    def fill(images):
        images[0][..., 0][weights == 0] = 200

    _cover_edit(folder, fill)


def cover_group_blank(folder: Path) -> None:
    # a group that never fires, a factor of 0 where it should be 1
    def blank(images):
        images[0][..., 2] = 0

    _cover_edit(folder, blank)


def _height_of(folder: Path) -> np.ndarray:
    lay = next(x for x in read_json(Path(folder) / MANIFEST)["layers"] if x["id"] == "height")
    with rasterio.open(Path(folder) / lay["file"]) as ds:
        return ds.read(1)


def cliff_foot_above_wall(folder: Path) -> None:
    # a cliff foot value on the highest ground of the site, as a writer that forgets the "lower than" rule
    # gives: nothing there is lower than a cliff cell
    h = _height_of(folder)
    r, c = np.unravel_index(int(np.argmax(h)), h.shape)

    def poke(d, tr):
        d = d.copy()
        d[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2] = 1.0
        return d, tr
    _rewrite_layer(folder, "cliff_foot", poke)
    _set_stats(folder, "cliff_foot")
    rehash(folder)


def channel_outside_bound(folder: Path) -> None:
    # a channel on every cell, as a writer that drops the bound of the mapped lines gives: it invents streams
    _rewrite_layer(folder, "channel", lambda d, tr: (np.ones_like(d), tr))
    _set_stats(folder, "channel")
    rehash(folder)


def cover_class_without_date(folder: Path) -> None:
    # an enabled plant class with no published date, in build.json and in site.json alike
    folder = Path(folder)

    def drop(b):
        next(c for c in b["ground_cover"]["classes"] if c["class"] == "lady_fern")["published"] = None
    _edit_json(folder, BUILD_JSON, drop)
    m = read_json(folder / MANIFEST)
    b = read_json(folder / BUILD_JSON)
    m["ground_cover"] = ground_cover_block(b["ground_cover"], b["paint_layers"])
    write_json(folder / MANIFEST, m)
    rehash(folder)


def cover_densities_x1000(folder: Path) -> None:
    # every plant class a thousand times denser, a unit mix-up between per m2 and per 100 m2 or worse
    def dense(b):
        for c in b["ground_cover"]["classes"]:
            c["density_per_m2"] *= 1000
            c["expected_count"] = {k: (None if v is None else v * 1000)
                                   for k, v in c["expected_count"].items()}
    _edit_json(folder, BUILD_JSON, dense)
    rehash(folder)


def start_at_origin(folder: Path) -> None:
    # the player start left at the engine origin, under the terrain, as a build file without it gives
    _edit_json(folder, BUILD_JSON, lambda b: b["start"]["location_cm"].update(x=0.0, y=0.0, z=0.0))
    rehash(folder)


def surface_on_wrong_layer(folder: Path) -> None:
    # grass and asphalt swap surfaces, as a writer that zips the table with the layers out of order gives.
    # build.json and site.json still agree with each other, only the table says it is wrong
    folder = Path(folder)

    def swap(b):
        by = {p["name"]: p for p in b["paint_layers"]}
        by["grass"]["surface"], by["asphalt"]["surface"] = by["asphalt"]["surface"], by["grass"]["surface"]
    _edit_json(folder, BUILD_JSON, swap)
    m = read_json(folder / MANIFEST)
    m["ground_materials"] = ground_materials_block(read_json(folder / BUILD_JSON)["paint_layers"])
    write_json(folder / MANIFEST, m)
    rehash(folder)


def scatter_on_wrong_layer(folder: Path) -> None:
    # the lady fern put on the water bed, as a writer that mixes up the layer names gives. build.json and
    # site.json still agree with each other, only the scatter table says it is wrong
    folder = Path(folder)

    def move(b):
        next(c for c in b["scatter"]["classes"] if c["class"] == "lady_fern")["layers"] = ["water_bed"]
    _edit_json(folder, BUILD_JSON, move)
    m = read_json(folder / MANIFEST)
    m["scatter_assets"] = scatter_assets_block(read_json(folder / BUILD_JSON)["scatter"])
    write_json(folder / MANIFEST, m)
    rehash(folder)


def tree_base_raised_5m(folder: Path) -> None:
    # every tree's base 5 m up, as a writer that reads the ground in metres where the column is centimetres
    # or adds the height of the nearest canopy gives. the variant, the scale and the old columns are true
    folder = Path(folder)
    lines = (folder / TREES_CSV).read_text(encoding="utf-8").splitlines()
    head = lines[0].split(",")
    i = head.index("base_z_cm")
    out = [lines[0]]
    for line in lines[1:]:
        f = line.split(",")
        f[i] = f"{float(f[i]) + 500.0:.1f}"
        out.append(",".join(f))
    (folder / TREES_CSV).write_bytes(("\n".join(out) + "\n").encode("utf-8"))
    rehash(folder)


def layer_dropped(folder: Path) -> None:
    # a writer that forgot a whole layer: the file and every manifest line that names it are gone, so the
    # package agrees with itself and only the request says what is missing
    folder = Path(folder)
    m = read_json(folder / MANIFEST)
    m["layers"] = [lay for lay in m["layers"] if lay["id"] != "canopy"]
    prov = m.get("provenance", {})
    for k in ("inputs", "outputs"):
        prov[k] = [e for e in prov.get(k, []) if e["file"] != "layers/canopy.tif"]
    write_json(folder / MANIFEST, m)
    (folder / "layers" / "canopy.tif").unlink()
    rehash(folder)


FAULTS = [
    Fault("half_cell_shift", "pixel centre taken for pixel corner, a wrong grid origin", ("layer.grid",),
          half_cell_shift),
    Fault("license_blanked", "a source whose terms were not carried over", ("layers.attribution",),
          license_blanked),
    Fault("one_byte_changed", "a file changed after the manifest listed it", ("files.hashes",),
          one_byte_changed),
    Fault("lat_lon_swapped", "axis order", ("raw.belongs_to_request", "frame.matches_request"),
          lat_lon_swapped),
    Fault("height_image_flipped", "a wrong flip, north to south", ("unreal.height_roundtrip",),
          height_image_flipped),
    Fault("manifest_block_missing", "a writer that forgot a block", ("manifest.schema",),
          manifest_block_missing),
    Fault("empty_cell", "a hole in the height layer", ("height.values",), empty_cell),
    Fault("location_at_corner", "the landscape placed on the raster corner, not the first vertex",
          ("unreal.build_matches",), location_at_corner),
    Fault("z_scale_off_10pct", "a wrong height encoding", ("unreal.height_roundtrip", "unreal.build_matches"),
          z_scale_off),
    Fault("canopy_half_cell_shift", "pixel centre taken for pixel corner on a layer that is not height",
          ("layer.grid",), canopy_half_cell_shift),
    Fault("canopy_in_cm", "canopy heights in centimetres", ("canopy.values",), canopy_in_cm),
    Fault("slope_in_percent", "slope as percent rise instead of degrees", ("slope.values",),
          slope_in_percent),
    Fault("imagery_blank", "a black fill where the image should be", ("imagery.values",), imagery_blank),
    Fault("class_code_unknown", "a class code the source's table does not have", ("classes.codes",),
          class_code_unknown),
    Fault("vector_outside_square", "a vector feature off the site, a frame mix-up or a missing clip",
          ("vectors.geometry",), vector_outside_square),
    Fault("vector_invalid", "a self-crossing polygon", ("vectors.geometry",), vector_invalid),
    Fault("attribution_source_dropped", "a source left out of ATTRIBUTION.md", ("attribution.file",),
          attribution_source_dropped),
    Fault("weights_off_by_one", "a cell whose weights sum to 256, a seam in the engine",
          ("ground.weights_sum",), weights_off_by_one),
    Fault("forest_floor_emptied", "a surface rule that never fires", ("ground.surfaces_present",),
          forest_floor_emptied),
    Fault("paint_layer_flipped", "a paint image flipped north to south", ("unreal.paint_layers",),
          paint_layer_flipped),
    Fault("tree_outside_square", "a tree off the site", ("trees.placement",), tree_outside_square),
    Fault("trees_duplicated", "a tree written twice", ("trees.placement",), trees_duplicated),
    Fault("tree_origin_blanked", "the detected or filled mark lost", ("trees.placement",),
          tree_origin_blanked),
    Fault("tree_height_doubled", "tree heights that do not come from the canopy", ("trees.heights",),
          tree_height_doubled),
    Fault("filled_trees_on_road", "filled trees dropped on a road or the lake", ("trees.filled_clear",),
          filled_trees_on_road),
    Fault("filled_trees_dropped", "a fill that never ran, or half the crowns lost", ("trees.density",),
          filled_trees_dropped),
    Fault("crown_radius_doubled", "a crown diameter written as its radius", ("trees.crowns",),
          crown_radius_doubled),
    Fault("trees_csv_north_as_y", "north written as unreal +y, a mirrored forest", ("unreal.trees_csv",),
          trees_csv_north_as_y),
    Fault("tree_species_reshuffled", "species not drawn from the seed", ("trees.seeded",),
          tree_species_reshuffled),
    Fault("cliff_trunks_left_on_face", "trunks the cliff rule moved written back on the cliff face",
          ("trees.cliffs",), cliff_trunks_left_on_face),
    Fault("understory_stem_on_road", "an understory stem placed on a ribbon, water or a building",
          ("trees.understory",), understory_stem_on_road),
    Fault("understory_stem_on_cliff", "an understory stem placed on ground steeper than the cliff rule's "
          "footing limit", ("trees.understory",), understory_stem_on_cliff),
    Fault("trunk_offset_on_road", "an offset trunk base placed on a ribbon, water or a building",
          ("trees.trunk_offset",), trunk_offset_on_road),
    Fault("checkpoint_height_off", "a checkpoint height that is not the image's", ("unreal.checkpoints",),
          checkpoint_height_off),
    Fault("wet_png_flipped", "the wet image upside down", ("unreal.wet",), wet_png_flipped),
    Fault("wet_png_wrong_size", "the wet image off the paint layers' size", ("unreal.wet",),
          wet_png_wrong_size),
    Fault("cover_png_flipped", "the cover images upside down", ("unreal.cover",), cover_png_flipped),
    Fault("cover_png_wrong_size", "the cover images off the paint layers' size", ("unreal.cover",),
          cover_png_wrong_size),
    Fault("cover_outside_bound", "cover on ground the paint layers do not hold", ("unreal.cover_bound",),
          cover_outside_bound),
    Fault("cover_group_blank", "a plant group that never shows", ("unreal.cover_shows",), cover_group_blank),
    Fault("cliff_foot_above_wall", "a cliff foot value on ground above the wall", ("scores.cliff_foot",),
          cliff_foot_above_wall),
    Fault("channel_outside_bound", "a channel far from any mapped line", ("scores.channel",),
          channel_outside_bound),
    Fault("cover_class_without_date", "an enabled plant class with no published date",
          ("unreal.cover_classes",), cover_class_without_date),
    Fault("cover_densities_x1000", "plant densities a thousand times too high", ("unreal.cover_cap",),
          cover_densities_x1000),
    Fault("start_at_origin", "a player start under the ground", ("unreal.build_matches",), start_at_origin),
    Fault("surface_on_wrong_layer", "two layers' surfaces swapped, roads that look like grass",
          ("unreal.surfaces",), surface_on_wrong_layer),
    Fault("scatter_on_wrong_layer", "ferns put on the water bed, a layer name mixed up",
          ("unreal.scatter",), scatter_on_wrong_layer),
    Fault("tree_base_raised_5m", "every tree stands 5 m above the ground it should sink into",
          ("unreal.trees",), tree_base_raised_5m),
    Fault("layer_dropped", "a whole layer the request names left out of the package", ("layers.complete",),
          layer_dropped),
    Fault("anchor_offset_half_pitch", "a world anchor's offset that is not the grid's own middle",
          ("frame.anchor",), anchor_offset_half_pitch, "anchored"),
    Fault("heights_up_5m", "a wrong vertical reference", ("terrain.v1_bias",), heights_up_5m, "open_ground"),
    Fault("heights_in_feet", "feet read as metres", ("terrain.v1_bias", "terrain.v1_rmse"), heights_in_feet,
          "open_ground"),
    Fault("geoid_left_out", "ellipsoid heights taken as heights above sea level", ("terrain.v1_bias",),
          geoid_left_out, "open_ground"),
    Fault("heights_moved_30m_east", "a wrong grid origin in the source, about one reference cell",
          ("terrain.v1_shift",), heights_moved_30m_east, "open_ground"),
]

def imagery_moved_3_cells(folder: Path) -> None:
    # the image's content 3 cells east on a correct grid, as a wrong origin upstream of the warp gives
    _rewrite_layer(folder, "imagery", lambda d, tr: (np.roll(d, 3, axis=-1), tr))
    rehash(folder)


def vectors_rotated_2deg(folder: Path) -> None:
    # every mapped feature turned 2 degrees about the site centre, as grid north taken for true north gives
    folder = Path(folder)
    for v in read_json(folder / MANIFEST).get("vectors", []):
        p = folder / v["file"]
        t = pq.read_table(p)
        geoms = shapely.from_wkb(t.column("geometry").to_numpy(zero_copy_only=False))
        turned = [affinity.rotate(g, 2.0, origin=(0.0, 0.0)) for g in geoms]
        wkb = pa.array([shapely.to_wkb(g, byte_order=1) for g in turned], pa.binary())
        t = t.set_column(t.column_names.index("geometry"), t.schema.field("geometry"), wkb)
        pq.write_table(t, p, compression=VECTOR_COMPRESSION)
    rehash(folder)


# rung v2's faults, run by hand on a copy of the real site: the golden gorge has no mapped feature and no
# water inside its square, so no v2 pair there has anything to move. listed in NOT_CAUGHT with the result
BY_HAND = {"imagery_moved_3_cells": imagery_moved_3_cells, "vectors_rotated_2deg": vectors_rotated_2deg}

# faults this step knows it does not catch with a gating check, and where they will be. the v2 measure
# itself is proven in the gate on a synthetic road site (test_pairs.py): the 3 cell move reads 3.0 m and
# the 2 degree turn puts the quarters 17.9 m apart. what is missing is a gating pair and a gate fixture
# with a mapped road
NOT_CAUGHT = {
    "imagery_moved_3_cells": (
        "by hand on the example site the roads pair moves from -1.6 to -4.6 m east and the canopy pair "
        "from +0.5 to -2.5 m. on the synthetic road site in the gate it moves by -3.0 m. both pairs are "
        "measured and do not gate, and the gorge has no mapped road"),
    "vectors_rotated_2deg": (
        "by hand on the example site the roads pair turns weak (sharpness 5.5 to 2.1, every quarter "
        "weak), so it says no result. on the synthetic road site in the gate the four quarters stay sharp "
        "and sit 17.9 m apart, over the 10 m limit, but the pair does not gate. vectors.geometry goes red "
        "only because the turn runs after the clip"),
    "canopy_shifted_3_cells": "a layer's data moved on a correct grid: registration.canopy_ndvi measures it "
                              "but does not gate yet (rung V2)",
    "vectors_left_in_lon_lat": "lon/lat numbers like (-82.5, 39.4) sit inside a 1 km square in metres, so "
                               "the geometry check passes them. rung V2, streams against the terrain's low "
                               "lines",
}


def by_id(fault_id: str) -> Fault:
    for f in FAULTS:
        if f.id == fault_id:
            return f
    if fault_id in BY_HAND:
        return Fault(fault_id, "a rung v2 fault run by hand", (), BY_HAND[fault_id], "by_hand")
    raise KeyError(f"no fault {fault_id!r}, known: {[f.id for f in FAULTS]}")


def inject(src: Path, dst: Path, fault_id: str) -> Path:
    """copy the package at src to dst and apply one fault to the copy. src is never touched."""
    shutil.copytree(src, dst)
    by_id(fault_id).apply(Path(dst))
    return Path(dst)
