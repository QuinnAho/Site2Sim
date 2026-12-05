"""the debug colour weight check, with no unreal: a flat 11 x 11 vertex ground seen straight down, worked
by hand. camera at (500, 500) cm, 500 cm up, fov 90, 20 x 20 px: the view covers x and y 0 to 1000 cm,
image right is +y and image up is +x, so row v sees x = 1000 - (v + 0.5) * 50."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import weights_frame as W  # noqa: E402

POSE = {"location": {"x": 500.0, "y": 500.0, "z": 500.0},
        "rotation": {"pitch": -90.0, "yaw": 0.0, "roll": 0.0}, "fov": 90, "width": 20, "height": 20}
GROUND = W.Ground(np.full((11, 11), 32768), {"x": 0.0, "y": 0.0, "z": 0.0}, {"x": 100.0, "y": 100.0}, 1.0,
                  32768)


def weights():
    # the layer weighs 255 on vertex columns of x 600 cm and up (index 6 to 10), 0 below
    w = np.zeros((11, 11), np.uint8)
    w[:, 6:] = 255
    return w


def frame(red_rows):
    img = np.zeros((20, 20, 3), np.uint8)
    img[:red_rows, :, 0] = 200
    return img


def test_a_level_camera_looks_along_x_with_z_up():
    fwd, right, up = W.basis({"pitch": 0.0, "yaw": 0.0})
    print(fwd, right, up)
    assert np.allclose(fwd, (1, 0, 0)) and np.allclose(right, (0, 1, 0)) and np.allclose(up, (0, 0, 1))


def test_the_rays_land_where_worked_by_hand():
    x, y = W.hits(POSE["location"], W.rays(POSE), GROUND)
    print(x[0, 0], y[0, 0], x[19, 19], y[19, 19])
    assert np.isclose(x[0, 0], 975) and np.isclose(y[0, 0], 25)
    assert np.isclose(x[19, 19], 25) and np.isclose(y[19, 19], 975)


def test_colour_only_on_weight_passes():
    # rows 0 to 5 see x 975 to 725, all on weight 255
    fails, facts = W.judge(frame(6), [("leaves", weights())], GROUND, POSE, 40, 1)
    print(fails, facts)
    assert fails == []
    assert facts[0].startswith("leaves: 0 pixels on weight 0")


def test_colour_on_weight_zero_fails():
    # rows 0 to 12: only row 12 (x 375) has vertices 3 and 4 and one more each side all at 0, so 20 px
    fails, _ = W.judge(frame(13), [("leaves", weights())], GROUND, POSE, 40, 1)
    print(fails)
    assert fails and fails[0].startswith("leaves: 20 pixels on weight 0")


def test_a_colour_that_shows_nowhere_proves_nothing():
    fails, _ = W.judge(frame(0), [("leaves", weights())], GROUND, POSE, 40, 1)
    print(fails)
    assert "shows nowhere" in fails[-1]
