"""engine coordinates: site metres (east, north, up) to unreal centimetres (X east, Y south, Z up)."""

from __future__ import annotations

import numpy as np

CM_PER_M = 100
# unreal yaw 0 looks along +X (east) and grows toward +Y (south), so a compass heading is 90 ahead
HEADING_TO_YAW_DEG = -90.0


def site_to_engine(east, north, up):
    """metres to centimetres. Y flips because unreal is left-handed with Y pointing south."""
    return east * CM_PER_M, -north * CM_PER_M, up * CM_PER_M


def engine_to_site(x, y, z):
    return x / CM_PER_M, -y / CM_PER_M, z / CM_PER_M


def heading_to_yaw(heading_deg):
    """compass heading (0 north, 90 east) to unreal yaw in (-180, 180]. scalar or array."""
    w = np.mod(np.asarray(heading_deg, dtype=np.float64) + HEADING_TO_YAW_DEG, 360.0)
    # mod gives [0, 360), fold the top half down so 180 stays 180 and 180.5 becomes -179.5
    yaw = np.where(w > 180.0, w - 360.0, w)
    return float(yaw) if yaw.ndim == 0 else yaw


def yaw_to_heading(yaw_deg):
    """unreal yaw to compass heading in [0, 360). scalar or array."""
    h = np.mod(np.asarray(yaw_deg, dtype=np.float64) - HEADING_TO_YAW_DEG, 360.0)
    return float(h) if h.ndim == 0 else h
