"""the thing the site checks look at: a package folder, with each file read once and only on demand."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

import numpy as np
import rasterio

from site2sim.package import BUILD_JSON, HEIGHT_PNG, MANIFEST, inside, read_json
from site2sim.package.unreal import read_png16
from site2sim.request import Request, parse_request


class SitePackage:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    def path(self, rel: str) -> Path:
        return inside(self.folder, rel)

    @cached_property
    def manifest(self) -> dict:
        return read_json(self.folder / MANIFEST)

    @cached_property
    def build(self) -> dict:
        return read_json(self.path(BUILD_JSON))

    @cached_property
    def request(self) -> Request:
        return parse_request(dict(self.manifest["request"]))

    def layer(self, layer_id: str) -> dict:
        for lay in self.manifest["layers"]:
            if lay["id"] == layer_id:
                return lay
        raise KeyError(f"site.json lists no layer {layer_id!r}")

    @cached_property
    def rasters(self) -> dict:
        """layer id -> (data, transform, crs wkt, nodata), read once."""
        out = {}
        for lay in self.manifest["layers"]:
            with rasterio.open(self.path(lay["file"])) as ds:
                out[lay["id"]] = (ds.read(1), ds.transform, ds.crs.to_wkt() if ds.crs else None, ds.nodata)
        return out

    def has_layer(self, layer_id: str) -> bool:
        return any(lay["id"] == layer_id for lay in self.manifest["layers"])

    def bands(self, layer_id: str) -> np.ndarray:
        """every band of a layer, (bands, rows, cols)."""
        with rasterio.open(self.path(self.layer(layer_id)["file"])) as ds:
            return ds.read()

    @property
    def vectors(self) -> list[dict]:
        return self.manifest.get("vectors", [])

    def height(self) -> np.ndarray:
        return self.rasters["height"][0]

    @cached_property
    def height_png(self) -> np.ndarray:
        return read_png16(self.path(HEIGHT_PNG))
