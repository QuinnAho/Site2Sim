"""site2sim's build steps: each reads unreal/build.json from a site package and builds one part of a level.

one file per step. a step works nothing out: every number comes from build.json or, for engine-only
choices like the sun, from tuning.py. everything a step makes carries its tag, so a rerun can clear and
redo that step alone.
"""

# the steps in build order, as module names in this package
STEPS = ("step_terrain", "step_sun", "step_start", "step_preview_material")
