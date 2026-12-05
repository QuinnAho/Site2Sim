"""site2sim's build steps: each reads unreal/build.json from a site package and builds one part of a level.

one file per step. a step works nothing out: every number comes from build.json or, for engine-only
choices like the sun, from tuning.py. everything a step makes carries its tag, so a rerun can clear and
redo that step alone.
"""

# every step a run may name, as module names in this package
STEPS = ("step_terrain", "step_sun", "step_light", "step_start", "step_preview_material",
         "step_ground_material", "step_trees", "step_scatter", "step_grass", "step_wind")
# the steps a run makes when it names none, in build order. the preview material is for frames only, and
# step_sun is the plain fallback for step_light, so both run only by name. one sky module per build
# the scatter step only builds the graph and its volume, `s2sue build` then runs the graph in an editor
# step_grass does nothing while tuning.SCATTER_GRASS is off
# the trees go before the scatter, which still reads its tree points from the same table
# step_wind does nothing while tuning.FOLIAGE_WIND is off
DEFAULT_STEPS = ("step_terrain", "step_light", "step_start", "step_ground_material", "step_trees", "step_scatter",
                 "step_grass", "step_wind")
