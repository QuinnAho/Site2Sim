"""the exposure rule, the derived tuning names and the frames verb's held exposure. no unreal.
a fresh copy of tuning.py is loaded per test, so an override never leaks into the shared module."""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
sys.path.insert(0, str(HERE))
import s2sue  # noqa: E402
from site2sim_build import light_rules as R  # noqa: E402
from site2sim_build import tuning_override as O  # noqa: E402


def fresh_tuning():
    name = "tuning_copy"
    spec = importlib.util.spec_from_file_location(name, PLUGIN / "site2sim_build" / "tuning.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def build(text):
    """what the runner does: parse, apply, derive."""
    t = fresh_tuning()
    o = O.parse(text)
    O.apply(t, o)
    O.derive(t, o)
    return t


# a manual exposure at ev100 12.5, f 8, iso 100: shutter 2^12.5 / 64 = 90.5 s^-1 by hand (the old 88.4 was
# rounded). 2^12.5 = 5792.6, over 64 is 90.51
TODAY = {"auto_exposure_method": "AEM_MANUAL", "auto_exposure_apply_physical_camera_exposure": True,
         "auto_exposure_bias": 0.0, "camera_iso": 100.0, "depth_of_field_fstop": 8.0,
         "camera_shutter_speed": 2.0 ** 12.5 / 64.0, "local_exposure_highlight_contrast_scale": 1.0,
         "local_exposure_shadow_contrast_scale": 1.0, "bloom_intensity": 0.0, "vignette_intensity": 0.0,
         "dynamic_global_illumination_method": "LUMEN", "reflection_method": "LUMEN"}


def test_no_overrides_give_todays_values():
    t = build("")
    print(t.LIGHT_PRESET, t.DEBUG_EMISSIVE, t.SUN_ROTATION_DEG)
    assert t.LIGHT_PRESET == "clear_day"
    assert t.DEBUG_EMISSIVE == pytest.approx(0.14 * 1.2 * 2.0 ** 12.5)
    assert t.SUN_ROTATION_DEG == {"pitch": -35.0, "yaw": 45.0, "roll": 0.0}
    assert t.LIGHT_PRESETS["clear_day_sunny16"]["sun"]["rotation_deg"] == t.SUN_ROTATION_DEG


def test_albedo_switch_reaches_the_preset_and_the_emissive():
    t = build('{"GROUND_ALBEDO_CALIBRATE": true}')
    print(t.LIGHT_PRESET, t.DEBUG_EMISSIVE)
    assert t.LIGHT_PRESET == "clear_day_sunny16"
    assert t.DEBUG_EMISSIVE == pytest.approx(0.14 * 1.2 * 2.0 ** 15.0)


def test_an_explicit_preset_beats_the_switch():
    t = build('{"GROUND_ALBEDO_CALIBRATE": true, "LIGHT_PRESET": "clear_day"}')
    assert t.LIGHT_PRESET == "clear_day"
    assert t.DEBUG_EMISSIVE == pytest.approx(0.14 * 1.2 * 2.0 ** 12.5)


def test_an_explicit_emissive_wins():
    assert build('{"DEBUG_EMISSIVE": 3.0}').DEBUG_EMISSIVE == 3.0


def test_sun_names_reach_every_preset():
    t = build('{"SUN_PITCH_DEG": -50.0, "SUN_YAW_DEG": 10.0}')
    want = {"pitch": -50.0, "yaw": 10.0, "roll": 0.0}
    assert t.SUN_ROTATION_DEG == want
    assert all(p["sun"]["rotation_deg"] == want for p in t.LIGHT_PRESETS.values())


def test_defaults_give_todays_volume_settings():
    t = fresh_tuning()
    got = R.exposure_settings(t.LIGHT_PRESETS[t.LIGHT_PRESET]["exposure"], t)
    print(got)
    assert got == TODAY


def exp(**change):
    t = fresh_tuning()
    for k, v in change.items():
        setattr(t, k, v)
    return R.exposure_settings(t.LIGHT_PRESETS["clear_day"]["exposure"], t)


def test_auto_is_the_histogram_with_the_ev_range():
    got = exp(EXPOSURE_MODE="auto")
    print(got)
    assert got["auto_exposure_method"] == "AEM_HISTOGRAM"
    assert (got["auto_exposure_min_brightness"], got["auto_exposure_max_brightness"]) == (7.0, 15.0)
    assert got["auto_exposure_bias"] == 0.0
    assert (got["auto_exposure_speed_up"], got["auto_exposure_speed_down"]) == (3.0, 1.0)
    assert "camera_shutter_speed" not in got and "local_exposure_method" not in got


def test_local_exposure_trial_names_the_method():
    got = exp(LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST=0.8, LOCAL_EXPOSURE_SHADOW_CONTRAST=0.8)
    assert got["local_exposure_method"] == "BILATERAL"
    assert got["local_exposure_highlight_contrast_scale"] == 0.8
    # one scale alone also turns it on
    assert exp(LOCAL_EXPOSURE_SHADOW_CONTRAST=0.8)["local_exposure_method"] == "BILATERAL"


def test_bloom_name_reaches_the_dict():
    assert exp(BLOOM_INTENSITY=0.675)["bloom_intensity"] == 0.675


def test_a_bad_mode_names_the_two_allowed():
    with pytest.raises(ValueError, match="'manual' or 'auto'"):
        exp(EXPOSURE_MODE="histogram")


@pytest.mark.parametrize("lo,hi", [(16.0, 15.0), (10.0, 10.0)])
def test_min_must_be_under_max(lo, hi):
    with pytest.raises(ValueError, match="must be under"):
        exp(EXPOSURE_MODE="auto", EXPOSURE_AUTO_MIN_EV100=lo, EXPOSURE_AUTO_MAX_EV100=hi)


def test_a_bad_local_method_raises():
    with pytest.raises(ValueError, match="LOCAL_EXPOSURE_METHOD"):
        exp(LOCAL_EXPOSURE_SHADOW_CONTRAST=0.8, LOCAL_EXPOSURE_METHOD="x")


def test_every_light_builder_spawns_through_the_tagging_helper():
    # the runner clears a step's tagged actors before each run, so a second run of step_light alone only
    # leaves no doubles if every actor it makes is tagged. _spawn is the one place that tags
    src = (PLUGIN / "site2sim_build" / "step_light.py").read_text(encoding="utf-8")
    assert len(re.findall(r"spawn_actor", src)) == 1
    assert "common.mark(a, NAME)" in src.split("def _spawn")[1].split("\ndef ")[0]


def test_frames_ev100_reaches_the_capture_args():
    pose = {"name": "p", "location": 1, "rotation": 2, "fov": 90, "mode": "Lit", "width": 8, "height": 8}
    base = s2sue.capture_args(pose, "out", "main_view", 4, False)
    held = s2sue.capture_args(pose, "out", "main_view", 4, False, "", 9.5)
    print(base, held)
    assert "ev100" not in base
    assert held == {**base, "ev100": 9.5}
    assert s2sue.capture_args(pose, "out", "main_view", 4, False, "", 0.0)["ev100"] == 0.0


# the judge follows the build's tuning (--tuning on check)
AUTO_VOL = {"unbound": True, "method": "histogram", "physical_camera": False, "min_ev100": 7.0,
            "max_ev100": 15.0, "ev100": 3.0}


def read_with(vol):
    return {"suns": [{"lux": 110000.0, "atmosphere_sun": True}], "sky_lights": [{"real_time_capture": True}],
            "fogs": [{}], "volumes": [vol]}


def want_of(t):
    return R.preset(t.LIGHT_PRESETS, t.LIGHT_PRESET)


def test_auto_tuning_makes_the_judge_want_the_histogram_and_the_range():
    import judge as J
    t = build('{"EXPOSURE_MODE": "auto"}')
    exp = s2sue.exposure_want(t)
    assert exp == {"mode": "auto", "min_ev100": 7.0, "max_ev100": 15.0}
    fails, fact = J.light_fails(read_with(AUTO_VOL), want_of(t), exposure=exp)
    print(fails, fact)
    assert fails == [] and fact.endswith("auto ev100 7 to 15")
    # a manual volume under an auto build fails, and so does a range that is not the tuning's
    assert J.light_fails(read_with({**AUTO_VOL, "method": "manual"}), want_of(t), exposure=exp)[0]
    f, _ = J.light_fails(read_with({**AUTO_VOL, "min_ev100": 9.0}), want_of(t), exposure=exp)
    assert any("range is 9.0 to 15.0" in x for x in f)


def test_manual_tuning_wants_what_it_wanted_before():
    import judge as J
    t = build("")
    exp = s2sue.exposure_want(t)
    assert exp["mode"] == "manual"
    manual = {"unbound": True, "method": "manual", "physical_camera": True, "ev100": 12.5}
    assert J.light_fails(read_with(manual), want_of(t), exposure=exp)[1].endswith("manual ev100 12.5")
    assert J.light_fails(read_with(AUTO_VOL), want_of(t), exposure=exp)[0]


def test_check_reads_the_preset_after_the_overrides():
    # the import time preset is clear_day (ev100 12.5), --tuning moves it to sunny 16 (ev100 15)
    t = fresh_tuning()
    done = s2sue.apply_tuning('{"GROUND_ALBEDO_CALIBRATE": true}', t)
    assert done == {"GROUND_ALBEDO_CALIBRATE": [False, True]}
    assert t.LIGHT_PRESET == "clear_day_sunny16"
    assert want_of(t)["exposure"]["ev100"] == 15.0


def test_check_tuning_rejects_a_bad_name_as_a_fail():
    with pytest.raises(s2sue.Fail, match="--tuning: tuning has no NOPE"):
        s2sue.apply_tuning('{"NOPE": 1}', fresh_tuning())
    with pytest.raises(s2sue.Fail, match="EXPOSURE_MODE"):
        s2sue.exposure_want(build('{"EXPOSURE_MODE": "sunny"}'))


def test_check_verb_takes_tuning():
    # the parser is built inside main(), so read the source
    src = (Path(s2sue.__file__)).read_text(encoding="utf-8")
    assert 'p.add_argument("--tuning"' in src.split('if v == "check":')[1].split('if v == "frames"')[0]
