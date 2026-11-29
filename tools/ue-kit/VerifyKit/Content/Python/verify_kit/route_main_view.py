"""capture route "main_view": the level viewport's own render, the way a person sees the level.

a transient camera is piloted in the level viewport, and the engine's high resolution screenshot draws it
at the asked size after settle_frames run-up frames (UnrealClient.cpp, FViewport::HighResScreenshot).
it is a main view, not a scene capture, so the sky light's real-time capture refreshes for it
(ReflectionEnvironmentRealTimeCapture.cpp skips scene captures) and shade gets the sky's fill. the
viewport only draws when asked in the kit's detached editor, so the engine toolset's
CaptureEditorViewport forces one draw, and the screenshot happens inside it."""
import asyncio
import os

import unreal
from toolset_registry import execute_tool

from verify_kit import post, rules

CAPTURE_TOOLSET = "SceneCaptureToolset.SceneCaptureToolset"
DELAY_CVAR = "r.HighResScreenshotDelay"
# the screenshot is written by the engine's image queue after the draw, so the route waits for the file
FILE_WAIT_SEC = 30.0
FILE_POLL_SEC = 0.05


def _console(world, cmd):
    unreal.SystemLibrary.execute_console_command(world, cmd)


async def _shot(world, path, width, height, frames):
    """one high resolution screenshot of the piloted view, after frames run-up frames."""
    if os.path.exists(path):
        os.remove(path)
    _console(world, f"{DELAY_CVAR} {max(int(frames), 1)}")
    _console(world, f'HighResShot {width}x{height} filename="{path.replace(os.sep, "/")}"')
    await execute_tool(CAPTURE_TOOLSET, "CaptureEditorViewport", {})
    waited = 0.0
    while waited < FILE_WAIT_SEC:
        if os.path.exists(path):
            with open(path, "rb") as f:
                if rules.png_complete(f.read()):
                    return
        await asyncio.sleep(FILE_POLL_SEC)
        waited += FILE_POLL_SEC
    raise RuntimeError(f"the screenshot {path} was not written within {FILE_WAIT_SEC:.0f}s")


async def capture(world, location, rotation, out_dir, name, fov, width, height, opts):
    """write <name>.png in out_dir. opts: settle_frames (run-up frames before the shot), ev100 (0 keeps
    the level's), global_illumination, and again (one more frame, <name>__again.png). returns facts."""
    frames = int(opts["settle_frames"])
    ev100 = float(opts.get("ev100") or 0.0)
    gi = bool(opts.get("global_illumination", True))
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    # transient, so the level is not left dirty
    cam = actors.spawn_actor_from_class(unreal.CameraActor, location, rotation, transient=True)
    if cam is None:
        raise RuntimeError("could not spawn the camera")
    stem = rules.safe_name(name)
    path = os.path.normpath(os.path.join(out_dir, f"{stem}.png"))
    out = {"path": path, "settle_frames": frames, "ev100": ev100 or None, "global_illumination": gi}
    old_delay = unreal.SystemLibrary.get_console_variable_int_value(DELAY_CVAR)
    old_game_view = les.editor_get_game_view()
    try:
        comp = cam.camera_component
        pp = post.settings(comp.get_editor_property("post_process_settings"), ev100, gi)
        comp.set_editor_properties({"field_of_view": fov, "constrain_aspect_ratio": False,
                                    "post_process_blend_weight": 1.0, "post_process_settings": pp})
        # game view hides the editor's icons and gizmos
        les.editor_set_game_view(True)
        les.pilot_level_actor(cam)
        await _shot(world, path, width, height, frames)
        if opts.get("again"):
            again = os.path.normpath(os.path.join(out_dir, f"{stem}__again.png"))
            await _shot(world, again, width, height, 1)
            out["again"] = again
    finally:
        les.eject_pilot_level_actor()
        les.editor_set_game_view(old_game_view)
        _console(world, f"{DELAY_CVAR} {old_delay}")
        cam.destroy_actor()
    return out
