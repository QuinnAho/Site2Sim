"""the realism read: sets a rendered frame beside real photos of the same kind of view and ranks where the
frame falls outside the photos' range. pure numpy plus a CLI. no unreal.

every image is 8 bit sRGB resized to 960 px wide. luma is Rec. 709 on the sRGB values (0 to 255). linear
luma is that luma with the sRGB curve undone (luma / 255 through the curve), floored at 1e-4.
a view tag picks the ground band: the lowest 40 percent of rows for interior_eye, low_oblique and gorge,
the whole image for nadir and floor_close. hue is a plain number line in the bands and gaps (a circular mean
only inside one image), fine while the photos' hues sit away from the 0/360 seam.

usage: python rl_read.py --ref <dir> --frame <file>=<view> [--frame ...] --out <dir>
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

WIDTH = 960
VIEWS = ("interior_eye", "low_oblique", "nadir", "floor_close", "gorge")
FULL_GROUND_VIEWS = ("nadir", "floor_close")
GROUND_FRAC = 0.4
MIN_PHOTOS = 3
BLACK_BELOW = 10.0
CLIP_ABOVE = 245.0
LIN_FLOOR = 1e-4
DARK_V = 0.08
GREEN_HUE = (65.0, 170.0)
BROWN_HUE = (15.0, 50.0)
SAT_COLOURED = 0.18
SAT_NEUTRAL = 0.12
ROW_BANDS = {"bottom": (0.6, 1.0), "mid": (0.3, 0.6), "top": (0.0, 0.3)}
TEX_FAR = (0.4, 0.6)   # share of height measured up from the bottom
TEX_NEAR = (0.0, 0.2)
OTSU_BINS = 256
FLOOR_FRACTION = 0.05
# each measure's natural range, the gap's spread floor is FLOOR_FRACTION of it
NATURAL_RANGE = {
    "black_share": 1.0, "clip_share": 1.0, "range_stops": 16.0,
    "sun_share": 1.0, "sun_shade_stops": 8.0, "sun_split": 1.0,
    "green_bottom": 1.0, "green_mid": 1.0, "green_top": 1.0,
    "brown_bottom": 1.0, "neutral_bottom": 1.0,
    "ground_sat": 1.0, "ground_hue": 360.0, "dark_lift": 255.0, "texture_far_over_near": 4.0,
}
MEASURES = tuple(NATURAL_RANGE)
SHEET_W = 480
SHEET_COLS = 3
SHEET_MAX_PHOTOS = 5
LABEL_H = 22


def spread_floor(measure):
    return FLOOR_FRACTION * NATURAL_RANGE[measure]


def load_rgb(path):
    """8 bit rgb array (h, w, 3) resized to WIDTH wide."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.width != WIDTH:
        im = im.resize((WIDTH, max(1, round(im.height * WIDTH / im.width))), Image.LANCZOS)
    return np.asarray(im, dtype=np.uint8)


def luma(rgb):
    a = np.asarray(rgb, dtype=np.float64)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def srgb_to_linear(v01):
    v = np.asarray(v01, dtype=np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def linear_luma(y):
    return np.maximum(srgb_to_linear(np.asarray(y) / 255.0), LIN_FLOOR)


def hsv(rgb):
    """h in degrees 0 to 360, s and v in 0 to 1."""
    a = np.asarray(rgb, dtype=np.float64) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    v = a.max(-1)
    d = v - a.min(-1)
    s = np.where(v > 0, d / np.where(v > 0, v, 1), 0.0)
    dd = np.where(d > 0, d, 1)
    h = np.where(v == r, ((g - b) / dd) % 6, np.where(v == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60.0
    h = np.where(d > 0, h, 0.0)
    return h, s, v


def rows_of(h, frac):
    return int(round(frac[0] * h)), int(round(frac[1] * h))


def ground_rows(h, view):
    if view in FULL_GROUND_VIEWS:
        return 0, h
    return rows_of(h, (1 - GROUND_FRAC, 1.0))


def otsu_split(x):
    """split a 1d sample in two classes by Otsu on a histogram. returns (upper class share, stops between
    the class medians, between class variance over total variance)."""
    x = np.asarray(x, dtype=np.float64).ravel()
    if x.size == 0 or x.max() == x.min():
        return 0.0, 0.0, 0.0
    lo, hi = x.min(), x.max()
    idx = np.minimum(((x - lo) / (hi - lo) * OTSU_BINS).astype(int), OTSU_BINS - 1)
    cnt = np.bincount(idx, minlength=OTSU_BINS).astype(np.float64)
    sm = np.bincount(idx, weights=x, minlength=OTSU_BINS)
    w0 = np.cumsum(cnt)[:-1]
    w1 = x.size - w0
    s0 = np.cumsum(sm)[:-1]
    s1 = sm.sum() - s0
    with np.errstate(divide="ignore", invalid="ignore"):
        m0, m1 = s0 / w0, s1 / w1
        between = np.where((w0 > 0) & (w1 > 0), w0 * w1 * (m0 - m1) ** 2, -1.0)
    t = int(np.argmax(between))
    upper = idx > t
    total = x.var()
    if total <= 0 or not upper.any() or upper.all():
        return 0.0, 0.0, 0.0
    a, b = x[~upper], x[upper]
    p = b.size / x.size
    split = p * (1 - p) * (b.mean() - a.mean()) ** 2 / total
    return float(p), float(np.median(b) - np.median(a)), float(split)


def circ_mean_deg(h):
    r = np.radians(np.asarray(h, dtype=np.float64))
    return float(np.degrees(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360.0)


def laplacian_abs(y):
    p = np.pad(y, 1, mode="edge")
    return np.abs(4 * p[1:-1, 1:-1] - p[:-2, 1:-1] - p[2:, 1:-1] - p[1:-1, :-2] - p[1:-1, 2:])


def measure(rgb, view):
    """every measure for one 8 bit rgb image (h, w, 3). None where a measure has no pixels to read."""
    if view not in VIEWS:
        raise ValueError(f"unknown view {view!r}")
    rgb = np.asarray(rgb)
    h = rgb.shape[0]
    y = luma(rgb)
    lin = linear_luma(y)
    out = {}
    out["black_share"] = float((y < BLACK_BELOW).mean())
    out["clip_share"] = float((y > CLIP_ABOVE).mean())
    p05, p95 = np.percentile(lin, [5, 95])
    out["range_stops"] = float(np.log2(p95 / p05))

    g0, g1 = ground_rows(h, view)
    sun, stops, split = otsu_split(np.log2(lin[g0:g1]))
    out["sun_share"], out["sun_shade_stops"], out["sun_split"] = sun, stops, split

    hue, sat, val = hsv(rgb)
    dark = val < DARK_V
    live = ~dark
    green = live & (hue >= GREEN_HUE[0]) & (hue <= GREEN_HUE[1]) & (sat >= SAT_COLOURED)
    brown = live & (hue >= BROWN_HUE[0]) & (hue <= BROWN_HUE[1]) & (sat >= SAT_COLOURED)
    neutral = live & (sat < SAT_NEUTRAL)
    for name, frac in ROW_BANDS.items():
        a, b = rows_of(h, frac)
        out["green_" + name] = float(green[a:b].mean()) if b > a else None
    a, b = rows_of(h, ROW_BANDS["bottom"])
    out["brown_bottom"] = float(brown[a:b].mean())
    out["neutral_bottom"] = float(neutral[a:b].mean())

    gl, gs, gh = live[g0:g1], sat[g0:g1], hue[g0:g1]
    out["ground_sat"] = float(gs[gl].mean()) if gl.any() else None
    col = gl & (gs >= SAT_NEUTRAL)
    out["ground_hue"] = circ_mean_deg(gh[col]) if col.any() else None

    bands = np.array_split(np.arange(h), 5)
    p02 = [float(np.percentile(y[b], 2)) for b in bands]
    out["dark_lift"] = p02[1] - p02[4]

    lap = laplacian_abs(y)
    fa, fb = rows_of(h, (1 - TEX_FAR[1], 1 - TEX_FAR[0]))
    na, nb = rows_of(h, (1 - TEX_NEAR[1], 1 - TEX_NEAR[0]))
    far, near = float(lap[fa:fb].mean()), float(lap[na:nb].mean())
    out["texture_far_over_near"] = far / near if near > 0 else None
    return out


def bands(rows):
    """rows: list of measure dicts for one view's photos. per measure min, q25, median, q75, max, or None
    (no band) when under MIN_PHOTOS photos read it."""
    out = {}
    for m in MEASURES:
        v = [r[m] for r in rows if r.get(m) is not None]
        if len(rows) < MIN_PHOTOS or len(v) < MIN_PHOTOS:
            out[m] = None
            continue
        q = np.percentile(v, [0, 25, 50, 75, 100])
        out[m] = {"min": float(q[0]), "q25": float(q[1]), "median": float(q[2]),
                  "q75": float(q[3]), "max": float(q[4])}
    return out


def gap(measure_name, value, band):
    """(value - median) over the larger of the photos' IQR and the measure's floor. plus outside."""
    spread = max(band["q75"] - band["q25"], spread_floor(measure_name))
    return (value - band["median"]) / spread, bool(value < band["min"] or value > band["max"])


def rank(values, band_set):
    """gaps for one frame's measures against a view's bands, largest absolute gap first."""
    rows = []
    for m in MEASURES:
        b, v = band_set.get(m), values.get(m)
        if b is None or v is None:
            continue
        g, outside = gap(m, v, b)
        rows.append({"measure": m, "value": v, "median": b["median"], "min": b["min"], "max": b["max"],
                     "gap": g, "outside": outside})
    rows.sort(key=lambda r: -abs(r["gap"]))
    return rows


def _fmt(x):
    return "n/a" if x is None else f"{x:.3f}"


def render_md(frames):
    lines = ["# realism read", ""]
    for f in frames:
        lines += [f"## {f['file']} ({f['view']})", "", f"photos in this view: {f['photos']}", ""]
        if f["bands"] is None:
            lines += [f"no band: under {MIN_PHOTOS} photos for this view", ""]
            continue
        lines += ["| measure | frame | photos median | photos min to max | gap | outside |",
                  "|---|---|---|---|---|---|"]
        for r in f["ranked"]:
            out = "yes" if r["outside"] else "no"
            lines.append(f"| {r['measure']} | {_fmt(r['value'])} | {_fmt(r['median'])} | "
                         f"{_fmt(r['min'])} to {_fmt(r['max'])} | {r['gap']:+.2f} | {out} |")
        lines.append("")
    return "\n".join(lines)


def contact_sheet(frame_paths, photo_paths, out_path):
    from PIL import Image, ImageDraw
    items = [Path(p) for p in list(frame_paths) + list(photo_paths)[:SHEET_MAX_PHOTOS]]
    tiles = []
    for p in items:
        im = Image.open(p).convert("RGB")
        th = max(1, round(im.height * SHEET_W / im.width))
        tiles.append((p.name, im.resize((SHEET_W, th), Image.LANCZOS)))
    rowh = max(t.height for _, t in tiles) + LABEL_H
    rows = (len(tiles) + SHEET_COLS - 1) // SHEET_COLS
    sheet = Image.new("RGB", (SHEET_W * SHEET_COLS, rowh * rows), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for i, (name, t) in enumerate(tiles):
        x, y = (i % SHEET_COLS) * SHEET_W, (i // SHEET_COLS) * rowh
        sheet.paste(t, (x, y))
        d.text((x + 4, y + t.height + 4), name, fill=(235, 235, 235))
    sheet.save(out_path)


def run(ref_dir, frames, out_dir):
    """frames: list of (path, view). writes read.json, read.md and one contact sheet per view."""
    ref_dir, out_dir = Path(ref_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = json.loads((ref_dir / "sources.json").read_text(encoding="utf-8"))
    photos = {}
    for s in sources:
        p = ref_dir / s["file"]
        if s.get("view") in VIEWS and p.is_file():
            photos.setdefault(s["view"], []).append(p)
    photo_vals = {v: {p.name: measure(load_rgb(p), v) for p in ps} for v, ps in photos.items()}
    view_bands = {v: (bands(list(photo_vals[v].values())) if v in photo_vals else None) for v in VIEWS}
    for v in VIEWS:
        if v in photo_vals and len(photo_vals[v]) < MIN_PHOTOS:
            view_bands[v] = None
    result = {"photos": photo_vals, "bands": view_bands, "frames": []}
    for path, view in frames:
        path = Path(path)
        vals = measure(load_rgb(path), view)
        b = view_bands.get(view)
        ranked = rank(vals, b) if b is not None else []
        result["frames"].append({"file": path.name, "path": str(path), "view": view, "values": vals,
                                 "photos": len(photo_vals.get(view, {})), "bands": b, "ranked": ranked})
    (out_dir / "read.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out_dir / "read.md").write_text(render_md(result["frames"]), encoding="utf-8")
    for view in sorted({v for _, v in frames}):
        mine = [p for p, v in frames if v == view]
        contact_sheet(mine, photos.get(view, []), out_dir / f"contact_{view}.png")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--frame", action="append", required=True, help="file=view")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    frames = []
    for f in a.frame:
        path, _, view = f.rpartition("=")
        if view not in VIEWS:
            ap.error("view must be one of " + ", ".join(VIEWS))
        frames.append((path, view))
    run(a.ref, frames, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
