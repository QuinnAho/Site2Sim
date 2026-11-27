"""make the x3 landscape fixture: a 127 x 127 height png, two weight masks and fixture.json.

run with the pipeline's python, from pipeline/:
    uv run python ../tools/ue-kit/probes/make_landscape_fixture.py <out> [<level>]
row 0 of every image is the north edge. heights: a 100 m base rising 20 m from south to north,
plus a 10 m bump centred in the east half, so north and east can be read off the terrain.
it also writes scenario.json for `uekit.py smoke`: points with the exact ground height under them.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from site2sim.frames.grid_transform import vertex_xy
from site2sim.frames.height_encoding import encoding_for_relief
from site2sim.frames.landscape_layout import Layout

# fixture design, all in one place
LAYOUT = Layout(components=2, sections=1, quads_per_section=63)
PITCH_M = 1.0
BASE_M = 100.0
SLOPE_RISE_M = 20.0  # south edge to north edge
BUMP_HEIGHT_M = 10.0
BUMP_EAST_M, BUMP_NORTH_M = 32.0, 0.0  # centre of the east half
BUMP_SIGMA_M = 10.0
LAYERS = ("ProbeWest", "ProbeEast")

# smoke scenario design
DEFAULT_LEVEL = "/Game/Sites/_probe/x3_b"
SCENARIO_POINTS = ("nw", "ne", "sw", "se", "c")  # 4 of 5 sit off the centre height, so flat ground fails
SCENARIO_INSET_M = 0.1  # edge vertices sit on the landscape's border, so step in toward the centre
HEIGHT_TOL_CM = 5.0
# looks north from 150 m south and 200 m up, so the whole square is in frame
POSE = {"name": "south_overview", "location": {"x": 0.0, "y": 15000.0, "z": 20000.0},
        "rotation": {"pitch": -35.0, "yaw": -90.0, "roll": 0.0}, "fov": 60.0,
        "mode": "Unlit", "width": 640, "height": 360}
# a new level has no light, so a Lit frame of it is black. low and from the south east to show the relief
SUN = {"pitch": -35.0, "yaw": 135.0, "roll": 0.0}


def height_at_m(east, north, n, pitch_m):
    """the fixture surface at any site point; the grid and the smoke scenario both read it."""
    _, ytop = vertex_xy(n, pitch_m, 0, 0)
    j = (ytop - north) / pitch_m  # row as a float, 0 at the north edge
    slope = SLOPE_RISE_M * (n - 1 - j) / (n - 1)
    r2 = (east - BUMP_EAST_M) ** 2 + (north - BUMP_NORTH_M) ** 2
    return BASE_M + slope + BUMP_HEIGHT_M * np.exp(-r2 / (2 * BUMP_SIGMA_M**2))


def heights_m(n, pitch_m):
    i, j = np.meshgrid(np.arange(n), np.arange(n))  # i column (east), j row (south)
    east, north = vertex_xy(n, pitch_m, i, j)
    return height_at_m(east, north, n, pitch_m)


def scenario(named, n, pitch_m, level):
    """points stepped in from their vertex, in engine cm: x east, y south (as landscape_common)."""
    points = []
    for key in SCENARIO_POINTS:
        e, nn = named[key]["east_m"], named[key]["north_m"]
        e -= SCENARIO_INSET_M * np.sign(e)
        nn -= SCENARIO_INSET_M * np.sign(nn)
        # adding 0.0 turns a -0.0 into 0.0
        points.append({"name": key, "x_cm": round(e * 100, 3) + 0.0, "y_cm": round(-nn * 100, 3) + 0.0,
                       "z_cm": round(float(height_at_m(e, nn, n, pitch_m)) * 100, 3)})
    return {"level": level, "points": points, "height_tol_cm": HEIGHT_TOL_CM,
            "landscape_resolution": n, "poses": [POSE]}


def masks(n):
    """west and east halves; the middle column is split so the two sum to 255."""
    mid = (n - 1) // 2
    cols = np.arange(n)
    west = np.where(cols < mid, 255, np.where(cols == mid, 128, 0)).astype(np.uint8)
    west = np.tile(west, (n, 1))
    return west, (255 - west).astype(np.uint8)


def named_vertices(n):
    last, mid = n - 1, (n - 1) // 2
    return {"nw": (0, 0), "n": (mid, 0), "ne": (last, 0), "w": (0, mid), "c": (mid, mid),
            "e": (last, mid), "sw": (0, last), "s": (mid, last), "se": (last, last)}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    n = LAYOUT.vertices
    h = heights_m(n, PITCH_M)
    enc = encoding_for_relief(float(h.min()), float(h.max()))
    u16 = enc.encode(h)
    Image.fromarray(u16.astype(np.uint16)).save(out / "height.png")
    west, east = masks(n)
    for name, img in zip(LAYERS, (west, east), strict=True):
        Image.fromarray(img).save(out / f"{name}.png")
    named = {}
    for key, (i, j) in named_vertices(n).items():
        e, nn = vertex_xy(n, PITCH_M, i, j)
        named[key] = {"col": i, "row": j, "east_m": float(e), "north_m": float(nn),
                      "height_m": float(enc.decode(u16[j, i])), "exact_m": float(h[j, i]),
                      "weights": {LAYERS[0]: int(west[j, i]) / 255, LAYERS[1]: int(east[j, i]) / 255}}
    fixture = {"vertices": n, "components": LAYOUT.components, "sections": LAYOUT.sections,
               "quads_per_section": LAYOUT.quads_per_section, "pitch_m": PITCH_M,
               "scale_z": enc.scale_z, "z0_m": enc.z0_m, "step_cm": enc.step_cm,
               "height_png": "height.png", "layers": {name: f"{name}.png" for name in LAYERS},
               "row0": "north", "named": named, "sun": SUN}
    (out / "fixture.json").write_text(json.dumps(fixture, indent=2), encoding="utf-8")
    level = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_LEVEL
    scn = scenario(named, n, PITCH_M, level)
    (out / "scenario.json").write_text(json.dumps(scn, indent=2), encoding="utf-8")
    print(f"fixture in {out}: {n} x {n}, z0 {enc.z0_m} m, scale z {enc.scale_z}, "
          f"heights {h.min():.2f}..{h.max():.2f} m")


if __name__ == "__main__":
    main()
