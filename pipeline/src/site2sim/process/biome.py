"""biome layer: the 30 m vegetation type codes on the site grid, with their code table beside it.

nearest, because a code is a name and the average of two names means nothing.
"""

from site2sim.process.site_grid import RasterRule

NAME = "biome"
VERSION = 1

RULE = RasterRule(
    layer="biome",
    slot="biome",
    raw_file="evt.tif",
    resampling="nearest",
    dtype="int16",
    units="class code",
    allow_empty=False,
    classes_file="classes.json",
)
