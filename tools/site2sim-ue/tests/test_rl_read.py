"""the realism read: each measure worked by hand on small images, bands, gaps, ranking, CLI. no unreal."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import rl_read as R  # noqa: E402

FLOOR_STOPS = math.log2(1.0 / R.LIN_FLOOR)  # black is floored, white is 1, so 13.2877 stops


def grey(h, w, v):
    return np.full((h, w, 3), v, dtype=np.uint8)


def test_half_black_half_white_shares():
    # 10 rows, top 5 black (luma 0 < 10), bottom 5 white (luma 255 > 245): black 0.5, clip 0.5
    im = grey(10, 4, 0)
    im[5:] = 255
    m = R.measure(im, "interior_eye")
    print(m["black_share"], m["clip_share"])
    assert m["black_share"] == pytest.approx(0.5)
    assert m["clip_share"] == pytest.approx(0.5)


def test_range_stops_black_white_is_the_floor_ratio():
    # half black (floored to 1e-4) half white (1.0): p05 = 1e-4, p95 = 1, log2(1e4) = 13.2877
    im = grey(10, 4, 0)
    im[5:] = 255
    assert R.measure(im, "nadir")["range_stops"] == pytest.approx(FLOOR_STOPS)


def test_sun_split_on_a_ground_band_half_lit():
    # 10 rows, interior_eye ground band is rows 6 to 9. left half of it white, right half black.
    # two classes: lit share 0.5, stops between medians = log2(1 / 1e-4), and two values only, so
    # between class variance equals total variance: split 1.0
    im = grey(10, 8, 128)
    im[6:, :4] = 255
    im[6:, 4:] = 0
    m = R.measure(im, "interior_eye")
    print(m["sun_share"], m["sun_shade_stops"], m["sun_split"])
    assert m["sun_share"] == pytest.approx(0.5)
    assert m["sun_shade_stops"] == pytest.approx(FLOOR_STOPS)
    assert m["sun_split"] == pytest.approx(1.0)


def test_otsu_quarter_lit():
    # 75 values at 0 and 25 at 4: upper class share 0.25, medians 4 apart, split 1.0
    x = np.array([0.0] * 75 + [4.0] * 25)
    share, stops, split = R.otsu_split(x)
    assert (share, stops, split) == pytest.approx((0.25, 4.0, 1.0))


def test_nadir_ground_is_the_whole_image_and_eye_is_the_bottom_40():
    # top 6 rows white, bottom 4 black. nadir sees 0.4 black and 0.6 white, so lit share 0.6.
    # interior_eye sees only the bottom 4 rows, all black: one class, share 0
    im = grey(10, 4, 255)
    im[6:] = 0
    assert R.measure(im, "nadir")["sun_share"] == pytest.approx(0.6)
    assert R.measure(im, "interior_eye")["sun_share"] == 0.0


def test_pure_green_image():
    # (0,255,0): hue 120 (inside 65 to 170), sat 1, value 1. green 1 in every band, nothing else
    m = R.measure(np.tile(np.array([0, 255, 0], np.uint8), (10, 4, 1)), "interior_eye")
    assert (m["green_bottom"], m["green_mid"], m["green_top"]) == (1.0, 1.0, 1.0)
    assert m["brown_bottom"] == 0.0 and m["neutral_bottom"] == 0.0
    assert m["ground_sat"] == pytest.approx(1.0)
    assert m["ground_hue"] == pytest.approx(120.0)


def test_brown_image():
    # (150,100,50): max is red, hue = ((100-50)/100 mod 6) * 60 = 30, sat = 100/150, value 0.59
    m = R.measure(np.tile(np.array([150, 100, 50], np.uint8), (10, 4, 1)), "interior_eye")
    assert m["brown_bottom"] == 1.0 and m["green_bottom"] == 0.0
    assert m["ground_hue"] == pytest.approx(30.0)
    assert m["ground_sat"] == pytest.approx(100 / 150)


def test_grey_is_neutral_and_black_is_dark_only():
    # grey 128: sat 0 so neutral 1, no hue to average. black: value 0 is dark, in no other class,
    # so every class share is 0 and the ground has no live pixel to average
    g = R.measure(grey(10, 4, 128), "interior_eye")
    assert g["neutral_bottom"] == 1.0 and g["ground_hue"] is None
    k = R.measure(grey(10, 4, 0), "interior_eye")
    assert k["neutral_bottom"] == 0.0 and k["green_bottom"] == 0.0 and k["ground_sat"] is None


def test_circular_hue_mean_across_the_seam():
    # hues 350 and 10 average to 0 on the circle, not 180
    assert R.circ_mean_deg([350.0, 10.0]) == pytest.approx(0.0, abs=1e-9) or \
        R.circ_mean_deg([350.0, 10.0]) == pytest.approx(360.0, abs=1e-9)


def test_dark_lift_is_second_band_minus_bottom_band():
    # 50 rows, row r is grey 255 - 5r. bands of 10 rows: second from top is rows 10 to 19 (values 205 down
    # to 160, p02 = 160), bottom is rows 40 to 49 (55 down to 10, p02 = 10). lift = 160 - 10 = 150
    rows = (255 - 5 * np.arange(50)).astype(np.uint8)
    im = np.repeat(rows[:, None, None], 4, axis=1).repeat(3, axis=2)
    assert R.measure(im, "nadir")["dark_lift"] == pytest.approx(150.0)


def test_texture_far_over_near_is_the_amplitude_ratio():
    # 100 rows, checkerboard 0/amp. far band is rows 40 to 59 (amp 100), near is rows 80 to 99 (amp 50).
    # interior laplacian of a checkerboard is 4 * amp, so the ratio is 2 (edges bend it a little)
    yy, xx = np.mgrid[0:100, 0:100]
    chk = ((yy + xx) % 2).astype(np.float64)
    amp = np.where(yy < 70, 100.0, 50.0)
    im = np.repeat((chk * amp).astype(np.uint8)[..., None], 3, axis=2)
    assert R.measure(im, "nadir")["texture_far_over_near"] == pytest.approx(2.0, rel=0.1)
    # a flat near band has no texture to divide by
    assert R.measure(grey(100, 100, 90), "nadir")["texture_far_over_near"] is None


def test_same_image_same_numbers():
    rng = np.random.default_rng(3)
    im = rng.integers(0, 256, (40, 60, 3), dtype=np.uint8)
    assert R.measure(im, "gorge") == R.measure(im, "gorge")


def test_unknown_view_is_refused():
    with pytest.raises(ValueError):
        R.measure(grey(4, 4, 1), "sky")


def test_band_numbers_on_a_hand_made_set():
    # black_share 1,2,3,4,5 : min 1, q25 2, median 3, q75 4, max 5 (linear percentiles on 5 points)
    b = R.bands([{"black_share": float(v)} for v in (5, 1, 3, 2, 4)])["black_share"]
    assert (b["min"], b["q25"], b["median"], b["q75"], b["max"]) == (1, 2, 3, 4, 5)
    # a measure no photo carries has no band
    assert R.bands([{"black_share": 1.0}] * 5)["clip_share"] is None


def test_under_three_photos_is_no_band():
    assert all(v is None for v in R.bands([{"black_share": 1.0}, {"black_share": 2.0}]).values())


def test_gap_sign_floor_and_outside():
    band = {"min": 1.0, "q25": 2.0, "median": 3.0, "q75": 4.0, "max": 5.0}
    # spread = iqr 2 (floor for black_share is 0.05). 5 is (5-3)/2 = +1, inside the range
    assert R.gap("black_share", 5.0, band) == (pytest.approx(1.0), False)
    # 0 is (0-3)/2 = -1.5, under the min so outside
    assert R.gap("black_share", 0.0, band) == (pytest.approx(-1.5), True)
    # all photos at 0.2: iqr 0 so the floor 0.05 holds the spread. 0.3 gives 0.1 / 0.05 = +2
    flat = {"min": 0.2, "q25": 0.2, "median": 0.2, "q75": 0.2, "max": 0.2}
    assert R.gap("black_share", 0.3, flat) == (pytest.approx(2.0), True)


def test_floor_is_five_percent_of_the_natural_range():
    assert R.spread_floor("range_stops") == pytest.approx(0.8)
    assert R.spread_floor("ground_hue") == pytest.approx(18.0)


def test_rank_orders_by_absolute_gap_and_skips_missing():
    flat = lambda c: {"min": c, "q25": c, "median": c, "q75": c, "max": c}  # noqa: E731
    bs = {"black_share": flat(0.2), "clip_share": flat(0.0), "range_stops": None}
    vals = {"black_share": 0.3, "clip_share": -0.2, "range_stops": 9.0, "sun_share": 0.5}
    # black: +0.1/0.05 = +2. clip: -0.2/0.05 = -4. range has no band, sun has none: both skipped
    r = R.rank(vals, bs)
    assert [x["measure"] for x in r] == ["clip_share", "black_share"]
    assert r[0]["gap"] == pytest.approx(-4.0) and r[1]["gap"] == pytest.approx(2.0)


def test_cli_writes_json_md_and_a_sheet_per_view(tmp_path):
    ref, out = tmp_path / "ref", tmp_path / "out"
    ref.mkdir()
    src = []
    for i, v in enumerate((60, 100, 140, 180)):
        name = f"p{i}.png"
        Image.fromarray(np.tile(np.array([v, v + 40, 30], np.uint8), (36, 64, 1))).save(ref / name)
        src.append({"file": name, "view": "interior_eye", "note": "x"})
    src.append({"file": "missing.png", "view": "nadir"})
    (ref / "sources.json").write_text(json.dumps(src), encoding="utf-8")
    frame = tmp_path / "f.png"
    Image.fromarray(np.tile(np.array([20, 20, 20], np.uint8), (36, 64, 1))).save(frame)
    nadir = tmp_path / "n.png"
    Image.fromarray(np.tile(np.array([20, 80, 20], np.uint8), (36, 64, 1))).save(nadir)
    args = ["--ref", str(ref), "--frame", f"{frame}=interior_eye", "--frame", f"{nadir}=nadir",
            "--out", str(out)]
    assert R.main(args) == 0
    data = json.loads((out / "read.json").read_text(encoding="utf-8"))
    eye, nad = data["frames"]
    assert eye["photos"] == 4 and eye["ranked"] and eye["ranked"][0]["outside"] in (True, False)
    gaps = [abs(r["gap"]) for r in eye["ranked"]]
    assert gaps == sorted(gaps, reverse=True)
    assert nad["bands"] is None and nad["ranked"] == []
    md = (out / "read.md").read_text(encoding="utf-8")
    assert "| measure | frame |" in md and "no band" in md
    sheet = Image.open(out / "contact_interior_eye.png")
    assert sheet.width == R.SHEET_W * R.SHEET_COLS
    assert (out / "contact_nadir.png").is_file()
