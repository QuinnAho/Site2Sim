"""design numbers for the report page: colours, ramp ranges, shading, picture limits. no logic here."""

from __future__ import annotations

# pictures
MAX_PICTURE_BYTES = 8 * 1024 * 1024
JPEG_QUALITY = 90
RAMP_LEVELS = 255  # palette entries for a ramp picture, index 0 is "no data"

# shaded relief: light from the north-west, low enough to show a gorge
LIGHT_AZIMUTH_DEG = 315.0
LIGHT_ALTITUDE_DEG = 40.0
VERTICAL_EXAGGERATION = 1.5
SHADE_AMBIENT = 0.25  # share of the tint that stays even in full shadow

# stops are (t from 0 to 1, red, green, blue)
RELIEF_TINT = (
    (0.00, 52, 94, 74),
    (0.35, 128, 150, 92),
    (0.65, 196, 176, 120),
    (1.00, 244, 238, 226),
)
RAMPS = {
    "canopy": ((0.0, 244, 240, 200), (0.5, 120, 180, 90), (1.0, 20, 80, 40)),
    "slope": ((0.0, 255, 250, 205), (0.5, 240, 140, 40), (1.0, 140, 20, 20)),
    "generic": ((0.0, 68, 1, 84), (0.5, 33, 145, 140), (1.0, 253, 231, 37)),
}
# units text (lowercase) to the ramp it gets
RAMP_BY_UNITS = {
    "degree": "slope", "degrees": "slope", "deg": "slope",
    "metre": "canopy", "metres": "canopy", "meter": "canopy", "meters": "canopy", "m": "canopy",
}

# how a layer is told apart, from its manifest entry and the file's own shape
HEIGHT_ID_HINTS = ("height", "elevation", "dem", "dtm", "terrain")
METRE_UNITS = ("metre", "metres", "meter", "meters", "m")
CLASS_UNITS = ("class", "classes", "code", "codes", "category", "categorical")
IMAGERY_MIN_BANDS = 3
INFRARED_MIN_BANDS = 4
CLASS_TABLE_KEYS = ("classes", "class_table", "table", "legend", "codes", "class_names")
CLASS_CODE_KEYS = ("code", "id", "value", "class")
CLASS_NAME_KEYS = ("name", "label", "description")

# stable colour for a class code with no colour of its own
CLASS_COLOURS = (
    "#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#b07aa1", "#9c755f",
    "#edc948", "#76b7b2", "#ff9da7", "#bab0ac", "#2f4b7c", "#a05195",
)
VECTOR_COLOURS = ("#d62728", "#1f77b4", "#ff7f0e", "#9467bd", "#17becf", "#bcbd22", "#e377c2", "#8c564b")

# stack order from the bottom: imagery first, vectors last
STACK_ORDER = ("imagery_true", "imagery_ir", "class", "ramp", "height", "vector")

# page
SCALE_BAR_TARGET_PX = 120
LATLON_LATTICE = 5  # points per side for the pointer's latitude and longitude
COORD_DECIMALS_M = 1  # vector coordinates in site metres
