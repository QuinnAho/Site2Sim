"""the geometry judge, with no unreal: frames made by hand, numbers worked out first.

the depth frames are 256 x 192 (4 x 3 tiles of 64), fov 90. a ground plane seen from a camera h cm up and
pitched down by p: a pixel's ray in view space is (a, b, 1), its height relative to the camera is
z (b cos p - sin p), so it meets the ground at z = h / (sin p - b cos p). rays with that not over 0 see sky.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import geometry_judge as G  # noqa: E402

W, H, FOV = 256, 192, 90.0
SKY_CM = 1.0e6


def cfg():
    c = G.config()
    print("judge numbers:", {k: v for k, v in c.items() if not k.startswith("_")})
    return c


def ground_depth(h_cm=364.0, pitch_deg=20.0):
    t = np.tan(np.radians(FOV) / 2)
    b = (1.0 - 2.0 * (np.arange(H) + 0.5) / H) * t * H / W
    p = np.radians(pitch_deg)
    den = np.sin(p) - b * np.cos(p)
    z = np.where(den > 1e-6, h_cm / np.where(den > 1e-6, den, 1.0), SKY_CM)
    return np.repeat(z[:, None], W, axis=1)


def test_flat_ground_fits_its_plane_at_any_pitch():
    c = cfg()
    for pitch in (20.0, 45.0, 89.0):
        r = G.depth_fit(ground_depth(pitch_deg=pitch), FOV, c)
        print(f"pitch {pitch}: {r}")
        assert r["tiles"] > 0
        assert r["max_cm"] < 0.01, "a flat floor must fit its plane to well under a millimetre"
        assert r["rough_share"] == 0.0


def test_sky_tiles_are_left_out():
    c = cfg()
    d = ground_depth()
    rms, _ = G.tile_rms(d, FOV, c)
    print("tile rms, nan is left out:\n", np.round(rms, 4))
    # the horizon sits above the middle of the frame at 20 degrees down with 3:4, so the top row is sky
    assert np.isnan(rms[0]).all()
    assert np.isfinite(rms[-1]).all()


def test_a_checkerboard_offset_of_2_cm_reads_2_cm():
    """a wall 500 cm ahead, every other pixel 2 cm nearer or farther along the view axis (the wall's
    normal): the plane through the mean sits in the middle, every point is 2 cm off it, rms 2 cm."""
    c = cfg()
    yy, xx = np.mgrid[0:H, 0:W]
    d = 500.0 + 2.0 * np.where((yy + xx) % 2 == 0, 1.0, -1.0)
    r = G.depth_fit(d, FOV, c)
    print("checkerboard 2 cm:", r)
    assert r["tiles"] == 12
    assert abs(r["median_cm"] - 2.0) < 0.05
    assert r["rough_share"] == 1.0


def test_bumps_on_one_half_only_follow_the_half():
    """leaves on the east half: a checker of 10 cm along each ray (about 2 to 7 cm off the floor at these
    angles). the west half bare."""
    c = cfg()
    d = ground_depth()
    yy, xx = np.mgrid[0:H, 0:W]
    bump = np.where((xx // 3 + yy // 3) % 2 == 0, 10.0, -10.0)
    east = xx >= W // 2
    d = np.where(east & (d < SKY_CM), d + bump, d)
    hv = G.halves(W, c)
    print("halves:", hv)
    w, e = G.depth_fit(d, FOV, c, hv["west"]), G.depth_fit(d, FOV, c, hv["east"])
    print("west:", w, "east:", e)
    assert w["rough_share"] == 0.0
    assert e["rough_share"] == 1.0
    assert G.verdict(w["rough_share"], "flat", c, "b") and G.verdict(e["rough_share"], "cover", c, "b")
    assert not G.verdict(w["rough_share"], "cover", c, "b")


def mask_frame():
    """black sky on the top third, then red floor, then a green block on the right half of the floor."""
    im = np.zeros((H, W, 3), np.uint8)
    im[H // 3:, :] = (200, 30, 30)
    im[H // 3:, W // 2:] = (30, 200, 30)
    return im


def test_nanite_share_counts_green_over_ground():
    c = cfg()
    im = mask_frame()
    whole = G.nanite_share(im, c)
    hv = G.halves(W, c)
    w, e = G.nanite_share(im, c, hv["west"]), G.nanite_share(im, c, hv["east"])
    print("whole:", whole, "west:", w, "east:", e)
    ground = (H - H // 3) * W
    assert whole["green"] + whole["red"] == ground
    assert abs(whole["share"] - 0.5) < 1e-9
    assert w["share"] == 0.0 and e["share"] == 1.0


def test_no_ground_is_a_fail():
    c = cfg()
    r = G.nanite_share(np.zeros((8, 8, 3), np.uint8), c)
    print("all sky:", r)
    assert r["share"] is None
    assert not G.verdict(r["share"], "cover", c, "a") and not G.verdict(r["share"], "flat", c, "a")


def test_judge_frame_reads_files(tmp_path):
    from PIL import Image

    c = cfg()
    Image.fromarray(mask_frame()).save(tmp_path / "m.png")
    ground_depth().astype(np.float32).tofile(tmp_path / "d.f32")
    meta = {"width": W, "height": H, "fov": FOV}
    v = G.judge_frame(tmp_path / "m.png", tmp_path / "d.f32", meta, "flat", c, "west")
    print(v)
    assert v["a_ok"] and v["b_ok"]
    v = G.judge_frame(tmp_path / "m.png", tmp_path / "d.f32", meta, "cover", c, "east")
    print(v)
    assert v["a_ok"] and not v["b_ok"], "green east half but flat depth: A passes, B fails"
