"""the cover maps' table: one row per plant group and per plant class, and the numbers around them.

lane gp step 3, part 1. the rows are the land-use rule file's ground_cover section and are filled by apply()
at the foot of this module. a change to a factor, a density or a class is a data change in that file, never
a code change. what the rows mean is written in the file's own _about.

the numbers below are not rows. none is measured on a real site yet.
"""

from __future__ import annotations

from site2sim.process.land_use_rules import default_rules

# group name -> its row (route, layers, light, wet, steep, optional open), in the order they are packed
GROUPS: dict[str, dict] = {}
# class name -> its row (the scatter row's fields plus group, kind, enabled, source, license, date)
CLASSES: dict[str, dict] = {}

CHANNELS = 4  # groups per image: R, G, B, A
CHANNEL_NAMES = ("r", "g", "b", "a")
COVER_PNG = "unreal/cover_{}.png"
SCALE_NOTE = "0 to 255 for cover 0 to 1"
# the open ground codes the optional factor list is in order of, code 1 first
OPEN_CODES = (1, 2, 3, 4)
# the wet score values the three wet factors sit at
WET_POINTS = (0.0, 0.5, 1.0)
# the same three points for a named field's factors (cliff_foot, channel)
FIELD_POINTS = WET_POINTS
# the fields a group may name, the layers of the same names
FIELD_NAMES = ("cliff_foot", "channel")
# a "high cover" cell, for the share the build.json block and the lane note print
HIGH_COVER = 0.5
# the most stored instances the enabled ground_plants classes (the pcg groups' ferns and heath, and the
# megaplants) may put on the 256 m patch, read off the cover maps. grass types store nothing. measured on the
# real site in lane gp step 3 part 1: 19,870 on its patch, so 50,000 was about 2.5 times that. step 4 part 1
# adds talus, stream stones and litter, 5,067 on the patch, so the cap rises by 2.5 times that, to 62,500.
# a ceiling, not a target
STORED_CAP_PATCH = 62_500


def files_needed() -> int:
    return -(-len(GROUPS) // CHANNELS)


def channel_of(group: str) -> tuple[int, str]:
    """the image number and channel letter of a group."""
    i = list(GROUPS).index(group)
    return i // CHANNELS, CHANNEL_NAMES[i % CHANNELS]


def apply(rules: dict) -> None:
    """fill the group and class rows from a checked rules dict, in place. no ground_cover section takes the
    default file's."""
    c = rules.get("ground_cover") or default_rules()["ground_cover"]
    GROUPS.clear()
    GROUPS.update({k: {**v, **{f: list(v[f]) for f in ("layers", "light", "wet", "steep", "open") if f in v},
                      **({"fields": {n: list(x) for n, x in v["fields"].items()}} if "fields" in v else {})}
                   for k, v in c["groups"].items()})
    CLASSES.clear()
    CLASSES.update({k: {**v, **{f: list(v[f]) for f in ("scale", "cull_m", "weight")}}
                    for k, v in c["classes"].items()})


apply(default_rules())
