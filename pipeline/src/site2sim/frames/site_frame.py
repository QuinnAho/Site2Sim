"""site frame: a transverse mercator at scale 1 centred on the site, metres east and north."""

from __future__ import annotations

from dataclasses import dataclass

import pyproj

from site2sim.frames.tuning import SITE_CENTRE_DECIMALS

GEO_CRS = "EPSG:4326"


@dataclass(frozen=True)
class SiteFrame:
    lat0: float
    lon0: float

    def __post_init__(self) -> None:
        if not -90.0 < self.lat0 < 90.0:
            raise ValueError(f"centre latitude {self.lat0} is outside (-90, 90)")
        if not -180.0 <= self.lon0 <= 180.0:
            raise ValueError(f"centre longitude {self.lon0} is outside [-180, 180]")
        # round once here so the crs string and the stored centre always agree.
        # + 0.0 turns a rounded -0.0 into 0.0 so the string never says -0.000000
        object.__setattr__(self, "lat0", round(self.lat0, SITE_CENTRE_DECIMALS) + 0.0)
        object.__setattr__(self, "lon0", round(self.lon0, SITE_CENTRE_DECIMALS) + 0.0)

    @property
    def crs(self) -> str:
        d = SITE_CENTRE_DECIMALS
        return (
            f"+proj=tmerc +lat_0={self.lat0:.{d}f} +lon_0={self.lon0:.{d}f} +k=1 +x_0=0 +y_0=0 "
            "+datum=WGS84 +units=m +no_defs +type=crs"
        )


def geo_to_site(frame: SiteFrame, lat, lon):
    """latitude, longitude in degrees (scalars or arrays) to (east, north) metres."""
    # always_xy so pyproj takes lon, lat in that order whatever the epsg axis order says
    t = pyproj.Transformer.from_crs(GEO_CRS, frame.crs, always_xy=True)
    return t.transform(lon, lat)


def site_to_geo(frame: SiteFrame, east, north):
    """(east, north) metres (scalars or arrays) to (lat, lon) degrees."""
    t = pyproj.Transformer.from_crs(frame.crs, GEO_CRS, always_xy=True)
    lon, lat = t.transform(east, north)
    return lat, lon
