"""the page text: html pieces from the manifest and the report file, and the template fill.
every number shown is read from the two json files, never made up here."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

from site2sim.report import style
from site2sim.report import tuning as T

TEMPLATE = Path(__file__).with_name("template.html")


def num(v) -> str:
    """a number as the json holds it, so the page and the file agree digit for digit."""
    return json.dumps(v)


def value_text(v, nested: bool = False) -> str:
    """a measured value for display: floats rounded to a few digits, the file keeps all of them.
    null is a dash, a dict is key: value pairs (braced when inside another value), a list is bracketed."""
    if v is None:
        return "\u2014"
    if isinstance(v, dict):
        body = ", ".join(f"{k}: {value_text(x, True)}" for k, x in v.items())
        return "{" + body + "}" if nested else body
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(value_text(x, True) for x in v) + "]"
    if isinstance(v, str):
        return v
    return json.dumps(style.display_number(v))


def short(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def gradient_css(stops) -> str:
    parts = [f"rgb({r},{g},{b}) {t * 100:g}%" for t, r, g, b in stops]
    return "linear-gradient(to right, " + ", ".join(parts) + ")"


def ramp_legend(stops, lo, hi, units: str | None) -> str:
    u = f" {escape(units)}" if units else ""
    return (
        f'<div class="bar" style="background:{gradient_css(stops)}"></div>'
        f'<div class="range"><span>{short(lo)}{u}</span><span>{short(hi)}{u}</span></div>'
    )


def class_legend(rows: list[tuple[int, str, str, str]]) -> str:
    items = "".join(
        f'<li><i style="background:{c}"></i><span>{code} {escape(name)}</span><em>{share}</em></li>'
        for code, name, c, share in rows
    )
    return f'<ul class="classes">{items}</ul>'


def facts_html(m: dict, height: dict | None, report: dict | None = None) -> str:
    req, fr = m["request"], m["frame"]
    rows = [
        ("site", m["site_id"]),
        ("centre", f"{num(req['centre']['lat'])}, {num(req['centre']['lon'])}"),
        ("radius", f"{num(req['radius_m'])} m"),
        ("grid", f"{fr['grid']['width']} x {fr['grid']['height']} cells at {num(fr['pitch_m'])} m"),
        ("vertical datum", str(fr.get("vertical_datum"))),
        ("package format", m["schema_version"]),
    ]
    if height and height.get("stats"):
        s = height["stats"]
        rows.insert(3, ("height", f"{short(s['min'])} to {short(s['max'])} m"))
        rows.insert(4, ("relief", f"{short(s['max'] - s['min'])} m"))
    op = (height or {}).get("datum_operation")
    if op:
        acc = op.get("accuracy_m")
        step = next((s["name"] for s in op.get("steps", []) if s.get("accuracy_m") == acc), None)
        rows.append(("datum step", f"{step or op.get('description', '')}, stated accuracy {num(acc)} m"))
    by_id = {x["id"]: x for x in m["layers"]}
    if "imagery" in by_id and by_id["imagery"].get("source", {}).get("release"):
        rows.append(("imagery date", str(by_id["imagery"]["source"]["release"])))
    if "canopy" in by_id and by_id["canopy"].get("source", {}).get("name"):
        rows.append(("canopy source", str(by_id["canopy"]["source"]["name"])))
    rows += ground_tree_rows(m, report)
    reg = registration_line(report)
    if reg:
        rows.append(("registration", reg))
    return "".join(f"<tr><th>{escape(k)}</th><td>{escape(v)}</td></tr>" for k, v in rows)


def ground_tree_rows(m: dict, report: dict | None) -> list[tuple[str, str]]:
    """tree counts and density, and the share of each ground surface, as the manifest and report hold them."""
    rows: list[tuple[str, str]] = []
    g, t = m.get("ground"), m.get("trees")
    if isinstance(g, dict):
        for sf in g.get("surfaces") or []:
            if isinstance(sf, dict) and isinstance(sf.get("share"), (int, float)):
                rows.append((f"ground, {sf.get('name', sf.get('id'))}", style.share_percent(sf["share"])))
    if isinstance(t, dict) and "count" in t:
        c = t.get("counts") or {}
        bits = f"{num(t['count'])} trees"
        if "detected" in c and "filled" in c:
            bits += f", {num(c['detected'])} detected and {num(c['filled'])} filled"
        stand = next((c2 for c2 in (report or {}).get("checks", []) if c2.get("id") == "trees.stand"), None)
        sm = stand.get("measured") if stand and isinstance(stand.get("measured"), dict) else {}
        if "total_per_ha" in sm and "canopy_ha" in sm:
            dens, ha = value_text(sm["total_per_ha"]), value_text(sm["canopy_ha"])
            bits += f", {dens} per hectare of canopy ({ha} ha)"
        rows.append(("trees", bits))
    return rows


def registration_line(report: dict | None) -> str | None:
    """the canopy against imagery shift in one plain line, from the report's own measured value."""
    for c in (report or {}).get("checks", []):
        v = c.get("measured")
        if c["id"].startswith("registration.") and isinstance(v, dict) and "east_m" in v and "north_m" in v:
            d = style.display_number
            state = {True: "within its limit", False: "over its starting value", None: "not run"}[c["passed"]]
            gate = "" if c["stage"] == "gating" else ", measured only"
            return (f"{c['id']}: best match at a shift of {d(v['east_m'])} m east and {d(v['north_m'])} m "
                    f"north ({d(v['shift_cells'])} cells), {state}{gate}")
    return None


def checks_html(report: dict) -> tuple[str, str]:
    s = report["summary"]
    # a verdict that passes with a failed measured check is shown as a pass with a note, not as a failure
    note = " warn" if s.get("other_failed") else ""
    verdict = f'<p class="verdict {escape(str(s["verdict"]).lower())}{note}">{escape(s["line"])}</p>'
    rows = []
    for c in report["checks"]:
        gating = c["stage"] == "gating"
        mark = {True: "pass", False: "fail" if gating else "over", None: "skip"}[c["passed"]]
        word = {True: "pass", False: "FAIL" if gating else "measured, over its starting value",
                None: "not run"}[c["passed"]]
        unit = f" {escape(c['unit'])}" if c.get("unit") else ""
        rows.append(
            f'<tr class="{mark}"><td>{escape(c["id"])}</td><td>{escape(c["rule"])}</td>'
            f'<td class="measured">{escape(value_text(c["measured"]))}{unit}</td>'
            f'<td class="threshold">{escape(value_text(c["threshold"]))}</td>'
            f"<td>{escape(c['stage'])}</td><td>{word}</td></tr>"
        )
    return verdict, "".join(rows)


def sources_html(m: dict) -> str:
    seen: dict[tuple, dict] = {}
    for lay in [*m["layers"], *m.get("vectors", [])]:
        s = lay.get("source") or {}
        key = (s.get("name"), s.get("license"), s.get("credit"))
        seen.setdefault(key, {"s": s, "layers": []})["layers"].append(lay["id"])
    out = []
    for item in seen.values():
        s = item["s"]
        bits = [
            ("layers", ", ".join(item["layers"])),
            ("release", s.get("release")),
            ("license", s.get("license")),
            ("license text", s.get("license_url")),
            ("credit", s.get("credit")),
            ("accuracy", s.get("accuracy")),
        ]
        dl = "".join(f"<dt>{k}</dt><dd>{escape(str(v))}</dd>" for k, v in bits if v)
        out.append(f"<section><h3>{escape(str(s.get('name', 'unnamed source')))}</h3><dl>{dl}</dl></section>")
    return "".join(out)


def stack_rank(kind_key: str) -> int:
    return T.STACK_ORDER.index(kind_key) if kind_key in T.STACK_ORDER else 0


def layer_row_html(lay: dict) -> str:
    lid = escape(lay["id"])
    if lay["pic"] is None and lay["svg"] is None:
        return (f'<li class="nopic" data-layer="{lid}"><b>{escape(lay["label"])}</b>'
                f' <span class="why">no picture: {escape(lay["why"])}</span></li>')
    chk = " checked" if lay["on"] else ""
    return (
        f'<li data-layer="{lid}"><label><input type="checkbox" class="vis" data-id="{lid}"{chk}> '
        f'<b>{escape(lay["label"])}</b></label>'
        f'<input type="range" class="op" data-id="{lid}" min="0" max="100" value="{lay["opacity"]}" '
        f'aria-label="opacity of {escape(lay["label"])}">'
        f'<div class="legend">{lay["legend"]}</div></li>'
    )


def layer_rows_html(layers: list[dict]) -> str:
    # pictures first, top of the stack first, then the vector files in manifest order
    ordered = [x for x in sorted(layers, key=lambda x: -x["z"]) if x["kind"] != "vector"]
    ordered += [x for x in layers if x["kind"] == "vector"]
    rows, groups = [], {}
    for lay in ordered:
        g = lay.get("group")
        if g:
            if g not in groups:
                groups[g] = []
                rows.append(groups[g])  # the group sits where its first member would
                groups[g].append(g)
            groups[g].append(layer_row_html(lay))
        else:
            rows.append(layer_row_html(lay))
    out = []
    for r in rows:
        if isinstance(r, list):
            label, members = r[0], r[1:]
            out.append(f'<li class="group"><details><summary>{escape(label)} ({len(members)}, off by default)'
                       f'</summary><ul>{"".join(members)}</ul></details></li>')
        else:
            out.append(r)
    return "".join(out)


def build_page(*, title: str, made: str, layers: list[dict], box: dict, radius: float, lattice: dict,
               facts: str, verdict: str, checks: str, sources: str, vector_svg: str) -> str:
    imgs = "".join(
        f'<img id="pic-{escape(x["id"])}"{" class=soft" if x.get("soft") else ""} src="{escape(x["pic"])}" '
        f'alt="{escape(x["label"])}" '
        f'style="z-index:{x["z"]};{"" if x["on"] else "display:none;"}opacity:{x["opacity"] / 100:g}">'
        for x in layers if x["pic"]
    )
    data = {
        "grid": box, "radius": radius, "lattice": lattice,
        "layers": [{"id": x["id"], "z": x["z"], "on": x["on"], "opacity": x["opacity"],
                    "vector": x["svg"] is not None} for x in layers if x["pic"] or x["svg"] is not None],
    }
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    text = TEMPLATE.read_text(encoding="utf-8")
    fill = {
        "TITLE": escape(title), "MADE": escape(made), "DATA": blob, "IMAGES": imgs,
        "VECTORS": vector_svg, "LAYERS": layer_rows_html(layers), "FACTS": facts, "VERDICT": verdict,
        "CHECKS": checks, "SOURCES": sources,
        "W": str(box["w"]), "H": str(box["h"]),
    }
    for k, v in fill.items():
        text = text.replace(f"@@{k}@@", v)
    return text


def vector_group(lay: dict, paths: dict[str, str], colour: str, outline: bool = False) -> str:
    inner = ""
    if paths["polygons"]:
        inner += f'<path class="{"po" if outline else "pg"}" d="{paths["polygons"]}"/>'
    if paths["lines"]:
        inner += f'<path class="ln" d="{paths["lines"]}"/>'
    if paths["points"]:
        inner += f'<path class="pt" d="{paths["points"]}"/>'
    return (
        f'<g id="pic-{escape(lay["id"])}" style="--c:{colour};{"" if lay["on"] else "display:none;"}'
        f'opacity:{lay["opacity"] / 100:g}">{inner}</g>'
    )


def vector_legend(colour: str, kept: int, raw: int | None = None) -> str:
    more = f" of {raw} before the clip" if raw is not None else ""
    return f'<ul class="classes"><li><i style="background:{colour}"></i>{kept} kept{more}</li></ul>'

