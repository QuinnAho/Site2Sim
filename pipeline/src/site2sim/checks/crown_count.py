"""lane tc step 7: an uncalibrated cross check of the crown module against DeepForest on the 0.3 m NAIP.

four 200 m tiles of the site (a ridge, a gorge slope, a mixed edge, a dense closed canopy) are picked from
the package's canopy, slope and height layers. each tile of the raw 0.3 m image is warped onto the site grid,
DeepForest (MIT code and weights, its own uv group `crowns`) boxes the crowns, and the boxes are counted
against the tree table's trees in the tile, with the median crown diameter of each. an overlay per tile goes
to .runs/tc/: the image, the crown segments' outlines in yellow, DeepForest's boxes in magenta.

no hand count exists, and DeepForest is trained near 10 cm, three times finer than this image, so the numbers
are a loose cross check, not a score. run from pipeline/:

    uv run --group crowns python -m site2sim.checks.crown_count ../sites/hocking_hills ../.runs/tc
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

TILE_M = 200.0
# the image is warped to this pitch on the site grid, the NAIP item's own 0.3 m
IMAGE_PITCH_M = 0.3
# DeepForest's window, in pixels of the image it is given, and an upsample to try beside the native image
PATCH_PX = 400
UPSAMPLES = (1, 3)
# a tile counts as forest when this share of it is canopy, and as an edge near this share
FOREST_COVER = 0.85
EDGE_COVER = 0.5


def tile_stats(canopy: np.ndarray, slope: np.ndarray, height: np.ndarray, pitch_m: float) -> list[dict]:
    """pure: per 200 m tile of the grid (whole tiles only), its row and column origin in cells and its canopy
    cover, mean slope, mean canopy height and mean ground height."""
    n = int(round(TILE_M / pitch_m))
    out = []
    for r0 in range(0, canopy.shape[0] - n + 1, n):
        for c0 in range(0, canopy.shape[1] - n + 1, n):
            sl = (slice(r0, r0 + n), slice(c0, c0 + n))
            ok = canopy[sl] >= 3.0
            out.append({"r0": r0, "c0": c0, "cover": float(ok.mean()), "slope_deg": float(slope[sl].mean()),
                        "canopy_m": float(canopy[sl][ok].mean()) if ok.any() else 0.0,
                        "ground_m": float(height[sl].mean())})
    return out


def pick_tiles(stats: list[dict]) -> dict[str, dict]:
    """pure: four different tiles. ridge: the highest ground among gentle forest tiles. gorge slope: the
    steepest forest tile. mixed edge: cover nearest the edge share. dense: the tallest, fullest canopy on
    gentle ground. each pick skips tiles already taken."""
    taken: set[tuple[int, int]] = set()

    def best(cands, key):
        cands = [s for s in cands if (s["r0"], s["c0"]) not in taken]
        s = max(cands, key=key)
        taken.add((s["r0"], s["c0"]))
        return s
    forest = [s for s in stats if s["cover"] >= FOREST_COVER]
    slopes = sorted(s["slope_deg"] for s in forest)
    gentle = [s for s in forest if s["slope_deg"] <= slopes[len(slopes) // 2]]
    picks = {"gorge_slope": best(forest, lambda s: s["slope_deg"])}
    picks["ridge"] = best(gentle, lambda s: s["ground_m"])
    picks["mixed_edge"] = best(stats, lambda s: -abs(s["cover"] - EDGE_COVER))
    picks["dense_canopy"] = best(gentle, lambda s: s["cover"] * s["canopy_m"])
    return picks


def tile_bounds(tile: dict, tr) -> tuple[float, float, float, float]:
    """the tile's west, south, east, north in site metres, from its cell origin on the grid transform tr."""
    n = int(round(TILE_M / abs(tr.a)))
    west = tr.c + tile["c0"] * tr.a
    north = tr.f + tile["r0"] * tr.e
    return west, north + n * tr.e, west + n * tr.a, north


def warp_tile(image_path: Path, bounds, dst_crs: str) -> np.ndarray:
    """the image's first three bands over the tile, warped onto the site grid at IMAGE_PITCH_M, (h, w, 3)."""
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject

    west, south, east, north = bounds
    w = int(round((east - west) / IMAGE_PITCH_M))
    h = int(round((north - south) / IMAGE_PITCH_M))
    out = np.zeros((3, h, w), np.uint8)
    with rasterio.open(image_path) as src:
        for b in range(3):
            reproject(rasterio.band(src, b + 1), out[b], dst_transform=from_origin(west, north, IMAGE_PITCH_M,
                      IMAGE_PITCH_M), dst_crs=dst_crs, resampling=Resampling.bilinear)
    return np.moveaxis(out, 0, -1)


def detect(model, rgb: np.ndarray, up: int):
    """DeepForest's boxes on the image upsampled by up, as (xmin, ymin, xmax, ymax, score) in pixels of the
    tile at IMAGE_PITCH_M."""
    img = rgb if up == 1 else np.repeat(np.repeat(rgb, up, axis=0), up, axis=1)
    df = model.predict_tile(image=img, patch_size=PATCH_PX, patch_overlap=0.1)
    if df is None or not len(df):
        return np.zeros((0, 5))
    b = df[["xmin", "ymin", "xmax", "ymax"]].to_numpy(np.float64) / up
    return np.column_stack([b, df["score"].to_numpy(np.float64)])


def overlay(rgb: np.ndarray, outline: np.ndarray, boxes: np.ndarray, path: Path) -> None:
    from PIL import Image, ImageDraw

    img = rgb.copy()
    img[outline] = (255, 230, 0)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    for x0, y0, x1, y1, _ in boxes:
        d.rectangle([x0, y0, x1, y1], outline=(255, 0, 255), width=2)
    pil.save(path)


def main(argv: list[str]) -> int:
    site, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    # model weights, font and torch caches stay inside the repo, never in the user profile
    cache = (Path(__file__).resolve().parents[4] / "cache").resolve()
    for var, sub in (("HF_HOME", "hf"), ("TORCH_HOME", "torch"), ("MPLCONFIGDIR", "matplotlib")):
        os.environ.setdefault(var, str(cache / sub))
    from scipy import ndimage

    import site2sim.process  # noqa: F401  (the package's import order: process before validate)
    from site2sim.process import tree_crowns
    from site2sim.process.site_grid import site_grid
    from site2sim.validate.subject import SitePackage
    from site2sim.validate.tree_checks import blocked_cells, layer

    pkg = SitePackage(site)
    grid = site_grid(pkg.request)
    tr, pitch = grid.transform, pkg.request.pitch_m
    canopy, slope, height = layer(pkg, "canopy"), layer(pkg, "slope"), pkg.height()
    picks = pick_tiles(tile_stats(canopy, slope, height, pitch))
    cr = tree_crowns.delineate(canopy, blocked_cells(pkg), pitch)
    edge = cr.labels != ndimage.grey_erosion(cr.labels, size=(3, 3))
    t = pkg.trees
    east, north, radius = np.asarray(t["east_m"]), np.asarray(t["north_m"]), np.asarray(t["crown_radius_m"])

    from deepforest import main as df_main

    model = df_main.deepforest()
    model.load_model()
    rows = []
    for name, tile in picks.items():
        west, south, east_b, north_b = tile_bounds(tile, tr)
        rgb = warp_tile(site / "raw/imagery/imagery.tif", (west, south, east_b, north_b), grid.crs)
        n = int(round(TILE_M / pitch))
        tile_edge = (edge & (cr.labels > 0))[tile["r0"] : tile["r0"] + n, tile["c0"] : tile["c0"] + n]
        # each image pixel takes the outline of the site cell its centre falls in
        ri = np.minimum(((np.arange(rgb.shape[0]) + 0.5) * IMAGE_PITCH_M / pitch).astype(int), n - 1)
        ci = np.minimum(((np.arange(rgb.shape[1]) + 0.5) * IMAGE_PITCH_M / pitch).astype(int), n - 1)
        outline = tile_edge[np.ix_(ri, ci)]
        inside = (east >= west) & (east < east_b) & (north > south) & (north <= north_b)
        seg_diam = float(np.median(2 * radius[inside])) if inside.any() else None
        row = {"tile": name, "west_m": round(west, 1), "south_m": round(south, 1), "east_m": round(east_b, 1),
               "north_m": round(north_b, 1), "cover": round(tile["cover"], 3),
               "slope_deg": round(tile["slope_deg"], 1), "canopy_m": round(tile["canopy_m"], 1),
               "segments": int(inside.sum()), "segment_median_diameter_m": seg_diam}
        for up in UPSAMPLES:
            boxes = detect(model, rgb, up)
            size = np.sqrt((boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])) * IMAGE_PITCH_M
            row[f"deepforest_x{up}"] = int(len(boxes))
            row[f"deepforest_x{up}_median_diameter_m"] = float(np.median(size)) if len(size) else None
            overlay(rgb, outline, boxes, out / f"crowns_{name}_x{up}.png")
        rows.append(row)
        print(json.dumps(row))
    (out / "crown_count.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
