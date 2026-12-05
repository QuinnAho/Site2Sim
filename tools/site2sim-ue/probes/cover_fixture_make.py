"""lane gp step 3 part 2, the fixture's maps: a 64 x 64 vertex cover map in two versions, and fixture.json.

run with the pipeline's python, from pipeline/:
    uv run python ../tools/site2sim-ue/probes/cover_fixture_make.py <out>
row 0 is the landscape's first row of vertices (engine y min), column 0 its first column (engine x min), the
way the package's cover maps sit on the paint layers' grid. one texel per vertex.
  red    a 4 x 4 block of cover 1 off the centre (rows 10 to 13, columns 40 to 43), read by the grass pin.
         map_b moves it to rows 40 to 43, columns 12 to 15, the change the flush has to pick up
  green  a 16 x 16 block of cover 128/255 (rows 30 to 45, columns 8 to 23), read by the PCG branch
a flipped or shifted read lands outside both blocks, which is the true FAIL.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 64
QUAD_CM = 100.0
ORIGIN_CM = (0.0, 0.0, 10000.0)
RED_BLOCK = (10, 14, 40, 44)  # rows, columns, end exclusive
RED_BLOCK_B = (40, 44, 12, 16)
GREEN_BLOCK = (30, 46, 8, 24)
GREEN_VALUE = 128
# the engine's default grass density, 4 per m2, and the PCG sampler at the same rate
GRASS_DENSITY_PER_100M2 = 400.0
PCG_RATE_PER_M2 = 4.0
# how far a 15 cm cube's pixels reach past its root, seen from 48 m up 33 m off the middle: half its
# diagonal (11 cm) and its height's lean in the frame (10 cm)
BLADE_REACH_CM = 20.0


def maps():
    a = np.zeros((N, N, 4), np.uint8)
    r0, r1, c0, c1 = RED_BLOCK
    a[r0:r1, c0:c1, 0] = 255
    r0, r1, c0, c1 = GREEN_BLOCK
    a[r0:r1, c0:c1, 1] = GREEN_VALUE
    a[..., 3] = 255
    b = a.copy()
    b[..., 0] = 0
    r0, r1, c0, c1 = RED_BLOCK_B
    b[r0:r1, c0:c1, 0] = 255
    return a, b


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    a, b = maps()
    Image.fromarray(a, "RGBA").save(out / "map_a.png")
    Image.fromarray(b, "RGBA").save(out / "map_b.png")
    fx = {"vertices": N, "quad_cm": QUAD_CM, "origin_cm": list(ORIGIN_CM), "map_a": "map_a.png",
          "map_b": "map_b.png", "grass_density_per_100m2": GRASS_DENSITY_PER_100M2,
          "pcg_rate_per_m2": PCG_RATE_PER_M2, "grass_channel": "r", "pcg_channel": "g",
          "blade_reach_cm": BLADE_REACH_CM}
    (out / "fixture.json").write_text(json.dumps(fx, indent=2), encoding="utf-8")
    print(f"cover fixture in {out}: {N} x {N}, red sum a {a[..., 0].sum() / 255:.0f}, "
          f"b {b[..., 0].sum() / 255:.0f}, green sum {a[..., 1].sum() / 255:.2f}")


if __name__ == "__main__":
    main()
