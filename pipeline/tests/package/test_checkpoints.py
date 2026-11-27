"""the checkpoint pick: seeded, on vertices, placed by build.json's numbers, and covering the rules."""

import numpy as np

from site2sim.process import checkpoint_tuning as C
from site2sim.process.checkpoints import pick_checkpoints, start_block, vertex_cm

NAMES = ["forest_floor", "water_bed"]


def build(n=40):
    # 1 m quads, z scale 25: one step is 25 / 128 = 0.1953125 cm. vertex 0 sits at (-2000, -2000) cm
    return {"site_id": "t", "engine_axes": "X east, Y south, Z up, centimetres",
            "location_cm": {"x": -2000.0, "y": -2000.0, "z": 25000.0},
            "scale_cm": {"x": 100.0, "y": 100.0, "z": 25.0},
            "height_encoding": {"mid_value": 32768, "steps_per_scale": 128}}


def site(n=40):
    # gentle slope east, one cliff step between cols 29 and 30, and a water patch rows 10..14, cols 5..9
    v = (32768 + np.arange(n)[None, :] * 10 + np.zeros((n, 1), int)).astype(np.uint16)
    v[:, 30:] += 2000
    w = np.zeros((2, n, n), np.uint8)
    w[0] = 255
    w[1, 10:15, 5:10], w[0, 10:15, 5:10] = 255, 0
    w[1, 25, 15], w[0, 25, 15] = 100, 155  # one blend vertex, off the middle of the forest
    return v, w


def test_vertex_cm_by_hand():
    # col 3, row 5, value 32768 + 128: x -2000 + 300, y -2000 + 500, z 25000 + 128 * 25 / 128 = 25025
    assert vertex_cm(build(), 3, 5, 32768 + 128) == (-1700.0, -1500.0, 25025.0)


def test_pick_is_seeded_counted_and_covers_the_rules():
    v, w = site()
    a = pick_checkpoints(v, w, NAMES, build(), 7)
    b = pick_checkpoints(v, w, NAMES, build(), 7)
    other = pick_checkpoints(v, w, NAMES, build(), 8)
    names = [p["name"] for p in a["heights"]]
    print(names[:16], len(a["weights"]))
    assert a == b and a != other
    assert len(a["heights"]) == C.HEIGHT_POINTS and len(a["weights"]) == C.WEIGHT_POINTS
    assert len(set(names)) == len(names)
    m = C.MARGIN_VERTICES
    assert all(m <= p["row"] < 40 - m and m <= p["col"] < 40 - m for p in a["heights"] + a["weights"])
    # the steepest ground is the cliff: its first pick sits on col 29 or 30
    steep = next(p for p in a["heights"] if p["name"] == "steep_001")
    assert steep["col"] in (29, 30)
    # the water patch's middle is row 12, col 7, in both lists, with its weights read off the images
    mid = next(p for p in a["weights"] if p["name"] == "water_bed_middle")
    assert (mid["row"], mid["col"]) == (12, 7) and mid["weights"] == {"forest_floor": 0, "water_bed": 255}
    assert any(p["name"] == "water_bed_middle" for p in a["heights"])
    # the one blend vertex is picked as a blend
    assert any(p["name"].startswith("blend_") and (p["row"], p["col"]) == (25, 15) for p in a["weights"])
    for p in a["heights"]:
        want = vertex_cm(build(), p["col"], p["row"], v[p["row"], p["col"]])
        assert (p["x_cm"], p["y_cm"], p["z_cm"]) == want


def test_no_paint_layers_gives_heights_only():
    v, _ = site()
    d = pick_checkpoints(v, None, NAMES, build(), 1)
    assert len(d["heights"]) == C.HEIGHT_POINTS and d["weights"] == [] and d["paint_layers"] == []


def test_start_sits_over_the_centre_vertex_facing_north():
    # 40 x 40: the centre vertex is row 19, col 19, value 32768 + 190: z 25000 + 190 * 25 / 128 = 25037.109375
    # x, y = -2000 + 1900 = -100. the start is 2 m above that, yaw -90 since engine y points south
    v, _ = site()
    s = start_block(v, build())
    print(s)
    assert s["vertex"] == {"col": 19, "row": 19} and s["ground_cm"] == 25037.109375
    assert s["location_cm"] == {"x": -100.0, "y": -100.0, "z": 25237.109375} and s["yaw_deg"] == -90.0
