"""engine-side design numbers. none of them is map data, which all comes from build.json."""

# every actor a step makes carries this tag plus the step's name, e.g. s2s.step_terrain
TAG_PREFIX = "s2s."
# the one edit layer create_landscape makes
EDIT_LAYER = "Layer"
# create_landscape's world partition grid size, in components per streaming proxy side, as the probe ran it
WORLD_PARTITION_GRID_SIZE = 2
# the actor must land on build.json's corner to float noise, in cm
LOCATION_TOL_CM = 0.01
# console variables the terrain step sets before the edit layer merge. the merge packs each weightmap in a
# render graph transient texture (LandscapeEditLayers.cpp, "PackedWeightmap") and its first draw loads
# what was there. with the transient allocator on, the dev pc's 8 gb card on d3d12 hands back two-valued tiles with
# texels swapped inside 8 x 4 blocks, 300 vertices on hocking_hills. off, the merge matches the masks
# (lane 2d, the merged weights). a correctness fix, so no switch. ue/Config/DefaultEngine.ini holds the same
# values under [SystemSettingsEditor] for paint strokes by hand (D-038), and test_merge_config keeps them equal
LANDSCAPE_MERGE_CVARS = {"r.RDG.TransientAllocator": 0}

# a plain sun, so a lit frame shows the ground without a lighting build. low from the north-west.
# a real date's sun is its own experiment
SUN_PITCH_DEG = -35.0
SUN_YAW_DEG = 45.0
# worked out from the two above (tuning_override.derive), so `--tuning` on either reaches every preset
SUN_ROTATION_DEG = {"pitch": SUN_PITCH_DEG, "yaw": SUN_YAW_DEG, "roll": 0.0}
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

# the light step: one named look, a preset of plain numbers. step_light applies the preset LIGHT_PRESET
# names and works nothing out. a second look (overcast, a real date's sun) is a new preset, not a new step.
# every part has its own switch, so one can be turned off or swapped alone.
LIGHT_PRESETS = {
    "clear_day": {
        # a clear midday sun is 100 000 to 120 000 lux on the ground. the disc is the sun's real 0.53 degrees.
        # the direction is the plain sun's, not a real date's (that is its own experiment)
        "sun": {"on": True, "lux": 110_000.0, "disc_deg": 0.53, "rotation_deg": SUN_ROTATION_DEG,
                "atmosphere_sun": True},
        "atmosphere": {"on": True},
        # real-time capture keeps the sky light matched to the atmosphere as the sun moves. the lower
        # hemisphere is the ground's job: lumen bounces the real ground
        "sky_light": {"on": True, "intensity": 1.0, "real_time_capture": True},
        # height fog for the haze of a clear day: 30 km visibility, thinning with a 1 km scale height. the
        # engine divides both stored numbers by 1000 (SceneCore.cpp), step_light's rules do the units
        "fog": {"on": True, "visibility_km": 30.0, "scale_height_m": 1000.0, "max_opacity": 1.0,
                "volumetric": False},
        # volumetric clouds, off until their cost is measured and the owner has seen them
        "clouds": {"on": False},
        # one unbound volume. manual exposure through the physical camera. the sunny-16 rule says 15, but
        # calibrated on this level (lane 2c, 3 rounds, only this number moved) 15 left the dark leaf-litter
        # ground near black. recalibrated once the frames showed the sky's fill (lane 2c fix round, 2 rounds):
        # 12.5 keeps gravel from washing out and the gorge's shade readable. auto and local exposure off so
        # two runs match. bloom and vignette off: a sensor, not a lens
        "exposure": {"on": True, "ev100": 12.5, "fstop": 8.0, "iso": 100.0, "bloom": 0.0, "vignette": 0.0,
                     "lumen_gi": True, "lumen_reflections": True},
    },
}
# lane gp step 2: with the ground's scans brought to published albedos (GROUND_ALBEDO_CALIBRATE), the leaf
# litter is no longer near black, so the exposure goes back to the sunny-16 rule, ev100 15 for a clear sun.
# 12.5 was 2.5 stops over it and washed a 0.18 albedo trail and a 0.06 soil scan to white (frames s2b). the
# same clear day otherwise. switch the calibration off and the old preset and look come back together.
# off for now: with the trees in, sunny 16 left the shade under the canopy pure black (frames
# after_calib_sunny16, 8 of 25 poses over the 20% black limit), so it waits for the owner's pick
LIGHT_PRESETS["clear_day_sunny16"] = {**LIGHT_PRESETS["clear_day"],
                                      "exposure": {**LIGHT_PRESETS["clear_day"]["exposure"], "ev100": 15.0}}
GROUND_ALBEDO_CALIBRATE = False
# worked out by tuning_override.derive, at the end of this file and again after a build's --tuning:
# clear_day_sunny16 if GROUND_ALBEDO_CALIBRATE else clear_day. name it in --tuning to pin it
LIGHT_PRESET = ""
# the exposure the volume holds (light_rules.exposure_settings). "manual" is the one fixed ev100 of the
# preset, set for open ground. "auto" is the histogram method, a camera's meter: it picks the exposure per
# frame inside the range below, so a lit gap and the shade under a canopy both read. the range is EV100 here,
# not luminance, because ue/Config/DefaultEngine.ini sets r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange
# (Scene.h, PostProcessEyeAdaptation.cpp). 15 is the sunny 16 rule for open sunlit ground, 7 covers deep
# shade under a closed canopy on an overcast day, a sunlit day's forest floor meters near 9.5 to 10
EXPOSURE_MODE = "manual"
EXPOSURE_AUTO_MIN_EV100 = 7.0
EXPOSURE_AUTO_MAX_EV100 = 15.0
# stops added to the metered exposure, auto only
EXPOSURE_AUTO_COMPENSATION = 0.0
# stops per second the eye adapts brighter and darker, the engine's own defaults (Scene.cpp)
EXPOSURE_AUTO_SPEED_UP = 3.0
EXPOSURE_AUTO_SPEED_DOWN = 1.0
# local exposure: a contrast scale of 1 leaves the image as the exposure makes it (off). the trial is 0.8
# each, which lifts the shade and eases the highlights. the method is the engine's default, "bilateral",
# the alternative is "fusion", marked experimental in Scene.h
LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST = 1.0
LOCAL_EXPOSURE_SHADOW_CONTRAST = 1.0
LOCAL_EXPOSURE_METHOD = "bilateral"
# bloom is off, a sensor not a lens. the alternative is the engine's default, 0.675 (Scene.cpp)
BLOOM_INTENSITY = 0.0
# the console variables the light step reads back and records: which lumen tracing runs, the shadows, and
# that megalights is off
LIGHT_READBACK_CVARS = ("r.Lumen.HardwareRayTracing", "r.RayTracing", "r.Shadow.Virtual.Enable",
                        "r.MegaLights.EnableForProject", "r.DynamicGlobalIlluminationMethod",
                        "r.ReflectionMethod")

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

# lane gp step 2, the surface. each part has its own switch, and every switch off gives the material as it
# was before the lane. starting values from [[Ground Blending State of the Art]] (Recipe), then tuned from
# frames as the lane note says. none of these moves a weight where it is 0 or 1, or the measured surface
# the engine's own tiling noise, used by every part that wants a noise (no install, no map data)
NOISE_TEXTURE = "/Engine/EngineMaterials/T_Default_MacroVariation.T_Default_MacroVariation"
# it is a 2048 px srgb stain pattern, not a smooth noise, so every read takes a fixed mip. its linear red
# mean and spread per mip, measured on the exported texture (lane gp step 2, green and blue within 0.013),
# stretch a read to 0..1 over NOISE_SPREAD_SIGMA spreads each side of the mean
NOISE_STATS = {0: (0.489, 0.217), 3: (0.489, 0.153), 4: (0.489, 0.123), 5: (0.489, 0.090),
               6: (0.489, 0.060), 7: (0.489, 0.042)}
NOISE_SPREAD_SIGMA = 2.0
# S1.1 macro variation: noise samples for the whole material, after the layer blend. base colour and
# roughness are multiplied by lerp(lo, hi, n), n the mean of the reads at three scales. a fourth read moves
# the hue between a warm, drier tint and a cool one (linear rgb multipliers). the research's 0.8 to 1.2
# could not be seen in frames (lane gp step 2, round 1), so the range is wider, and darker than lighter:
# 1.5 washed sunlit bare soil to white (frames s2b). a mip 6 read has a texel of
# a 32th of its tile, so the tiles are large enough that the patches are tens of metres and show from the air
GROUND_MACRO = True
MACRO_TILES_M = (600.0, 160.0, 35.0)
MACRO_CHANNELS = ("R", "G", "B")
MACRO_MIPS = (6, 6, 5)
MACRO_COLOUR_RANGE = (0.55, 1.15)
MACRO_ROUGHNESS_RANGE = (0.9, 1.1)
MACRO_HUE_TILE_M = 300.0
MACRO_HUE_CHANNEL = "R"
MACRO_HUE_MIP = 6
MACRO_HUE_TINTS = ((1.12, 1.0, 0.8), (0.88, 1.0, 1.1))
# S1.2 distance blend: past the fade a top layer's base colour also reads its own texture this many times
# larger, mixed in by camera distance, so a 1 m tile does not repeat into one flat colour from the air
GROUND_DISTANCE_BLEND = True
DISTANCE_FADE_M = (20.0, 150.0)
DISTANCE_TILE_SCALE = 8.0
DISTANCE_MIX = 0.5
# and the roughness goes this far toward DISTANCE_ROUGHNESS past the fade: a far mip of a normal map is
# flat, so a rough scan shines like a smooth one from the air
DISTANCE_ROUGHNESS = 0.95
DISTANCE_ROUGHNESS_MIX = 0.7
# S1.3 height blending: the height input gets a contrast (CheapContrast's lerp(-c, 1 + c, h), saturated),
# then a noisy band inside the weight ramp, (n - 0.5) * k * 4 * w * (1 - w) on the weight, which is 0 at
# w = 0 and w = 1 (ground_rules.band_height_offset)
GROUND_HEIGHT_CONTRAST = True
HEIGHT_CONTRAST = 2.0
# added to a layer's contrasted height, saturated: a road or a path keeps its core against the litter beside
# it (frames s2b: the leaves took a 3 m asphalt road). a layer not named has 0
HEIGHT_BIAS = {"asphalt": 0.35, "gravel": 0.2, "rock": 0.1}
GROUND_NOISY_BAND = True
BAND_K = 0.5
BAND_TILE_M = 3.0
BAND_CHANNEL = "G"
BAND_MIP = 4
# S1.4 anti-tiling on the worst repeaters: two samples of the layer at offsets that change by a noise
# index, blended across the index's steps (Quilez, texture repetition, technique 3), with the derivatives
# of the plain uv so the mips do not seam. offsets only, no rotation, so the normal maps stay right
GROUND_ANTI_TILE = True
ANTI_TILE_LAYERS = ("grass", "forest_floor")
ANTI_TILE_NOISE_TILES = 6.0
ANTI_TILE_STEPS = 8.0
ANTI_TILE_CHANNEL = "B"
ANTI_TILE_BLEND = (0.2, 0.8)
ANTI_TILE_MIP = 6
# S1.5 parallax (the owner asked for parallax ground on 2026-12-05): each top layer's uv moves toward the
# camera by its own height map, the engine's BumpOffset, one more height read per layer (two on an
# anti-tiled one). the relief is the megascans master material's displacement (DISPLACEMENT_MAGNITUDE_CM),
# so the depth shown is the scan's own. shading only: no vertex, height or collision moves (D-022)
GROUND_PARALLAX = True
PARALLAX_LAYERS = ("forest_floor", "grass", "bare_soil", "gravel", "water_bed")
PARALLAX_RELIEF_CM = 4.0
PARALLAX_REFERENCE = 0.5
# S1.6 the blend divided by the layers' shares where their sum is under 1. the engine normalises only a sum
# over 1, so with contrast on, where every layer's adjusted share is low at once the ground went black (the
# black specks in frames s2_wet, Epic's black spots). the floor keeps a divide from blowing up
GROUND_RENORMALISE = True
RENORMALISE_FLOOR = 0.01
# the weight check (tools/site2sim-ue/weights_frame.py): name up to three layers and the material draws
# them flat red, green and blue, every other layer black, no specular, the height blend and band as they
# are and no value changes. a check build only, empty for every real one
GROUND_DEBUG_WEIGHTS = ()
# the debug colours glow at this many times their colour, unlit: an exposure of ev100 e scales light by
# about 1 / (1.2 * 2 ^ e), so this shows a full channel at about 0.14 (1000 at 12.5)
# worked out by tuning_override.derive from the preset's ev100
DEBUG_EMISSIVE = 0.0
# physically based: each layer's scan brought to a real albedo. the scans' base colours are de-lit and
# darker than measured ground (the leaf scan 0.019 is under charcoal's 0.04), so each layer's colour is
# times target / measured, hue kept. measured: the scan's linear mean luminance, the base colour texture
# exported and read (lane gp step 2) or the asset catalogue's mean_albedo. targets, linear:
# bare soil 0.17 (Lagarde, "feeding a physically based shading model", 2011, from wikipedia's albedo table),
# worn asphalt 0.12 (same table, fresh 0.04), grass 0.12 (physicallybased.info grass, spectraldb 01110 and
# 00633, luminance of 0.105, 0.133, 0.041). leaf litter and the sandstone have no published value found:
# starting values, marked so
SCAN_ALBEDO_MEASURED = {"ulzoadon": 0.019, "oilpq0": 0.102, "sgekddoa": 0.058, "wgoradh": 0.081,
                        "tkbhfjyaw": 0.183, "tkjlddjcw": 0.025, "peDhI20": 0.030, "xlpnffacc": 0.0443}
LAYER_ALBEDO_TARGET = {
    # measured oak leaf litter (tools/site2sim-ue/probes/gg_lift.json oak_litter_measured, its source there),
    # block 3 (D-072). it was 0.09, a starting value with no published leaf litter albedo found
    "forest_floor": 0.154,
    "grass": 0.12,          # physicallybased.info grass
    "bare_soil": 0.17,      # bare soil, Lagarde 2011
    "rock": 0.15,           # starting value, a tan sandstone, no published value found
    "gravel": 0.17,         # the dirt trail scan, bare soil, Lagarde 2011
    "asphalt": 0.12,        # worn asphalt, Lagarde 2011
    "water_bed": 0.17,      # bare soil, Lagarde 2011, darkened by the wet score where it is wet
}
# grass calibration (lane gp, "Grass contrast", 2026-12-05): the owner saw the lawn brighter and more
# saturated than what sits around it. measured first, see the lane note's table. the scan itself is near
# the published grass (mean luminance 0.104 against 0.12, physicallybased.info), its speckle at the viewing
# distances is under the aerial lawn's, so the lawn sat out of place by its brightness and saturation
# against dark neighbours at an exposure 2.5 stops over sunny 16. each value is per layer and a scale of 1
# is no node in the material. switch off and the layer is the scan as it was.
# off until its frames exist and the owner has seen them: its material nodes have never run in Unreal.
GROUND_LAYER_CALIBRATE = False
LAYER_CALIBRATION = {
    "grass": {
        # linear albedo shown at the exposure in LIGHT_PRESET. 0.102 scan to 0.05: the aerial image's lawn is
        # 0.54 of its asphalt in luminance (paint layer over 0.9, canopy under 2 m, shadow out), the frame
        # read 1.10 from the air, so 0.102 * 0.54 / 1.10 = 0.050. with GROUND_ALBEDO_CALIBRATE on the
        # published 0.12 (LAYER_ALBEDO_TARGET) is used instead and this is skipped
        "brightness_target": 0.05,
        # linear chroma kept: the scan's colour sits 0.76 to 0.86 of the way from grey that the published
        # grass colour (0.105, 0.133, 0.041 linear, physicallybased.info) does, mean 0.84 over the blue,
        # green and red offsets
        "saturation_scale": 0.84,
        # speckle: scan 0.25 at 2 m and 0.15 at 10 m (rms of luminance over mean, box blur of a pixel's
        # footprint), the aerial lawn 0.19 at 1 m, so no cut is measured: 1 (starting value)
        "contrast_scale": 1.0,
    },
}
# each scan's mean linear base colour (r, g, b), the base colour texture exported and read (lane gp), the
# point the contrast scale pivots on
SCAN_MEAN_RGB = {"oilpq0": (0.0860, 0.1172, 0.0247)}
# a layer's base colour times a linear colour, for a scan whose albedo is off its real ground's (step 3,
# the trail). empty is the scans as they are
SURFACE_TINT = {}
# S2 wet: darker and smoother where build.json's wet score is high (unreal/wet.png, one pixel per vertex),
# by Lagarde's porous wet surface ("water drop 3b, physically based wet surfaces", 2013): factor =
# lerp(1, 0.2, porosity), albedo times lerp(1, factor, wet level), roughness times lerp(1, factor,
# 0.5 * wet level) (ground_rules.wet_factors). 0.2 is his. the score is how wet ground tends to be, not
# standing water, so the wet level is the score times WET_LEVEL_MAX, tuned from frames
GROUND_WET = True
WET_TEXTURE_NAME = "T_s2s_wet"
WET_DARKEST = 0.2
WET_LEVEL_MAX = 1.0
# the score's median on the real site is 0.34, so ground under this score stays dry and the wet level ramps
# from here to WET_LEVEL_MAX at 1 (ground_rules.wet_level). tuned from frames, no source
WET_DRY_BELOW = 0.4
# porosity per paint layer, 0 to 1. Lagarde says 0.5 may be the more physical top of the scale, so soils sit
# there. grass blades shed water, so less. a layer not named takes WET_POROSITY_DEFAULT
WET_POROSITY = {"forest_floor": 0.5, "grass": 0.25, "bare_soil": 0.5, "rock": 0.4, "gravel": 0.5,
                "asphalt": 0.4, "water_bed": 0.5}
WET_POROSITY_DEFAULT = 0.5
# S2 moss on rock: a green tint on the rock layer only, where the ground is steeper than the start, in
# patches from the noise. a value change inside the rock layer, no new layer
GROUND_MOSS = True
MOSS_LAYER = "rock"
MOSS_SLOPE_DEG = (40.0, 15.0)
MOSS_TINT = (0.45, 0.7, 0.3)
MOSS_COVER = 0.8
MOSS_TILE_M = 5.0
MOSS_CHANNEL = "G"
MOSS_MIP = 5

# route C: real relief on a nanite landscape from the same height maps. experimental, off by default.
# magnitude and centre are the megascans master material's own (M_MS_Srf displacement_scaling), centred
# so the measured surface stays the middle of the relief
GROUND_DISPLACEMENT = False
DISPLACEMENT_MAGNITUDE_CM = 4.0
DISPLACEMENT_CENTER = 0.5

# the ground scatter (lane 2d). a PCG graph built by script from build.json's scatter block, one volume over
# the patch. the per-class numbers are the package's, these are the engine-side choices of how to place them
SCATTER_GRAPH_NAME = "PCG_s2s_scatter"
# the volume's name in the outliner, so selecting it and pressing F flies to the patch
SCATTER_ACTOR_LABEL = "S2S_Scatter"
# where fab installs megascans meshes. a scan's folder ends in _<scan id>
FAB_MESH_ROOTS = ("/Game/Fab/Megascans/3D", "/Game/Fab/Megascans/Plants")
# the cluster copied onto every tree: a disc this wide around the trunk (the Electric Dreams shape).
# sized so the 381 trees of the example patch cover about its forest floor
SCATTER_CLUSTER_RADIUS_M = 5.5
SCATTER_CLUSTER_SEED = 2026
# points the forest floor aims to copy into the patch per stored instance a class's budget holds. the weight
# and slope filters drop some, measured at 8 to 18% on the real site, so a little over one.
SCATTER_FLOOR_RAW_PER_BUDGET = 1.1
# the base the per-class sampler seeds are made from
SCATTER_SAMPLER_SEED = 4242
# a class at least this tall at its largest scale gets collision, smaller ones none (the brief: under 1 m)
SCATTER_COLLISION_MIN_CM = 100.0
# the volume's z covers every height the landscape can hold, plus this
SCATTER_VOLUME_Z_MARGIN_CM = 1000.0
# a PCG volume's brush is a 200 cm cube at scale 1
PCG_VOLUME_HALF_CM = 100.0
# how long the generate run waits for the graph before it fails
SCATTER_GENERATE_TIMEOUT_SEC = 600.0

# what the owner sees on opening the level (the scatter lane's loading fix). the level is world partition, so
# the ground and the plants load only where a region is loaded. the area volume covers the patch: select it
# and press Load in Details. the view camera is not spatially loaded: right click it and Pilot.
SCATTER_AREA_LABEL = "S2S_Scatter_Area"
SCATTER_VIEW_LABEL = "S2S_View_Scatter"
# the camera's eye height over the ground, a person standing
SCATTER_VIEW_EYE_CM = 170.0
# a little nose down, as the capture poses are
SCATTER_VIEW_PITCH_DEG = -8.0
SCATTER_VIEW_FOV_DEG = 70.0
# the standing tree stays this far inside the patch edge
SCATTER_VIEW_INSET_CM = 2500.0
# the ground is judged flat by the trees this near it
SCATTER_VIEW_NEAR_CM = 1000.0
# the camera stands this far in front of its tree, clear of the trunk (lane 2e: the widest trunk is about
# 0.4 m times a scale of 1.85, 74 cm). on the flattest ground the step picks, the ground moves little in 2 m
SCATTER_VIEW_TRUNK_CLEAR_CM = 200.0

# grass through the engine's landscape grass types, its own step. off until the owner has seen it.
# step_grass reads build.json's ground_cover (lane gp step 3 part 2): one grass type per grass_type group
SCATTER_GRASS = False
# a grass blade's wind (world position offset) stops this far from the camera, and the shadow it casts is
# cached as rigid. small cover casts no dynamic shadow: under a canopy it reads as noise and costs a lot
GRASS_WPO_DISABLE_CM = 2000
# the grass_type groups the step draws (the owner's steer of 2026-12-05: the lawn and the rough grass cover
# their regions first, the forbs and the moss wait). a group not named here gets no grass type
# the list takes any ground cover group name, whatever its route in the package (floor_fern, floor_forb, moss):
# its enabled static classes are drawn as grass varieties with the class row's density, scale and cull. its
# megaplant classes are skipped and counted. with SCATTER_PLANTS on too, a group named here is not stored
GRASS_GROUPS = ("lawn", "rough_grass")
# names a package may lack without the step raising: the defaults, which only some sites have
GRASS_GROUPS_OPTIONAL = ("lawn", "rough_grass")
# a small experiment, its own switch, off: the leaf litter as a grass type on the forest floor. research on
# parallax leaves in the ground material may take its place
GRASS_LEAF_LITTER = False
GRASS_LEAF_LITTER_GROUP = "leaf_litter"
GRASS_DYNAMIC_SHADOW = False
# lane gg block 3 (D-072): the leaf litter group's varieties. "leaf_tile" is the owner's pick of 2026-12-07,
# the leaf tile and its sticks (grass_source_leaf_tile.py). the alternative is "scans", the group's own scan
# rows as every other group (grass_source_scans.py). only read while GRASS_LEAF_LITTER is on
GRASS_LEAF_LITTER_SOURCE = "leaf_tile"
# the leaf tile's numbers live in its recipe, site2sim_build/gg_tile.json (leaf_tile.py reads it). the names
# below pick or override for one build, none holds a recipe number.
# the variant. "" is the recipe's own default_variant (open 70 pulled by distance, the owner's pick). the
# alternatives are the recipe's other variants, e.g. "opaque_open70" (no pull) or "opaque_130_pulld" (closed)
LEAF_TILE_VARIANT = ""
# where the makers put the tile and its sticks and the build loads them: one folder under /Game/Sites/ that
# no level's build clears (block 3 scope, pick 3). the alternative "/Game/Sites/_probe" is the fixture's
LEAF_TILE_ROOT = "/Game/Sites/_shared"
# times every tile variety's density. 1.0 is the recipe's own (placement.varieties, 50 per 100 m2 in all,
# picked in part c). under 1 thins the leaves, over 1 thickens them, the cover map still bounds them
LEAF_TILE_DENSITY_SCALE = 1.0
# times every tile variety's end cull. 1.0 is the recipe's own spread (placement.varieties, part f, sized to
# 3 ms in part e). the alternative is a longer field at more cost
LEAF_TILE_END_CULL_SCALE = 1.0
# the sticks' size range, two numbers. () is the recipe's own (sticks.scale, a pick in part h second run).
# the alternative is any [lo, hi] with 0 < lo <= hi, the grass system's uniform scale
LEAF_STICKS_SCALE = ()
# times the sticks' density. 1.0 is the recipe's own for the variant (sticks.density_per_100m2, by
# sticks_like). 0 drops the sticks
LEAF_STICKS_DENSITY_SCALE = 1.0
# the pull by distance (pull.by_distance, a first try in part h second run, not tuned). a value under 0 is
# the recipe's own and leaves the tile's materials as they were made. a value of 0 or more is set on per
# level copies of the tile's slots, so the shared tile never changes. near and far in m, share 0 to 1
LEAF_PULL_NEAR_M = -1.0
LEAF_PULL_FAR_M = -1.0
LEAF_PULL_SHARE = -1.0

# the plant branch (lane gp step 3 part 2): build.json's pcg cover groups as stored instances, a surface
# sampler per class read through its group's cover map. off until the owner has seen it
SCATTER_PLANTS = False
# the older scatter branches the cover groups take the place of when the plant branch is on: the clusters
# copied onto tree points (ferns, litter, mossy stones) and the rocks by paint weight (talus, stream stones)
SCATTER_PLANTS_REPLACES = ("clusters_on_trees", "rocks")
# a sampler point's half size in cm. the sampler's cells are at least twice it, so the default 50 cm caps a
# sampler at 1 point per m2 (PCGSurfaceSampler.cpp). 5 cm lets a class reach 100 per m2
PLANT_POINT_EXTENT_CM = 5.0

# one wind for every megascans plant: the pack's own global foliage actor writes its parameter collection,
# which the foliage master material reads (lane gp step 3 part 2, read from the pack's assets). the yaw the
# wind blows toward, in degrees, and the pack's plant wind speed and strength
FOLIAGE_WIND = False
FOLIAGE_WIND_ACTOR = "/Game/Fab/Megascans/Plants/BP_GlobalFoliageActor"
FOLIAGE_WIND_YAW_DEG = 225.0
FOLIAGE_WIND_VALUES = {"Wind Speed Plants": 1.0, "Wind Strength Plants": 1.0}

# the trees (lane 2e). the package says what each tree is and where it stands, these are the engine-side
# choices of how to hold them. trees go into square tile actors this wide, spatially loaded, so loading a
# region of the level loads its trees and no more
TREE_TILE_M = 256.0
TREE_ACTOR_PREFIX = "S2S_Trees"
TREE_OUTLINER_FOLDER = "S2S_Trees"
# a variant's bounds height in the engine must match build.json's to this share, or the build fails
TREE_BOUNDS_TOL = 0.01
# the transform provider every tree component takes, a DynamicWindData asset in the step's folder. wind stays
# at the engine's default (the lane's pick 5)
TREE_WIND_PROVIDER_NAME = "s2s_tree_wind"
# no collision on the trees for now (the lane's pick 4: the flight side is parked)
TREE_COLLISION = False
# each instance carries its row id from trees.csv in this custom data slot, so the check can name it
TREE_ID_SLOT = 0

# content the build must never write. a save that finds one of these dirty fails the build instead (lane 2e:
# nothing is written into the oak pack)
PROTECTED_CONTENT_ROOTS = ("/Game/Megaplant_Library/",)

# the names marked "worked out" above get their values here, after every plain name is set
import sys  # noqa: E402

from site2sim_build import tuning_override as _override  # noqa: E402

_override.derive(sys.modules[__name__], {})
