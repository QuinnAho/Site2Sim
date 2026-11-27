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
