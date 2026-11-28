"""capture route "view_state": a scene capture component that keeps its rendering state, rendered several
times so lumen and the temporal passes settle, then written to a png. how simulators render their
cameras. lumen needs a view state (Lumen.cpp, IsLumenFeatureAllowedForView), and a scene capture turns
lumen off unless its own settings name it (SceneCaptureRendering.cpp), so both are set here."""
import asyncio
import os

import unreal

from verify_kit import rules

# renders before the frame counts. measured on the light fixture (lane 2c)
SETTLE_FRAMES = 64
# a short wait every few renders lets the editor tick, so shaders and textures can arrive in between
SETTLE_WAIT_EVERY = 8
SETTLE_WAIT_SEC = 0.05
# the physical camera a set ev100 is made with. only the shutter moves
CAMERA_FSTOP = 8.0
CAMERA_ISO = 100.0


def settings(pp, ev100, global_illumination):
    """the capture's own post-process settings. ev100 0 keeps the level's exposure."""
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


async def capture(world, location, rotation, out_dir, name, fov, width, height, opts):
    """write <name>.png in out_dir. opts: settle_frames, ev100 (0 keeps the level's), global_illumination,
    ray_tracing, and again (render once more and write <name>__again.png). returns facts."""
    frames = int(opts.get("settle_frames") or SETTLE_FRAMES)
    ev100 = float(opts.get("ev100") or 0.0)
    gi, rt_on = bool(opts.get("global_illumination", True)), bool(opts.get("ray_tracing", False))
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    # transient, so the level is not left dirty (measured on the light fixture)
    cap = actors.spawn_actor_from_class(unreal.SceneCapture2D, location, rotation, transient=True)
    if cap is None:
        raise RuntimeError("could not spawn the scene capture")
    stem = rules.safe_name(name)
    out = {"path": os.path.normpath(os.path.join(out_dir, f"{stem}.png")), "settle_frames": frames,
           "ev100": ev100 or None, "global_illumination": gi, "ray_tracing": rt_on}
    try:
        comp = cap.capture_component2d
        target = unreal.RenderingLibrary.create_render_target2d(
            world, width, height, unreal.TextureRenderTargetFormat.RTF_RGBA8)
        comp.set_editor_properties({
            "texture_target": target, "capture_source": unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
            "capture_every_frame": False, "capture_on_movement": False,
            "always_persist_rendering_state": True, "use_ray_tracing_if_enabled": rt_on,
            "fov_angle": fov, "post_process_blend_weight": 1.0,
            "post_process_settings": settings(comp.get_editor_property("post_process_settings"), ev100, gi)})
        for i in range(frames):
            comp.capture_scene()
            if (i + 1) % SETTLE_WAIT_EVERY == 0:
                await asyncio.sleep(SETTLE_WAIT_SEC)
        unreal.RenderingLibrary.export_render_target(world, target, out_dir, f"{stem}.png")
        if opts.get("again"):
            comp.capture_scene()
            unreal.RenderingLibrary.export_render_target(world, target, out_dir, f"{stem}__again.png")
            out["again"] = os.path.normpath(os.path.join(out_dir, f"{stem}__again.png"))
    finally:
        cap.destroy_actor()
    return out
