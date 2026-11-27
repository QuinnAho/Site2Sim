"""imagery layer: the aerial image on the 1 m site grid, 4 bands uint8, no empty cell.

the source is 0.3 m, so each site cell is the area-weighted average of the source pixels under
it. picking one pixel (nearest) would keep a tenth of the image and alias every edge.
"""

from site2sim.process.site_grid import RasterRule

NAME = "imagery"
VERSION = 1

RULE = RasterRule(
    layer="imagery",
    slot="imagery",
    raw_file="imagery.tif",
    resampling="average",
    dtype="uint8",
    units="digital number",
    allow_empty=False,
    bands=("red", "green", "blue", "nir"),
)
