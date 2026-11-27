"""hydrography vectors: the mapped streams and water bodies, clipped to the site square in site metres."""

from site2sim.process.vector_grid import VectorRule

NAME = "hydrography"
VERSION = 1

RULE = VectorRule(
    slot="hydrography",
    files=("flowlines.geojson", "waterbodies.geojson"),
    reader="geojson",
    order_by="OBJECTID",
)
