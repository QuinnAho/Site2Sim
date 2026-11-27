"""overture vectors: buildings, roads, water, land use, land cover and infrastructure, each file clipped
to the site square in site metres with every row's own attributes."""

from site2sim.process.vector_grid import VectorRule

NAME = "overture"
VERSION = 1

RULE = VectorRule(
    slot="vectors",
    files=(
        "building.parquet", "building_part.parquet", "segment.parquet", "water.parquet",
        "land_use.parquet", "land_cover.parquet", "infrastructure.parquet",
    ),
    reader="geoparquet",
    order_by="id",
)
