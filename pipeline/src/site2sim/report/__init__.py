"""report: one self-contained page for a site package, with a picture per layer beside it.

it reads site.json and validation/report.json and the layer files, and writes <site>/report/.
nothing else in the package is touched.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import rasterio

from site2sim.frames.site_frame import SiteFrame, site_to_geo
from site2sim.package import MANIFEST, REPORT, inside, read_json
from site2sim.report import page, style
from site2sim.report import tuning as T
from site2sim.report.pictures import (
    PictureTooBig,
    check_size,
    class_picture,
    height_picture,
    imagery_pictures,
    ramp_picture,
    tree_pictures,
    weight_picture,
)
from site2sim.report.vectors import read_vector

OUT_DIR = "report"
PAGE = "index.html"


class ReportError(Exception):
    pass


@dataclass
class Result:
    page: Path
    files: list[tuple[str, int]]
    layers: list[tuple[str, str]]  # id, kind or "no picture"


def safe_name(s: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", s.lower()).strip("_") or "layer"


def class_table(folder: Path, entry: dict) -> dict[int, dict]:
    for k in T.CLASS_TABLE_KEYS:
        if k in entry:
            val = entry[k]
            if isinstance(val, dict) and "file" in val:  # 0.2.0: a file beside the layer, {"classes": {...}}
                val = read_json(inside(folder, val["file"])).get("classes", {})
            t = style.parse_class_table(val)
            if t:
                return t
    side = inside(folder, entry["file"]).with_suffix(".json")
    if side.exists():
        t = style.parse_class_table(read_json(side))
        if t:
            return t
    side = side.with_suffix(".csv")
    if side.exists():
        with side.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.reader(f) if len(r) >= 2 and r[0].strip().lstrip("-").isdigit()]
        return style.parse_class_table(rows)
    return {}


def stats_range(entry: dict, key_lo="min", key_hi="max"):
    s = entry.get("stats") or {}
    if key_lo in s and key_hi in s:
        return float(s[key_lo]), float(s[key_hi])
    return None


def raster_shape(path: Path) -> tuple[int, str, int, int]:
    with rasterio.open(path) as ds:
        return ds.count, ds.dtypes[0], ds.width, ds.height


def make_layers(site: Path, m: dict, box: dict) -> tuple[list[dict], list[tuple[str, bytes]]]:
    """every manifest layer to a page layer. a layer with no picture says why."""
    layers: list[dict] = []
    blobs: list[tuple[str, bytes]] = []
    vec_index = 0

    def add(entry, lid, label, kind_key, pic, legend, vec=None, why="", group=None, soft=False):
        layers.append({"group": group, "soft": soft,
            "id": lid, "label": label, "pic": pic, "svg": True if vec else None, "vec": vec, "legend": legend,
            "kind": kind_key, "z": 0, "on": False, "opacity": 100, "why": why, "src": entry["id"],
        })

    # vectors sit in their own list in 0.2.0, and may sit among the layers in an older shape
    entries = list(m["layers"]) + list(m.get("vectors", []))
    for entry in entries:
        lid = safe_name(entry["id"])
        if not entry.get("file"):
            add(entry, lid, entry["id"], "none", None, "", why="the manifest gives it no file")
            continue
        if entry.get("kind") not in (None, "raster", "vector"):
            why = f"kind {entry['kind']!r} is not one this page knows"
            add(entry, lid, entry["id"], "none", None, "", why=why)
            continue
        path = inside(site, entry["file"])
        if not path.is_file():
            raise ReportError(f"layer {entry['id']!r} lists {entry['file']} but the file is missing")
        units = entry.get("units")
        try:
            if style.is_vector_entry(entry):
                colour = style.vector_colour(vec_index)
                vec_index += 1
                feats = entry.get("features") or {}
                if feats.get("kept") == 0:
                    add(entry, lid, entry["id"], "vector", None, "", why="no feature inside the site square")
                    continue
                paths, count = read_vector(path)
                legend = page.vector_legend(colour, feats.get("kept", count), feats.get("raw"))
                add(entry, lid, f"{entry['id']}, {feats.get('kept', count)}", "vector", None, legend,
                    vec=(paths, colour, entry["id"] in T.VECTOR_OUTLINE_ONLY))
                layers[-1]["on"] = entry["id"] in T.VECTOR_DEFAULT_ON
                continue
            count, dtype, w, h = raster_shape(path)
            if (w, h) != (box["w"], box["h"]):
                why = f"its size {w} x {h} is not the grid {box['w']} x {box['h']}"
                add(entry, lid, entry["id"], "none", None, "", why=why)
                continue
            table = class_table(site, entry) if count == 1 else {}
            kind = style.classify_layer(entry, count, dtype, has_table=bool(table))
            if kind == "height":
                lo, hi = stats_range(entry) or (0.0, 1.0)
                blobs.append((f"{lid}.png", height_picture(path, lo, hi, box["pitch"])))
                legend = page.ramp_legend(T.RELIEF_TINT, lo, hi, units)
                add(entry, lid, f"{entry['id']} (shaded relief)", "height", f"{lid}.png", legend)
            elif kind == "ramp":
                lo, hi = stats_range(entry) or (0.0, 1.0)
                name = style.ramp_name(entry)
                blobs.append((f"{lid}.png", ramp_picture(path, lo, hi, name)))
                legend = page.ramp_legend(T.RAMPS[name], lo, hi, units)
                add(entry, lid, entry["id"], "ramp", f"{lid}.png", legend)
            elif kind == "class":
                with rasterio.open(path) as ds:
                    cells = ds.read(1)
                codes, counts = np.unique(cells, return_counts=True)
                rows = []
                for c, n in sorted(zip(codes.tolist(), counts.tolist(), strict=True), key=lambda r: -r[1]):
                    row = table.get(c, {"name": "not in the table", "colour": None})
                    name = row["name"] if row["name"] is not None else "not named by the source"
                    colour = style.class_colour(c, row["colour"])
                    rows.append((c, name, colour, style.share_text(n, cells.size)))
                colours = {c: col for c, _n, col, _s in rows}
                blobs.append((f"{lid}.png", class_picture(cells, colours)))
                add(entry, lid, entry["id"], "class", f"{lid}.png", page.class_legend(rows))
            elif kind == "imagery":
                true, ir = imagery_pictures(path)
                blobs.append((f"{lid}_true.jpg", true))
                label = f"{entry['id']} (true colour)"
                add(entry, f"{lid}_true", label, "imagery_true", f"{lid}_true.jpg", "")
                if ir is not None:
                    blobs.append((f"{lid}_ir.jpg", ir))
                    add(entry, f"{lid}_ir", f"{entry['id']} (infrared colour)", "imagery_ir", f"{lid}_ir.jpg",
                        "near infrared as red, red as green, green as blue")
            else:
                add(entry, lid, entry["id"], "none", None, "",
                    why=f"{count} band(s) of {dtype} is not a kind this page knows")
        except PictureTooBig:
            raise
        except (OSError, ValueError, rasterio.errors.RasterioError) as e:
            raise ReportError(f"layer {entry['id']!r}: cannot read {entry['file']}: {e}") from e
    ground_layers(site, m, box, add, blobs)
    tree_layers(site, m, box, add, blobs)
    # stack order and the first layer in the height slot starts visible
    for lay in layers:
        lay["z"] = page.stack_rank(lay["kind"]) + 1
    first = next((x for x in layers if x["kind"] == "height"), next((x for x in layers if x["pic"]), None))
    if first:
        first["on"] = True

    return layers, blobs


def sentence(v) -> str:
    return page.escape(v) if isinstance(v, str) else ""


def ground_layers(site: Path, m: dict, box: dict, add, blobs) -> None:
    """the strongest surface per cell as one layer, and each surface's weight as its own, off by default."""
    g = m.get("ground")
    if not isinstance(g, dict):
        return
    table = style.parse_class_table(m.get("classes"))
    surfaces = [s for s in g.get("surfaces") or [] if isinstance(s, dict) and s.get("file")]
    meth = f'<p class="meth">{sentence(g.get("method"))}</p>' if g.get("method") else ""

    def colour_of(sf):
        t = table.get(sf.get("id"), {})
        return style.class_colour(sf.get("id") or 0, t.get("colour"))

    cl = g.get("class_layer")
    if isinstance(cl, dict) and cl.get("file"):
        path = inside(site, cl["file"])
        if not path.is_file():
            raise ReportError(f"ground class layer lists {cl['file']} but the file is missing")
        with rasterio.open(path) as ds:
            cells = ds.read(1)
        if cells.shape != (box["h"], box["w"]):
            add(cl | {"id": T.GROUND_ID}, T.GROUND_ID, T.GROUND_LABEL, "none", None, "",
                why=f"its size {cells.shape[1]} x {cells.shape[0]} is not the grid {box['w']} x {box['h']}")
        else:
            colours = {}
            for c in np.unique(cells).tolist():
                if c:
                    colours[c] = style.class_colour(c, table.get(c, {}).get("colour"))
            blobs.append((f"{T.GROUND_ID}.png", class_picture(cells, colours)))
            rows = [(s["id"], s.get("name", str(s["id"])), colour_of(s), style.share_percent(s["share"]))
                    for s in sorted((s for s in surfaces if isinstance(s.get("share"), (int, float))),
                                    key=lambda s: -s["share"])]
            add({"id": T.GROUND_ID}, T.GROUND_ID, T.GROUND_LABEL, "ground_class", f"{T.GROUND_ID}.png",
                meth + page.class_legend(rows))
    for s in surfaces:
        path = inside(site, s["file"])
        if not path.is_file():
            raise ReportError(f"ground surface {s.get('name')!r} lists {s['file']} but the file is missing")
        lid = safe_name(f"surface_{s.get('name', s.get('id'))}")
        with rasterio.open(path) as ds:
            ok = (ds.width, ds.height) == (box["w"], box["h"]) and ds.count == 1
        label = f"{s.get('name', s.get('id'))} weight"
        if not ok:
            add({"id": lid}, lid, label, "none", None, "", why="its size is not the grid")
            continue
        blobs.append((f"{lid}.png", weight_picture(path, colour_of(s))))
        share = style.share_percent(s["share"]) if isinstance(s.get("share"), (int, float)) else ""
        add({"id": lid}, lid, label, "ground_weight", f"{lid}.png",
            f'<ul class="classes"><li><i style="background:{colour_of(s)}"></i>'
            f'<span>opacity is the weight, 0 to 255</span><em>{share}</em></li></ul>',
            group=T.WEIGHTS_GROUP_LABEL)


def tree_layers(site: Path, m: dict, box: dict, add, blobs) -> None:
    """detected and filled trees as two transparent pictures with a dot each, sized by the crown."""
    t = m.get("trees")
    if not isinstance(t, dict) or not t.get("file"):
        return
    path = inside(site, t["file"])
    if not path.is_file():
        raise ReportError(f"trees lists {t['file']} but the file is missing")
    try:
        pics = tree_pictures(path, box)
    except (OSError, ValueError, KeyError) as e:
        raise ReportError(f"trees: cannot read {t['file']}: {e}") from e
    # one sentence covers both origins, so it is shown once
    meth = f'<p class="meth">{sentence(t.get("method"))}</p>' if t.get("method") else ""
    seed = f", seed {page.num(t['seed'])}" if "seed" in t else ""
    said = t.get("counts") if isinstance(t.get("counts"), dict) else {}
    for origin, (png, n) in pics.items():
        lid = f"trees_{origin}"
        differs = origin in said and said[origin] != n
        note = f" (the manifest says {page.num(said[origin])})" if differs else ""
        swatch = f'<i style="background:{T.TREE_COLOURS[origin]}"></i>'
        legend = (f'{meth if origin == "detected" else ""}<ul class="classes"><li>{swatch}'
                  f"<span>{origin}, dot sized by crown{escape_text(seed)}</span>"
                  f"<em>{n}{escape_text(note)}</em></li></ul>")
        blobs.append((f"{lid}.png", png))
        label = f"{T.TREE_LABELS[origin]}, {n}"
        add({"id": lid}, lid, label, f"trees_{origin}", f"{lid}.png", legend, soft=True)


def escape_text(s: str) -> str:
    return page.escape(s)


def run_report(site: Path, now: datetime | None = None) -> Result:
    site = Path(site)
    if not (site / MANIFEST).is_file():
        raise ReportError(f"no {MANIFEST} in {site}")
    if not inside(site, REPORT).is_file():
        raise ReportError(f"no {REPORT} in {site}: run validate first")
    m = read_json(site / MANIFEST)
    report = read_json(site / REPORT)
    g = m["frame"]["grid"]
    box = style.grid_box(g["transform"], g["width"], g["height"])
    layers, blobs = make_layers(site, m, box)
    # a picture over the limit stops the run before anything is written
    for name, b in blobs:
        check_size(name, b)
    vec_groups = "".join(page.vector_group(x, *x["vec"]) for x in layers if x["vec"])

    frame = SiteFrame(m["frame"]["origin"]["lat"], m["frame"]["origin"]["lon"])
    lattice = style.latlon_lattice(frame, box, T.LATLON_LATTICE, site_to_geo)
    height_id = next((x["src"] for x in layers if x["kind"] == "height"), None)
    height = next((e for e in m["layers"] if e["id"] == height_id), None)
    # (facts read the report too, for the registration line)
    verdict, checks = page.checks_html(report)
    stamp = (now or datetime.now(UTC)).strftime("%Y-%m-%d %H:%M UTC")
    html = page.build_page(
        title=f"{m['site_id']} site report", made=f"made {stamp}", layers=layers, box=box,
        radius=m["request"]["radius_m"], lattice=lattice, verdict=verdict,
        facts=page.facts_html(m, height, report),
        checks=checks, sources=page.sources_html(m) + page.references_html(m), vector_svg=vec_groups,
        validation=page.validation_html(report),
    )
    out = site / OUT_DIR
    out.mkdir(exist_ok=True)
    # keep only pictures this run wrote
    for old in out.iterdir():
        if old.is_file():
            old.unlink()
    files = []
    for name, b in blobs:
        (out / name).write_bytes(b)
        files.append((name, len(b)))
    html_bytes = html.encode("utf-8")
    (out / PAGE).write_bytes(html_bytes)
    files.append((PAGE, len(html_bytes)))
    kinds = [(x["id"], x["kind"] if (x["pic"] or x["svg"] is not None) else "no picture") for x in layers]
    return Result(out / PAGE, files, kinds)

