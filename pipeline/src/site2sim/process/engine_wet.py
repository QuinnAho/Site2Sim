"""the wet score as an 8-bit image for the engine's ground material.

0 to 255 for wet 0 to 1, rounded, on the paint layers' own vertex grid: the site grid, north up, one value
per landscape vertex. no wet layer means no file and no build.json block. pure apart from the file write.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from site2sim.fetch import file_sha256
from site2sim.package.unreal import write_png8

WET_PNG = "unreal/wet.png"
SCALE_NOTE = "0 to 255 for wet 0 to 1"
MAX_STEP = 255


def wet_to_8bit(wet: np.ndarray) -> np.ndarray:
    """wet 0 to 1 as uint8 0 to 255, rounded. a cell with no value is dry."""
    a = np.nan_to_num(np.asarray(wet, dtype=np.float64), nan=0.0)
    return np.rint(np.clip(a, 0.0, 1.0) * MAX_STEP).astype(np.uint8)


def wet_from_8bit(img: np.ndarray) -> np.ndarray:
    return img.astype(np.float64) / MAX_STEP


def wet_block(png: np.ndarray, sha256: str) -> dict:
    return {"file": WET_PNG, "sha256": sha256, "width": int(png.shape[1]), "height": int(png.shape[0]),
            "scale": SCALE_NOTE}


def write_wet(stage: Path, wet: np.ndarray | None) -> dict | None:
    """unreal/wet.png and its build.json block, or None when the build has no wet layer."""
    if wet is None:
        return None
    img = wet_to_8bit(wet)
    path = stage / WET_PNG
    path.parent.mkdir(parents=True, exist_ok=True)
    write_png8(path, img)
    return wet_block(img, file_sha256(path))
