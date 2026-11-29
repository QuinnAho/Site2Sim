"""post-process settings a capture route puts on its own camera: lumen on or off, and a manual exposure
from a set ev100. shared by the routes that render through a camera of their own."""
import unreal

from verify_kit import rules

# the physical camera a set ev100 is made with. only the shutter moves
CAMERA_FSTOP = 8.0
CAMERA_ISO = 100.0


def settings(pp, ev100, global_illumination):
    """the camera's own post-process settings. ev100 0 keeps the level's exposure."""
    gi = unreal.DynamicGlobalIlluminationMethod.LUMEN if global_illumination else \
        unreal.DynamicGlobalIlluminationMethod.NONE
    refl = unreal.ReflectionMethod.LUMEN if global_illumination else unreal.ReflectionMethod.NONE
    values = {"dynamic_global_illumination_method": gi, "reflection_method": refl}
    if ev100:
        values.update(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
                      auto_exposure_apply_physical_camera_exposure=True, auto_exposure_bias=0.0,
                      camera_iso=CAMERA_ISO, depth_of_field_fstop=CAMERA_FSTOP,
                      camera_shutter_speed=rules.shutter_for_ev100(ev100, CAMERA_FSTOP, CAMERA_ISO),
                      vignette_intensity=0.0, bloom_intensity=0.0,
                      local_exposure_highlight_contrast_scale=1.0, local_exposure_shadow_contrast_scale=1.0)
    for k, v in values.items():
        pp.set_editor_property(f"override_{k}", True)
        pp.set_editor_property(k, v)
    return pp
