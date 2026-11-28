"""the light step's pure rules and the light and frame lines of the judge. expected values by hand."""
import copy
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
sys.path.insert(0, str(HERE))
import judge as J  # noqa: E402
from site2sim_build import light_rules as R  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

WANT = R.preset(T.LIGHT_PRESETS, "clear_day")


def test_fog_units_by_hand():
    # 30 km visibility: 3.912 extinctions over 3 000 000 cm is 1.304e-6 per cm, stored times 1000
    print(R.fog_density(30.0), R.fog_falloff(1000.0))
    assert R.fog_density(30.0) == pytest.approx(math.log(50) / 3000.0)
    assert round(R.fog_density(30.0), 6) == 0.001304
    # a 1 km scale height: e-fold per 100 000 cm, stored times 1000, is 0.01
    assert R.fog_falloff(1000.0) == pytest.approx(0.01)
    with pytest.raises(ValueError):
        R.fog_density(0)
    with pytest.raises(ValueError):
        R.fog_falloff(-1)


def test_shutter_matches_the_kit_and_the_engine():
    # f 8, iso 100: shutter = 2^ev / 64, so ev100 15 is 1/512 s
    assert R.shutter_for_ev100(15, 8, 100) == 512.0
    assert math.log2(8 * 8 * R.shutter_for_ev100(15, 8, 100) * 100 / 100) == 15.0


def test_the_default_preset_is_physical():
    p = T.LIGHT_PRESETS[T.LIGHT_PRESET]
    assert 100_000 <= p["sun"]["lux"] <= 120_000
    assert p["sun"]["disc_deg"] == 0.53 and p["sun"]["atmosphere_sun"]
    assert p["sky_light"]["real_time_capture"] and p["exposure"]["on"]
    assert not p["clouds"]["on"] and not p["fog"]["volumetric"]


def test_preset_needs_every_part_with_a_switch():
    bad = copy.deepcopy(T.LIGHT_PRESETS)
    del bad["clear_day"]["fog"]["on"]
    with pytest.raises(ValueError, match="lacks fog"):
        R.preset(bad, "clear_day")
    with pytest.raises(ValueError, match="no light preset"):
        R.preset(T.LIGHT_PRESETS, "overcast")


def light_read(**change):
    read = {"tagged": 5, "suns": [{"lux": WANT["sun"]["lux"], "atmosphere_sun": True}],
            "sky_lights": [{"real_time_capture": True}], "fogs": [{"density": 0.0013}],
            "volumes": [{"unbound": True, "method": "manual", "physical_camera": True,
                         "ev100": WANT["exposure"]["ev100"]}]}
    read.update(change)
    return read


def test_light_line_passes_on_the_preset():
    fails, fact = J.light_fails(light_read(), WANT)
    print(fact)
    assert fails == [] and fact == "light: sun 110000 lux for the atmosphere, sky light real-time, 1 fog, " \
                                   "manual ev100 11.5"


@pytest.mark.parametrize("change, reason", [
    ({"volumes": [{"unbound": True, "method": "AutoExposureMethod.AEM_HISTOGRAM", "physical_camera": False,
                   "ev100": 0.0}]}, "0 unbound with manual physical exposure"),
    ({"volumes": []}, "0 post-process volumes"),
    ({"suns": [{"lux": 10.0, "atmosphere_sun": True}]}, "the sun is at 10 lux, want 110000"),
    ({"suns": [{"lux": 110000.0, "atmosphere_sun": False}]}, "1 suns, 0 flagged for the atmosphere"),
    ({"sky_lights": [{"real_time_capture": False}]}, "1 sky lights, 0 with real-time capture"),
    ({"fogs": []}, "0 height fogs"),
    ({"volumes": [{"unbound": True, "method": "manual", "physical_camera": True, "ev100": 13.0}]},
     "the volume's exposure is ev100 13.00, want 11.5"),
])
def test_light_line_fails_with_a_reason(change, reason):
    fails, fact = J.light_fails(light_read(**change), WANT)
    print(fails)
    assert fact is None and any(reason in f for f in fails)


def test_frame_line():
    poses = [{"name": "a"}, {"name": "b"}, {"name": "c"}]
    frames = [{"spread": 40, "white": 0.01, "black": 0.1}, {"spread": 40, "white": 0.92, "black": 0.0},
              {"spread": 0.5, "white": 0.0, "black": 0.5}]
    fails = J.frame_fails(poses, frames, 2.0, 0.02, 0.2)
    print(fails)
    assert fails == ["b is 92.0% pure white, the limit is 2%", "c looks blank",
                     "c is 50.0% pure black, the limit is 20%"]
    assert J.frame_fails(poses[:1], frames[:1], 2.0, 0.02, 0.2) == []
