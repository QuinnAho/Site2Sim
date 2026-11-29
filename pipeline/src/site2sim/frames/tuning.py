"""design numbers for the frame maths, all in one place so a design change is a data change.

engine facts (section sizes, the uint16 layout, centimetres) live beside the code that uses them,
since nobody gets to tune those.
"""

# the site centre is rounded so the projection string is the same on every run and machine.
# 6 decimals moves the centre by at most about 0.11 m.
SITE_CENTRE_DECIMALS = 6

# z scale rule: room above the measured relief so a later, slightly taller dem still fits
Z_SCALE_HEADROOM = 0.10
# round the z scale up to a tidy number, a person reads it in the editor
Z_SCALE_MULTIPLE = 5
# below this the step is so fine it buys nothing and a flat site still gets some range
Z_SCALE_MIN = 5

# world anchor: how far a site's far corner may sit from the anchor its frame is centred on.
# a transverse mercator's scale grows as 1 + d^2 / (2 R^2) with distance d from its centre, so a level
# far from the anchor comes out a little too big. 25 km keeps that under 7.7 parts per million, under
# 8 mm per km. the engine's world bound never binds: HALF_WORLD_MAX is 4.4e12 cm, about 44 million km
# from the origin (EngineDefines.h, see ENGINE_HALF_WORLD_MAX_CM in frames/anchor.py).
ANCHOR_MAX_DISTANCE_M = 25_000.0
# the scale error the limit above is held to, checked against proj's own scale factor in the tests
ANCHOR_MAX_SCALE_ERROR = 1e-5
