"""capture route "toolset": the engine's SceneCaptureToolset.Capture. one view with no view state, so no
lumen bounce and no exposure of its own (Private/SceneCaptureToolset.cpp:1052-1067 under the toolset
plugin). it can render any view mode, so it stays the route for unlit, depth and the other modes."""
import base64
import os

from toolset_registry import execute_tool

from verify_kit import rules

CAPTURE_TOOLSET = "SceneCaptureToolset.SceneCaptureToolset"
SCREEN_PERCENTAGE = 1.0


def _xyz(v):
    return {"x": v.x, "y": v.y, "z": v.z}


async def capture(world, location, rotation, out_dir, name, fov, width, height, opts):
    """write <name>.png in out_dir. opts: mode, a view mode name as ListModes gives it. returns facts."""
    mode = opts.get("mode") or "Lit"
    worlds = (await execute_tool(CAPTURE_TOOLSET, "ListWorlds", {})).get("returnValue")
    args = rules.capture_args(rules.editor_world(worlds), _xyz(location),
                              {"pitch": rotation.pitch, "yaw": rotation.yaw, "roll": rotation.roll},
                              fov, mode, width, height, SCREEN_PERCENTAGE)
    answer = await execute_tool(CAPTURE_TOOLSET, "Capture", args)
    image = rules.find_image(answer)
    if not image or not image[1]:
        raise RuntimeError("Capture answered with no image data")
    path = os.path.normpath(os.path.join(out_dir, f"{rules.safe_name(name)}.png"))
    with open(path, "wb") as f:
        f.write(base64.b64decode(image[1]))
    rv = answer.get("returnValue") if isinstance(answer, dict) else None
    return {"path": path, "mode": mode, "mime": image[0],
            "warnings": rv.get("warnings", []) if isinstance(rv, dict) else []}
