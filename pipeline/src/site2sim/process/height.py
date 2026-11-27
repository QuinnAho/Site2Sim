"""height layer: the raw elevation window on the site grid, float32 metres, no empty cell.

bilinear, because a dem is a smooth surface sampled at points and bilinear keeps every value
inside its four neighbours, so it never invents a peak or a pit.
"""

from site2sim.process.site_grid import RasterRule

NAME = "height"
VERSION = 1

RULE = RasterRule(
    layer="height",
    slot="elevation",
    raw_file="elevation.tif",
    resampling="bilinear",
    dtype="float32",
    units="metre",
    allow_empty=False,
)
