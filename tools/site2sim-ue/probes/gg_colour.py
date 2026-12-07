"""lane gg part f: the tile's colour against the surface under it, outside the engine. pure and tested.

a base colour capture (linear rgb floats, rows top down) at a pose over flat ground at z 0. ground_distance
gives each pixel's distance to where its ray meets the ground, band keeps the pixels inside a distance range,
stats gives the region's mean colour as CIELAB (the mean taken in linear light, as the asset kit does) and its
spread (how far the pixels' own Lab colours sit from their mean, the leaf to leaf variation). next_tint is one
step of the loop that brings a tint toward a target colour.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fab-kit"))
import fkmeasure  # noqa: E402

HERE = Path(__file__).resolve().parent


def tuning():
    return json.loads((HERE / "gg_colour.json").read_text(encoding="utf-8"))


def ground_distance(z_cm, pitch_deg, hfov_deg, w, h):
    """per pixel, the distance in cm from a camera z_cm over flat ground to where the pixel's ray meets it.
    pitch is negative looking down, the horizontal field of view spans w. rays at or over the horizon get
    inf. yaw does not change a distance over flat ground."""
    t = math.tan(math.radians(hfov_deg) / 2)
    u = (2 * (np.arange(w) + 0.5) / w - 1) * t
    v = (1 - 2 * (np.arange(h) + 0.5) / h) * t * h / w
    p = math.radians(pitch_deg)
    # the ray in (forward along the ground, right, up), the view's forward and up turned by the pitch
    fz, uz = math.sin(p), math.cos(p)
    fh, uh = math.cos(p), -math.sin(p)
    dz = fz + v[:, None] * uz + 0 * u[None, :]
    dh = fh + v[:, None] * uh + 0 * u[None, :]
    length = np.sqrt(dz ** 2 + dh ** 2 + u[None, :] ** 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(dz < 0, -z_cm / dz, np.inf)
    return s * length


def band(dist, lo_cm, hi_cm):
    return (dist >= lo_cm) & (dist <= hi_cm)


def lab_pixels(rgb):
    """linear rgb pixels (..., 3) to CIELAB, the asset kit's conversion done per pixel."""
    a = np.clip(np.asarray(rgb, dtype=np.float64), 0.0, None)
    xyz = np.einsum("ij,...j->...i", fkmeasure.RGB2XYZ, a) / fkmeasure.D65
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def stats(rgb, mask):
    """the region's mean linear rgb, its mean as Lab, the spread (root mean square Lab distance of its pixels
    from their mean Lab) and the pixel count."""
    px = np.asarray(rgb, dtype=np.float64)[..., :3][mask]
    if not len(px):
        raise ValueError("the region holds no pixels")
    mean = px.mean(axis=0)
    labs = lab_pixels(px)
    spread = float(np.sqrt(((labs - labs.mean(axis=0)) ** 2).sum(axis=1).mean()))
    lab = fkmeasure.linear_rgb_to_lab(mean)
    return {"rgb": [round(float(x), 5) for x in mean], "lab": [round(float(x), 2) for x in lab],
            "spread": round(spread, 2), "n": int(mask.sum())}


def cover(rgb, bare, mask, tol=2.0):
    """part g: the share of the region's ground the tiles hide. a pixel is covered when its Lab is more than
    tol from the same pixel of the bare surface's capture at the same pose (base colour has no light, so a
    bare pixel reads the same both times)."""
    a = np.asarray(rgb, dtype=np.float64)[..., :3][mask]
    b = np.asarray(bare, dtype=np.float64)[..., :3][mask]
    if not len(a):
        raise ValueError("the region holds no pixels")
    d = np.sqrt(((lab_pixels(a) - lab_pixels(b)) ** 2).sum(axis=-1))
    return round(float((d > tol).mean()), 4)


def gap(a, b):
    """CIEDE2000 between two regions' mean colours (stats rows)."""
    return round(fkmeasure.delta_e(a["lab"], b["lab"]), 2)


def next_tint(history, target, lo=0.01, hi=2.0):
    """the next tint, per channel, from history [(tint rgb, measured mean rgb), ...] toward target rgb. one
    point: the tint scaled by target over measured (the measure taken as the tint times a colour). two or
    more: the secant through the last two, which also covers the part of the region the tint does not reach
    (the surface between the leaves). a flat or backward secant falls back to the scaling. clamped to lo..hi.
    """
    out = []
    for c in range(3):
        t2, m2 = history[-1][0][c], history[-1][1][c]
        nxt = t2 * target[c] / m2 if m2 > 0 else t2
        if len(history) > 1:
            t1, m1 = history[-2][0][c], history[-2][1][c]
            if t2 != t1 and (m2 - m1) / (t2 - t1) > 1e-6:
                nxt = t2 + (target[c] - m2) / ((m2 - m1) / (t2 - t1))
        out.append(round(min(hi, max(lo, nxt)), 4))
    return out


def read_capture(path, w, h):
    """a capture written by gg_probe.base_colour: raw float32 rgb rows top down."""
    return np.fromfile(path, dtype=np.float32).reshape(h, w, 3)


def tint_rule(neutral, surface_rgb, tile_rgb):
    """with a multiply tint, the tint that brings the tile's mean onto the surface's in one step: the neutral
    value times the surface's mean linear colour over the tile's, per channel."""
    return [round(neutral * s / t, 4) for s, t in zip(surface_rgb, tile_rgb, strict=True)]


def pull_rule(surface_rgb, tile_rgb, w):
    """part h: the hue pull's inputs from two measured mean linear colours. unit is the surface's colour
    scaled to luminance 1 (w the luminance weights), so Y * unit is a grey of luminance Y in the surface's
    hue. gain is the surface's luminance over the tile's, the one step that lands the lightness."""
    ys = float(np.dot(surface_rgb, w))
    yt = float(np.dot(tile_rgb, w))
    return {"target": [round(float(x), 5) for x in surface_rgb],
            "unit": [round(float(x) / ys, 4) for x in surface_rgb], "gain": round(ys / yt, 4)}


def pull(base, k, unit, gain, w):
    """part h: the shader's hue pull on linear colours (..., 3), lerp(base, Y * unit, k) * gain with Y the
    pixel's own luminance. each pixel keeps its light and dark, and its colour moves toward unit by k."""
    b = np.asarray(base, dtype=np.float64)
    y = b @ np.asarray(w, dtype=np.float64)
    return (b + (y[..., None] * np.asarray(unit, dtype=np.float64) - b) * k) * gain


def distance_k(depth_cm, near_cm, far_cm, k):
    """part h2: the pull by distance, k * saturate((depth - near) / (far - near)) as the shader does it. 0 up
    to near, k from far on, a straight ramp between. depth is the pixel's depth along the view axis."""
    if far_cm <= near_cm:
        raise ValueError(f"far ({far_cm}) must be past near ({near_cm})")
    return k * np.clip((np.asarray(depth_cm, dtype=np.float64) - near_cm) / (far_cm - near_cm), 0.0, 1.0)


def pick_k(rows, targets, gap_max):
    """part h: the lowest k whose reads at every pose meet the mix targets with a mean gap at or under
    gap_max, else None. rows are [{"k", "reads": {pose: {"gap", "mix"}}}]. the lowest keeps the most of the
    leaves' own variety."""
    ok = [r["k"] for r in rows
          if all(v["gap"] <= gap_max and mix_ok(v["mix"], targets) for v in r["reads"].values())]
    return min(ok) if ok else None


def between_k(rows, pick):
    """part h: the one extra k worth a try, halfway between the pick and the highest tried k under it, so it
    could only lower the pick. None without a pick or with nothing tried under it."""
    under = [r["k"] for r in rows if pick is not None and r["k"] < pick]
    return round((max(under) + pick) / 2, 4) if under else None


def to_srgb8(rgb):
    """linear rgb floats to 8 bit sRGB, to look at a capture."""
    a = np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0)
    s = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    return np.round(s * 255).astype(np.uint8)


def luminance(image):
    """an 8 bit sRGB frame's mean linear luminance (Rec. 709 weights)."""
    r, g, b = fkmeasure.mean_linear_rgb(image)
    return float(0.2126 * r + 0.7152 * g + 0.0722 * b)


def ev_step(ev100, y_at_ev, y_want, max_stops=None):
    """the ev100 that brings a frame of mean luminance y_at_ev (taken at ev100) to y_want: one stop per
    doubling, a higher ev100 is a darker frame. the tone curve is not linear at its ends, so a step can be
    held to max_stops and repeated."""
    step = math.log2(max(y_at_ev, 1e-9) / y_want)
    if max_stops is not None:
        step = max(-max_stops, min(max_stops, step))
    return round(ev100 + step, 3)


def sky_ratio(before, after, share):
    """part h: the mean 8 bit value of the top share of rows of the after frame over the before frame's. the
    sky is the part the grass cannot change, so a ratio off 1 is a different exposure."""
    rows = max(1, int(before.shape[0] * share))
    return round(float(np.asarray(after)[:rows].mean() / np.asarray(before)[:rows].mean()), 4)


def exposure_held(ratio, tol):
    return abs(ratio - 1.0) <= tol


def unheld(rows):
    """part h: over route rows that hold "exposure_pairs" {pose: {"ratio", "exposure_held"}}, the number of
    pairs and the unheld ones as (route, pose, ratio)."""
    pairs = [(r["name"], p, v) for r in rows for p, v in r.get("exposure_pairs", {}).items()]
    return len(pairs), [(n, p, v["ratio"]) for n, p, v in pairs if not v["exposure_held"]]


def _hist(vals, lo, hi, step):
    """a normalised histogram of vals (n, d) with bins of step from lo to hi, values outside go in the end
    bins."""
    n = round((hi - lo) / step)
    idx = np.clip(np.floor((np.asarray(vals, dtype=np.float64) - lo) / step).astype(int), 0, n - 1)
    flat = np.ravel_multi_index(idx.T, (n,) * idx.shape[1])
    return np.bincount(flat, minlength=n ** idx.shape[1]) / len(flat)


def mix_overlap(lab_a, lab_b, t):
    """part h: how much two regions' colour mixes share, from their pixels' Lab (n, 3). hue is the overlap
    of the a,b histograms, light the overlap of the L histograms. an overlap is the sum of the per bin
    minimum, 1 for the same mix and 0 for none shared. two means can match while the mixes do not."""
    m = t["mix"]
    out = {}
    for key, cols, lo, hi, step in (("hue", [1, 2], *m["ab_range"], m["ab_bin"]),
                                    ("light", [0], *m["l_range"], m["l_bin"])):
        ha = _hist(np.asarray(lab_a)[:, cols], lo, hi, step)
        hb = _hist(np.asarray(lab_b)[:, cols], lo, hi, step)
        out[key] = round(float(np.minimum(ha, hb).sum()), 4)
    return out


def mix_ok(mix, targets):
    """a mix reading meets the targets when hue and light are each at or over theirs."""
    return all(mix[k] >= v for k, v in targets.items())


def region_lab(rgb, mask):
    """the Lab of a region's pixels, (n, 3), from a linear capture."""
    return lab_pixels(np.asarray(rgb, dtype=np.float64)[..., :3][mask])


def dark_share(image, mask, frac):
    """part h: the share of the masked pixels of an 8 bit lit frame whose luminance is under frac of the
    masked pixels' median luminance, the holes under the pile."""
    s = np.asarray(image, dtype=np.float64)[..., :3] / 255.0
    lin = np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
    y = (lin @ np.array([0.2126, 0.7152, 0.0722]))[mask]
    if not len(y):
        raise ValueError("the region holds no pixels")
    return round(float((y < frac * np.median(y)).mean()), 4)


def ev_to_send(ev, t=None):
    """the exposure to send the verify kit. the kit reads 0 as keep the level's own, so a held value whose
    size is under the offset (0.0 included) goes as the offset. None stays None, others are unchanged."""
    if ev is None:
        return None
    off = (t or tuning())["ev_offset"]
    return off if abs(ev) < off else ev


def band_cm(name, t=None, near=None):
    """a band's (lo, hi) in cm from the tuning row. a route's own band_m (metres) wins for the near band."""
    m = near if (name == "near" and near) else (t or tuning())["bands_m"][name]
    return m[0] * 100, m[1] * 100


def far_stats(rgb, dist, t=None):
    """the far band's stats over a capture, with its pixel count marked thin under far_thin_px. a band with
    no pixels reads n 0 and thin."""
    t = t or tuning()
    mask = band(dist, *band_cm("far", t))
    n = int(mask.sum())
    got = stats(rgb, mask) if n else {"n": 0}
    return {**got, "thin": n < t["far_thin_px"]}


def judge_band(rgb, bare, mask, t=None):
    """one band's read against the bare surface's capture at the same pose: stats, mean gap, mix and cover,
    from the same two captures."""
    t = t or tuning()
    n = int(mask.sum())
    if not n:
        return {"n": 0, "thin": True}
    a, b = stats(rgb, mask), stats(bare, mask)
    mix = mix_overlap(region_lab(rgb, mask), region_lab(bare, mask), t)
    return {**a, "gap": gap(a, b), "mix": {**mix, "ok": mix_ok(mix, t["mix_targets"])},
            "cover": cover(rgb, bare, mask), "thin": n < t["far_thin_px"]}
