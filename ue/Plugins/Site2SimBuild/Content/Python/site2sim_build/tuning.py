"""engine-side design numbers. none of them is map data, which all comes from build.json."""

# every actor a step makes carries this tag plus the step's name, e.g. s2s.step_terrain
TAG_PREFIX = "s2s."
# the one edit layer create_landscape makes
EDIT_LAYER = "Layer"
# create_landscape's world partition grid size, in components per streaming proxy side, as the probe ran it
WORLD_PARTITION_GRID_SIZE = 2
# the actor must land on build.json's corner to float noise, in cm
LOCATION_TOL_CM = 0.01

# a plain sun, so a lit frame shows the ground without a lighting build. low from the north-west.
# a real date's sun is its own experiment
SUN_ROTATION_DEG = {"pitch": -35.0, "yaw": 45.0, "roll": 0.0}
# set for the frames, not for a real day: the frame capture renders one view with no exposure of its own
# and does not apply an exposure volume (lane 2b step 4 measured it: a 100 000 lux sun at a fixed ev100 15,
# and at a manual -14 ev, both came back pure white). at 10 lux the lit ground reads
SUN_INTENSITY_LUX = 10.0
# a sky atmosphere draws the sky and the haze over distance, lit by the sun
SKY_ATMOSPHERE = True
# the sky light only fills the shadows. real-time capture stays off: the frame capture keeps a stale
# capture of the atmosphere that washed every frame out white (lane 2b step 4), and a still capture
# made in the commandlet comes back black, so for now the shadows get no fill
SKY_LIGHT_INTENSITY = 1.0
SKY_LIGHT_REAL_TIME_CAPTURE = False
SKY_LIGHT_LOWER_HEMISPHERE = (0.25, 0.25, 0.25)

# the preview material: one weight-blended flat colour per paint layer, nothing else
PREVIEW_MATERIAL_NAME = "M_s2s_preview"

# the ground material: each paint layer's installed surface, blended by the paint weights
GROUND_MATERIAL_NAME = "M_s2s_ground"
# where fab installs megascans surfaces, and the size that carries a height map. the mid size (2K,
# tier_2) has none: its material points at the engine's default displacement texture (lane 2b step 1)
FAB_SURFACES_ROOT = "/Game/Fab/Megascans/Surfaces"
SURFACE_TIER = "High"
SURFACE_TIER_DIR = "tier_1"
SURFACE_TEXTURE_SIZE = "4K"
# texture suffixes. ORM holds ambient occlusion in red, roughness in green, metallic (all 0) in blue.
# H is one channel, read as alpha the way the megascans master material reads it
SURFACE_TEXTURES = {"base_colour": "B", "normal": "N", "orm": "ORM", "height": "H"}
# route A: where layers meet, the higher parts of one show through the other. off is a plain weight blend
GROUND_HEIGHT_BLEND = True
# a world-axes layer weights its three projections by the ground's normal to this power, so a wall
# takes the side projection and flat ground the top one
WORLD_AXES_SHARPNESS = 4.0
# a layer with no surface keeps its build.json colour, with a plain normal and this roughness
NO_SURFACE_ROUGHNESS = 0.8

# route C: real relief on a nanite landscape from the same height maps. experimental, off by default.
# magnitude and centre are the megascans master material's own (M_MS_Srf displacement_scaling), centred
# so the measured surface stays the middle of the relief
GROUND_DISPLACEMENT = False
DISPLACEMENT_MAGNITUDE_CM = 4.0
DISPLACEMENT_CENTER = 0.5
