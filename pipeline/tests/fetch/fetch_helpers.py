import copy
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import Affine

from site2sim.frames.site_frame import SiteFrame

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "fixtures" / "fetch"

# a neutral public point, not a real site
LAT, LON = 45.0, 6.0
FRAME = SiteFrame(LAT, LON)


def small_request(**over) -> dict:
    # radius 10 at 1 m: 21 vertices wanted, the smallest layout is 3 x 1 x 7 = 21 quads, 22 vertices,
    # so the site square is 10.5 m each way and the fetch square 12.5 m with a 2 m margin
    d = {
        "site_id": "test_site",
        "centre": {"lat": LAT, "lon": LON},
        "radius_m": 10,
        "pitch_m": 1.0,
        "seed": 7,
        "fetch_margin_m": 2,
        "modules": {"elevation": "usgs_3dep"},
    }
    d.update(over)
    return d


def ramp(rows: int, cols: int, r0: int = 0, c0: int = 0) -> np.ndarray:
    # value = row * 1000 + col, so any cell says where it came from
    r, c = np.mgrid[r0 : r0 + rows, c0 : c0 + cols]
    return (r * 1000 + c).astype(np.float32)


def make_tif(path: Path, data: np.ndarray, x0: float, y0: float, crs=None, nodata=-999999.0, px=1.0) -> Path:
    """a small tiled geotiff in the site frame's own projection, so native metres are site metres."""
    with rasterio.open(
        path, "w", driver="GTiff", width=data.shape[1], height=data.shape[0], count=1, dtype="float32",
        crs=crs or FRAME.crs, transform=Affine(px, 0, x0, 0, -px, y0), nodata=nodata,
        tiled=True, blockxsize=16, blockysize=16,
    ) as ds:
        ds.write(data, 1)
    return path


def reply_for(paths: list[Path]) -> dict:
    """the saved national map reply with its one item copied once per local tile."""
    saved = json.loads((FIXTURES / "tnm_1m_hocking_hills.json").read_text(encoding="utf-8"))
    items = []
    for p in paths:
        it = copy.deepcopy(saved["items"][0])
        it["downloadURL"] = str(p)
        it["title"] = p.stem
        items.append(it)
    return {"total": len(items), "items": items, "errors": []}
