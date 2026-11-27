"""a fake arcgis image service for the offline tests: it cuts exports out of a small raster we hold."""

import copy
import json
import math
import urllib.parse
from dataclasses import dataclass

import numpy as np
import rasterio
from fetch_helpers import FIXTURES, FRAME
from rasterio.crs import CRS
from rasterio.transform import Affine

from site2sim.fetch.raster import native_bounds

EPSG = 32631  # utm 31n, where the neutral test point (45 n, 6 e) lies
PX = 1.0


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def fake_grid(pad: int = 20) -> tuple[Affine, int, int]:
    """a 1 m grid with an odd origin (x .25, y .5) that covers the test site with some room."""
    xmin, ymin, xmax, ymax = native_bounds(FRAME, 100, CRS.from_epsg(EPSG))
    x0, y0 = math.floor(xmin) - pad + 0.25, math.ceil(ymax) + pad + 0.5
    w, h = math.ceil(xmax - xmin) + 2 * pad, math.ceil(ymax - ymin) + 2 * pad
    return Affine(PX, 0, x0, 0, -PX, y0), w, h


def extent_of(grid: Affine, w: int, h: int) -> dict:
    return {
        "xmin": grid.c,
        "ymin": grid.f + h * grid.e,
        "xmax": grid.c + w * grid.a,
        "ymax": grid.f,
        "spatialReference": {"wkid": EPSG, "latestWkid": EPSG},
    }


def service_reply(saved: str, grid: Affine, w: int, h: int) -> dict:
    """a saved service description moved onto the fake grid."""
    d = fixture(saved)
    d["extent"] = extent_of(grid, w, h)
    d["spatialReference"] = {"wkid": EPSG, "latestWkid": EPSG}
    d["pixelSizeX"], d["pixelSizeY"] = grid.a, -grid.e
    return d


def item_info(saved: str, grid: Affine, w: int, h: int) -> dict:
    d = fixture(saved)
    d["origin"] = {"x": grid.c, "y": grid.f, "spatialReference": {"wkid": EPSG, "latestWkid": EPSG}}
    d["extent"] = extent_of(grid, w, h)
    d["pixelSizeX"], d["pixelSizeY"] = grid.a, -grid.e
    return d


def tiff(a: np.ndarray, grid: Affine) -> bytes:
    with rasterio.MemoryFile() as mem:
        with mem.open(
            driver="GTiff",
            width=a.shape[2],
            height=a.shape[1],
            count=a.shape[0],
            dtype=str(a.dtype),
            crs=CRS.from_epsg(EPSG),
            transform=grid,
        ) as ds:
            ds.write(a)
        return mem.read()


@dataclass
class FakeService:
    """routes by url. exports are cut out of src, a (bands, rows, cols) array on grid."""

    src: np.ndarray
    grid: Affine
    routes: dict  # url prefix -> bytes or dict (json) or a callable(url) -> bytes
    export_prefix: str
    calls: list

    def get_bytes(self, url: str, **_kw) -> bytes:
        self.calls.append(url)
        if url.startswith(self.export_prefix + "/exportImage?"):
            return self.export(url)
        for prefix, body in self.routes.items():
            if url == prefix or url.startswith(prefix):
                body = body(url) if callable(body) else body
                return body if isinstance(body, bytes) else json.dumps(body).encode()
        raise AssertionError(f"fake service has no route for {url}")

    def get_json(self, url: str, **_kw) -> dict:
        return json.loads(self.get_bytes(url))

    def export(self, url: str) -> bytes:
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        x0, y0, x1, y1 = (float(v) for v in q["bbox"].split(","))
        cols, rows = (int(v) for v in q["size"].split(","))
        c0 = round((x0 - self.grid.c) / self.grid.a)
        r0 = round((y1 - self.grid.f) / self.grid.e)
        assert abs(c0 - (x0 - self.grid.c) / self.grid.a) < 1e-6, "export is off the lattice"
        assert abs(r0 - (y1 - self.grid.f) / self.grid.e) < 1e-6, "export is off the lattice"
        a = self.src[:, r0 : r0 + rows, c0 : c0 + cols]
        assert a.shape[1:] == (rows, cols), f"export {a.shape} runs off the fake raster"
        return tiff(a, Affine(self.grid.a, 0, x0, 0, self.grid.e, y1))


def install(monkeypatch, fake: FakeService) -> None:
    from site2sim.fetch import imageserver

    monkeypatch.setattr(imageserver, "get_bytes", fake.get_bytes)
    monkeypatch.setattr(imageserver, "get_json", fake.get_json)


def copy_of(d: dict) -> dict:
    return copy.deepcopy(d)
