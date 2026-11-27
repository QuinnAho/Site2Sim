"""proves the binary geo stack works on this machine before anything is built on it."""

import numpy as np
import pyproj
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

import site2sim

# a site-centred transverse Mercator with scale 1, the frame the design uses.
# the centre is a neutral public point, not a real site.
LAT0, LON0 = 45.0, 6.0
SITE_TM = (
    f"+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 "
    "+datum=WGS84 +units=m +no_defs +type=crs"
)


def test_package_imports():
    assert site2sim.__version__ == "0.0.1"


def test_site_frame_puts_the_centre_at_zero():
    to_site = pyproj.Transformer.from_crs("EPSG:4326", SITE_TM, always_xy=True)
    east, north = to_site.transform(LON0, LAT0)
    print(f"centre maps to east={east:.9f} m, north={north:.9f} m")
    assert abs(east) < 1e-6
    assert abs(north) < 1e-6


def test_site_frame_is_metric_near_the_centre():
    # worked by hand: 0.0090 deg of latitude north of 45 N.
    # the WGS84 meridian radius at the midpoint (45.0045 N) is about 6,367,387 m, so
    # north = radians(0.0090) * M = 0.000157080 * 6,367,387 = 1000.19 m.
    to_site = pyproj.Transformer.from_crs("EPSG:4326", SITE_TM, always_xy=True)
    east, north = to_site.transform(LON0, LAT0 + 0.0090)
    print(f"0.0090 deg north of the centre maps to east={east:.4f} m, north={north:.4f} m")
    assert abs(east) < 1e-3
    assert abs(north - 1000.19) < 0.05


def test_rasterio_round_trips_a_tiny_raster():
    # a 3 x 2 float raster on the site grid, written and read back in memory
    data = np.array([[1.5, 2.5, 3.5], [4.5, 5.5, 6.5]], dtype="float32")
    transform = from_origin(-1.5, 1.0, 1.0, 1.0)
    profile = {
        "driver": "GTiff",
        "height": 2,
        "width": 3,
        "count": 1,
        "dtype": "float32",
        "crs": SITE_TM,
        "transform": transform,
    }
    with MemoryFile() as memory:
        with memory.open(**profile) as dst:
            dst.write(data, 1)
        with memory.open() as src:
            back = src.read(1)
            print(f"gdal {rasterio.__gdal_version__}, read back shape {back.shape}")
            print(f"crs is projected: {src.crs.is_projected}")
            assert src.crs.is_projected
            assert src.transform == transform
    assert np.array_equal(back, data)
