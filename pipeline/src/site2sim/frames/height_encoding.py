"""height encoding: metres to the landscape's uint16 heights and back.

value = 32768 + (h_cm - z0_cm) * 128 / scale_z, so the range is z0 +- 256 * scale_z cm
and one step is scale_z / 128 cm.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from site2sim.frames.tuning import Z_SCALE_HEADROOM, Z_SCALE_MIN, Z_SCALE_MULTIPLE

# engine facts: the landscape stores uint16 with 32768 at the actor's z, 128 steps per scale unit
MID = 32768
MAX_VALUE = 65535
STEPS_PER_SCALE = 128
CM_PER_M = 100
# one scale unit of z covers 65536 / 128 = 512 cm of full range
RANGE_PER_SCALE_CM = (MAX_VALUE + 1) / STEPS_PER_SCALE


def z_scale_for_relief(relief_m: float) -> int:
    """the z scale (cm per scale unit) that fits `relief_m` of relief with headroom."""
    if relief_m < 0:
        raise ValueError("relief cannot be negative")
    raw = relief_m * CM_PER_M / RANGE_PER_SCALE_CM * (1 + Z_SCALE_HEADROOM)
    # round first so 25.000000000004 from float noise stays 25 and does not jump to 30
    units = math.ceil(round(raw / Z_SCALE_MULTIPLE, 9))
    return max(units * Z_SCALE_MULTIPLE, Z_SCALE_MIN)


@dataclass(frozen=True)
class HeightEncoding:
    z0_m: float  # the landscape actor's z, which encodes to 32768
    scale_z: float  # the landscape's z scale

    def __post_init__(self) -> None:
        if self.scale_z <= 0:
            raise ValueError("z scale must be positive")

    @property
    def step_cm(self) -> float:
        return self.scale_z / STEPS_PER_SCALE

    @property
    def range_m(self) -> tuple[float, float]:
        """lowest and highest heights that encode without clamping."""
        return self.decode(0), self.decode(MAX_VALUE)

    def encode(self, h_m):
        """metres (scalar or array) to uint16. outside the range clamps to 0 or 65535."""
        dh_cm = (np.asarray(h_m, dtype=np.float64) - self.z0_m) * CM_PER_M
        v = np.clip(np.rint(MID + dh_cm * STEPS_PER_SCALE / self.scale_z), 0, MAX_VALUE).astype(np.uint16)
        return int(v) if v.ndim == 0 else v

    def decode(self, v):
        """uint16 (scalar or array) to metres."""
        steps = np.asarray(v, dtype=np.float64) - MID
        h = self.z0_m + steps * self.scale_z / STEPS_PER_SCALE / CM_PER_M
        return float(h) if h.ndim == 0 else h


def encoding_for_relief(min_m: float, max_m: float) -> HeightEncoding:
    """centre z0 on mid relief and pick the z scale for the relief."""
    if max_m < min_m:
        raise ValueError("max height is under min height")
    return HeightEncoding((min_m + max_m) / 2, z_scale_for_relief(max_m - min_m))
