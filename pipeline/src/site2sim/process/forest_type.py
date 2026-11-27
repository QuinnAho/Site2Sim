"""forest type layer: the 30 m forest type group codes on the site grid, with their code table beside it.

nearest, for the same reason as biome. code 0 has no name in the source's table and is kept as it is.
"""

from site2sim.process.site_grid import RasterRule

NAME = "forest_type"
VERSION = 1

RULE = RasterRule(
    layer="forest_type",
    slot="forest_type",
    raw_file="forest_type.tif",
    resampling="nearest",
    dtype="uint16",
    units="class code",
    allow_empty=False,
    classes_file="classes.json",
)
