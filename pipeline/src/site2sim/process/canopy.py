"""canopy layer: the canopy height window on the site grid, float32 metres, no empty cell.

the source stores whole metres in web mercator at about 0.95 m on the ground here. bilinear,
like height, since canopy height is a surface too, and float32 so the blend between two whole
metres is kept instead of rounded away.
"""

from site2sim.process.site_grid import RasterRule

NAME = "canopy"
VERSION = 1

RULE = RasterRule(
    layer="canopy",
    slot="canopy",
    raw_file="canopy.tif",
    resampling="bilinear",
    dtype="float32",
    units="metre",
    allow_empty=False,
)
