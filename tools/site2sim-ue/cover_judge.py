"""the cover judge, outside the engine: instances held to a cover map (lane gp step 3 part 2).

a cover map is a vertex grid of 0 to 1 (row 0 the landscape's first row, engine y min), one per plant group.
the engine reads it the way the grass system and PCG's Get Texture Data both do: bilinear between the
vertices, so a vertex's cover reaches one quad around it. two rules, both pure:

  zero   no instance stands where the map reads 0. read bilinearly, that is a cell whose four corner
         vertices are all 0
  count  a group's instances are density x the summed cover x one quad's area, give or take the larger of a
         share of it and a few instances. the engine keeps a candidate when its cover beats a random draw,
         so the kept share is the cover

the fixture's verdict (`fixture` below) also runs each rule against the map flipped top to bottom, which has
to fail: the true FAIL that shows the rule can see a flipped read.
    python cover_judge.py fixture <fixture dir> <dump.json>
    python cover_judge.py frames <fixture dir> <frames.json>   (straight-down frames, blobs read first)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scatter_judge import sample  # noqa: E402


def cover_at(grid: np.ndarray, pts: np.ndarray, origin_cm, quad_cm: float) -> np.ndarray:
    """the map read bilinearly at engine places (x, y in cm). nan off the grid."""
    pts = np.asarray(pts, float).reshape(-1, 3)
    return sample(grid, pts[:, 0], pts[:, 1], origin_cm, quad_cm)


def zero_hits(grid, pts, origin_cm, quad_cm) -> int:
    """instances where the map reads 0, or off the map."""
    c = cover_at(grid, pts, origin_cm, quad_cm)
    return int((~(c > 0)).sum())


def summed_cover(grid: np.ndarray, origin_cm, quad_cm: float, box_cm=None) -> float:
    """the sum of the map's vertices, inside box_cm (x0, x1, y0, y1) when given."""
    if box_cm is None:
        return float(grid.sum())
    h, w = grid.shape
    xs = origin_cm[0] + np.arange(w) * quad_cm
    ys = origin_cm[1] + np.arange(h) * quad_cm
    cols = (xs >= box_cm[0]) & (xs <= box_cm[1])
    rows = (ys >= box_cm[2]) & (ys <= box_cm[3])
    return float(grid[np.ix_(rows, cols)].sum())


def expected_count(grid, density_per_m2: float, origin_cm, quad_cm: float, box_cm=None) -> float:
    return density_per_m2 * summed_cover(grid, origin_cm, quad_cm, box_cm) * (quad_cm / 100.0) ** 2


def count_fail(name: str, n: int, want: float, tolerance: float, slack_min: float) -> str | None:
    slack = max(tolerance * want, slack_min)
    if abs(n - want) > slack:
        return f"{name}: {n} instances, want {want:.0f} give or take {slack:.0f}"
    return None


def group_fails(name, pts, grid, density_per_m2, origin_cm, quad_cm, tolerance, slack_min, box_cm=None):
    """both rules on one group's instances. returns (fails, facts)."""
    pts = np.asarray(pts, float).reshape(-1, 3)
    zero = zero_hits(grid, pts, origin_cm, quad_cm) if len(pts) else 0
    want = expected_count(grid, density_per_m2, origin_cm, quad_cm, box_cm)
    fails = []
    if zero:
        fails.append(f"{name}: {zero} of {len(pts)} stand where the cover is 0")
    c = count_fail(name, len(pts), want, tolerance, slack_min)
    if c:
        fails.append(c)
    return fails, {"instances": len(pts), "want": round(want, 1), "zero_hits": zero}


def cover_box(grid: np.ndarray, origin_cm, quad_cm: float):
    """(x0, x1, y0, y1) in world cm around the vertices whose cover is over 0, None when there are none."""
    rows, cols = np.nonzero(grid > 0)
    if not len(rows):
        return None
    return (origin_cm[0] + cols.min() * quad_cm, origin_cm[0] + cols.max() * quad_cm,
            origin_cm[1] + rows.min() * quad_cm, origin_cm[1] + rows.max() * quad_cm)


def box_fail(name: str, box, want, tol_cm: float) -> str | None:
    """each edge of the seen box within tol_cm of the map's box. the grass reads the map bilinearly
    (LandscapeGrass.cpp, the weight is lerped between the four vertices), so its cover reaches one quad past
    the last vertex of cover, plus the reach of the blade itself."""
    if box is None or want is None:
        return None if box is None and want is None else f"{name}: seen {box}, want {want}"
    off = np.abs(np.asarray(box, float) - np.asarray(want, float))
    if off.max() > tol_cm:
        return (f"{name}: grass box x {box[0]:.0f} to {box[1]:.0f}, y {box[2]:.0f} to {box[3]:.0f} cm, "
                f"the map's x {want[0]:.0f} to {want[1]:.0f}, y {want[2]:.0f} to {want[3]:.0f}, "
                f"off by {off.max():.0f} over {tol_cm:.0f}")
    return None


def inside(pts, box, pad_cm: float) -> int:
    """instances inside a box grown by pad_cm."""
    pts = np.asarray(pts, float).reshape(-1, 3)
    x0, x1, y0, y1 = box
    return int(((pts[:, 0] >= x0 - pad_cm) & (pts[:, 0] <= x1 + pad_cm) & (pts[:, 1] >= y0 - pad_cm)
                & (pts[:, 1] <= y1 + pad_cm)).sum())


def fixture(fx: dict, maps: dict, dump: dict, tolerance=0.3, slack_min=8) -> list[tuple[bool, str]]:
    """the fixture's proofs, one (ok, line) each. maps holds 'a' and 'b' as H x W x 4 arrays of 0 to 1.
    map b moves the grass block. dump['boxes'], when there, holds each frame's grass pixel box."""
    org, q = fx["origin_cm"][:2], fx["quad_cm"]
    gch, pch = "rgba".index(fx["grass_channel"]), "rgba".index(fx["pcg_channel"])
    dens = fx["grass_density_per_100m2"] / 100.0
    tol = q + fx.get("blade_reach_cm", 0.0)
    boxes = dump.get("boxes", {})
    out = []

    def proof(label, pts, grid, density, expect_pass=True, box_key=None):
        fails, facts = group_fails(label, pts, grid, density, org, q, tolerance, slack_min)
        if box_key in boxes:
            b = box_fail(label, boxes[box_key], cover_box(grid, org, q), tol)
            fails += [b] if b else []
        ok = (not fails) == expect_pass
        said = "; ".join(fails) if fails else "zero ok, count ok" + (", box ok" if box_key in boxes else "")
        kind = "true PASS" if expect_pass else "true FAIL"
        head = "PASS" if ok else "FAIL"
        out.append((ok, f"{head} {label} ({kind} wanted): {facts['instances']} instances, "
                        f"want {facts['want']}, {facts['zero_hits']} on cover 0. {said}"))

    a, b = maps["a"][..., gch], maps["b"][..., gch]
    proof("grass map a", dump["grass_a"], a, dens, box_key="grass_a")
    proof("grass map a, read flipped", dump["grass_a"], a[::-1], dens, False, "grass_a")
    proof("grass map a, read 3 quads east", dump["grass_a"], np.roll(a, 3, axis=1), dens, False, "grass_a")
    stale = dump.get("grass_a_stale", [])
    on_old = inside(stale, cover_box(a, org, q), tol) if len(stale) else 0
    out.append((True, f"FACT grass after the new map, before the flush: {len(stale)} instances, {on_old} on "
                      f"the old block, box {boxes.get('grass_a_stale')}"))
    proof("grass map b after grass.FlushCache", dump["grass_b"], b, dens, box_key="grass_b")
    left = inside(dump["grass_b"], cover_box(a, org, q), tol) if len(dump["grass_b"]) else 0
    out.append((left == 0, f"{'PASS' if left == 0 else 'FAIL'} the grass left the old block after the flush: "
                           f"{left} instances there"))
    if "pcg" not in dump:
        return out
    g = maps["a"][..., pch]
    proof("pcg map a", dump["pcg"], g, fx["pcg_rate_per_m2"])
    proof("pcg map a, read flipped", dump["pcg"], g[::-1], fx["pcg_rate_per_m2"], expect_pass=False)
    if "pcg_b" in dump:
        proof("pcg map a by sample texture", dump["pcg_b"], g, fx["pcg_rate_per_m2"])
        proof("pcg map a by sample texture, read flipped", dump["pcg_b"], g[::-1], fx["pcg_rate_per_m2"],
              expect_pass=False)
    for k in ("pcg_raw", "pcg_b_raw"):
        if k in dump:
            out.append((True, f"FACT {k}: {len(dump[k])} sampler points before the keep"))
    if "pcg_again" in dump:
        p1, p2 = (np.asarray(dump[k], float).reshape(-1, 3) for k in ("pcg", "pcg_again"))
        same = len(p1) == len(p2) and (not len(p1) or np.abs(
            p1[np.lexsort(p1.T[::-1])] - p2[np.lexsort(p2.T[::-1])]).max() <= 1.0)
        out.append((bool(same), f"{'PASS' if same else 'FAIL'} pcg rerun: {len(p1)} then {len(p2)}"))
    return out


def bright_mask(img: np.ndarray, min_rise=40.0) -> np.ndarray:
    """the grass pixels of a frame of bright grass on a darker even ground: brighter than halfway from the
    median (the ground) to the brightest. all false when nothing stands min_rise over the ground."""
    g = img.astype(np.float64)
    if g.ndim == 3:
        g = g[..., :3].mean(axis=2)
    med, top = float(np.median(g)), float(g.max())
    if top - med < min_rise:
        return np.zeros(g.shape, bool)
    return g > (med + top) / 2


def pixel_box(mask: np.ndarray, pose: dict, ground_z_cm: float):
    """(x0, x1, y0, y1) in world cm around the grass pixels' centres, None when there are none."""
    rows, cols = np.nonzero(mask)
    if not len(rows):
        return None
    w = np.asarray(pixels_to_world([(cols.min(), rows.min()), (cols.max(), rows.max())], pose, ground_z_cm))
    return (float(w[:, 0].min()), float(w[:, 0].max()), float(w[:, 1].min()), float(w[:, 1].max()))


def blob_centres(img: np.ndarray, min_rise=40.0) -> list[tuple[float, float]]:
    """the centres (column, row, in pixels) of the bright blobs (bright_mask) joined 4-way."""
    bright = bright_mask(img, min_rise)
    seen = np.zeros_like(bright)
    h, w = bright.shape
    out = []
    for r0, c0 in zip(*np.nonzero(bright), strict=True):
        if seen[r0, c0]:
            continue
        stack, pix = [(r0, c0)], []
        seen[r0, c0] = True
        while stack:
            r, c = stack.pop()
            pix.append((r, c))
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < h and 0 <= cc < w and bright[rr, cc] and not seen[rr, cc]:
                    seen[rr, cc] = True
                    stack.append((rr, cc))
        a = np.array(pix, float)
        out.append((float(a[:, 1].mean()), float(a[:, 0].mean())))
    return out


def pixels_to_world(centres, pose: dict, ground_z_cm: float) -> list[list[float]]:
    """a straight-down frame (pitch -90, yaw 0) seen from pose: image up is world +x, image right world +y,
    and half the frame spans the camera's height over the ground times tan(fov / 2)."""
    w, h = pose["width"], pose["height"]
    loc = pose["location"]
    half = (loc["z"] - ground_z_cm) * np.tan(np.radians(pose["fov"] / 2.0))
    out = []
    for u, v in centres:
        nx = (u + 0.5) / w * 2.0 - 1.0
        ny = 1.0 - (v + 0.5) / h * 2.0
        out.append([loc["x"] + ny * half, loc["y"] + nx * half * (w / h if w != h else 1.0), ground_z_cm])
    return out


def _load_map(path):
    from PIL import Image

    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA"), float) / 255.0


def main(argv=None):
    """fixture <dir> <dump.json>: the probe's dump. frames <dir> <frames.json>: the straight-down frames,
    each read for its blobs first."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3 or argv[0] not in ("fixture", "frames"):
        print(__doc__)
        return 2
    folder = Path(argv[1])
    fx = json.loads((folder / "fixture.json").read_text(encoding="utf-8"))
    maps = {k: _load_map(folder / fx[f"map_{k}"]) for k in ("a", "b")}
    if argv[0] == "frames":
        from PIL import Image

        dump = {"boxes": {}}
        for k, p in json.loads(Path(argv[2]).read_text(encoding="utf-8")).items():
            with Image.open(p["png"]) as im:
                img = np.asarray(im.convert("RGB"))
            dump[k] = pixels_to_world(blob_centres(img), p, fx["origin_cm"][2])
            dump["boxes"][k] = pixel_box(bright_mask(img), p, fx["origin_cm"][2])
        Path(folder / "dump_frames.json").write_text(json.dumps(dump), encoding="utf-8")
    else:
        dump = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    lines = fixture(fx, maps, dump)
    for _, line in lines:
        print(line)
    ok = all(o for o, _ in lines)
    print(f"{'PASS' if ok else 'FAIL'} cover fixture: {sum(o for o, _ in lines)} of {len(lines)} proofs")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
