"""engine-side design numbers. none of them is map data, which all comes from build.json."""

# every actor a step makes carries this tag plus the step's name, e.g. s2s.step_terrain
TAG_PREFIX = "s2s."
# the one edit layer create_landscape makes
EDIT_LAYER = "Layer"
# create_landscape's world partition grid size, in components per streaming proxy side, as the probe ran it
WORLD_PARTITION_GRID_SIZE = 2
# the actor must land on build.json's corner to float noise, in cm
LOCATION_TOL_CM = 0.01

# a plain sun, so a lit frame shows the ground without a lighting build. low from the north-west
SUN_ROTATION_DEG = {"pitch": -35.0, "yaw": 45.0, "roll": 0.0}
SUN_INTENSITY_LUX = 10.0
# the sky light only fills the shadows. real-time capture stays off: with no sky atmosphere it draws a
# warning over every frame and captures black anyway
SKY_LIGHT_INTENSITY = 1.0
SKY_LIGHT_REAL_TIME_CAPTURE = False
SKY_LIGHT_LOWER_HEMISPHERE = (0.25, 0.25, 0.25)

# the preview material: one weight-blended flat colour per paint layer, nothing else
PREVIEW_MATERIAL_NAME = "M_s2s_preview"
