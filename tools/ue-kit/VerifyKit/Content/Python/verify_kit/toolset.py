"""the VerifyKit toolset: read-only tools on the level open in the editor.

engine units in and out: centimetres and degrees. every tool returns a JSON string.
frames go through a capture route, one file each (route_<name>.py beside this one). a route is picked by
name per call, and the kit's config (tools/ue-kit.json, capture_route) names the default.
"""
import importlib
import json
import os
import time
from pathlib import Path

import toolset_registry
import unreal
from toolset_registry.registration import Registration

from verify_kit import pixels, rules

# tuning: defaults a caller can override per call
TRACE_TOP_CM = 1_000_000.0  # 10 km up and down covers any real site's relief
TRACE_BOTTOM_CM = -1_000_000.0
MAX_TRACE_POINTS = 100_000
DEFAULT_FOV = 50.0
DEFAULT_WIDTH, DEFAULT_HEIGHT = 1280, 720
KIT_CONFIG = Path(__file__).resolve().parents[5] / "ue-kit.json"


def kit_config():
    with open(KIT_CONFIG, encoding="utf-8") as f:
        return json.load(f)


async def _capture(route, location, rotation, out_dir, name, fov, width, height, opts):
    """run a capture route by name, then add the frame's pixel stats."""
    kit = kit_config()
    mod = importlib.import_module(f"verify_kit.route_{rules.route_name(route or kit['capture_route'])}")
    # the settle count is a config value: more frames settle the light further and cost time per frame
    opts = {**opts, "settle_frames": opts.get("settle_frames") or kit["capture_settle_frames"]}
    os.makedirs(out_dir, exist_ok=True)
    t = time.perf_counter()
    out = await mod.capture(_world(), location, rotation, out_dir, name, fov, width, height, opts)
    out.update(route=mod.__name__.rsplit("route_", 1)[-1], seconds=round(time.perf_counter() - t, 3))
    with open(out["path"], "rb") as f:
        png = f.read()
    out.update(pixels.stats(png))
    if out.get("again"):
        with open(out["again"], "rb") as f:
            out["again_diff"] = round(pixels.mean_abs_diff(png, f.read()), 6)
    return out


def _world():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        raise RuntimeError("no editor world is open")
    return world


def _xyz(v):
    return {"x": v.x, "y": v.y, "z": v.z}


def _box(actor):
    origin, extent = actor.get_actor_bounds(False)
    if not (extent.x or extent.y or extent.z):
        return None
    return ((origin.x - extent.x, origin.y - extent.y, origin.z - extent.z),
            (origin.x + extent.x, origin.y + extent.y, origin.z + extent.z))


def _landscape(les, ls):
    res = les.get_landscape_resolution(ls)
    comps = les.get_landscape_component_count(ls)
    # a partitioned landscape keeps its components on streaming proxies, so its own actor bounds are empty
    b = ls.get_loaded_bounds()
    box = ((b.min.x, b.min.y, b.min.z), (b.max.x, b.max.y, b.max.z)) if b.is_valid else None
    return {"name": ls.get_name(), "label": ls.get_actor_label(),
            "resolution": [res.x, res.y], "components": [comps.x, comps.y],
            "edit_layers": [str(n) for n in les.get_edit_layer_names(ls)],
            "paint_layers": [str(n) for n in les.get_target_layer_names(ls)],
            "bounds": rules.merge_bounds([box] if box else [])}


def _hit(x, y, hit):
    # HitResult hides its fields from python, to_tuple hands them out in BreakHitResult's order
    p = hit.to_tuple() if hit is not None else None
    if not p or not p[0]:
        return {"x": x, "y": y, "hit": False}
    phys, actor = p[8], p[9]
    return {"x": x, "y": y, "hit": True, "location": _xyz(p[5]), "normal": _xyz(p[7]),
            "actor": actor.get_name() if actor else None,
            "actor_label": actor.get_actor_label() if actor else None,
            "phys_material": phys.get_name() if phys else None}


@unreal.uclass()
class VerifyKit(unreal.ToolsetDefinition):
    """Read-only checks of the level open in the editor, for a verification loop.

    What the level holds, the ground under points, and frames from poses.
    Engine units: centimetres and degrees. Every tool returns a JSON string.
    """

    @toolset_registry.tool_call(mode=unreal.ToolAccessMode.READ)
    @staticmethod
    def level_summary() -> str:
        """Summarise the level open in the editor.

        Returns:
            JSON with the level path, whether it is World Partition, the count of
            actor descriptors, actor counts by class, the bounds of every actor
            with extent, and per landscape its vertex resolution, component
            count, edit layers, paint layers and bounds.
        """
        world = _world()
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        try:
            descs = rules.desc_list(unreal.WorldPartitionBlueprintLibrary.get_actor_descs())
        except Exception:  # a level without world partition has no descriptors to list
            descs = []
        # the data layer manager lives on the world partition, so it exists only on partitioned worlds
        wp = unreal.WorldPartitionBlueprintLibrary.get_data_layer_manager(world) is not None
        les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
        return json.dumps({
            "level": world.get_path_name(),
            "world_partition": wp,
            "actor_descs": len(descs),
            "actors": len(actors),
            "actors_by_class": rules.count_by_class(a.get_class().get_name() for a in actors),
            "bounds": rules.merge_bounds(b for b in (_box(a) for a in actors) if b),
            "landscapes": [_landscape(les, ls) for ls in les.get_landscapes()],
        })

    @toolset_registry.tool_call(mode=unreal.ToolAccessMode.READ)
    @staticmethod
    def trace_points(xs: list[float], ys: list[float], z_top: float = TRACE_TOP_CM,
                     z_bottom: float = TRACE_BOTTOM_CM, trace_complex: bool = True) -> str:
        """Trace straight down at each X, Y and report what the ray hits first.

        Args:
            xs: X of each point in cm.
            ys: Y of each point in cm, same length as xs.
            z_top: Z the rays start from, in cm.
            z_bottom: Z the rays end at, in cm.
            trace_complex: Trace against complex collision.

        Returns:
            JSON with count, hits, seconds, and per point x, y, hit, and on a hit
            the location, the normal, the actor name and label and the physical
            material name.
        """
        rules.check_points(xs, ys, MAX_TRACE_POINTS)
        world = _world()
        t = time.perf_counter()
        out = []
        for x, y in zip(xs, ys, strict=True):
            hit = unreal.SystemLibrary.line_trace_single(
                world, unreal.Vector(x, y, z_top), unreal.Vector(x, y, z_bottom),
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, trace_complex, [], unreal.DrawDebugTrace.NONE, True)
            out.append(_hit(x, y, hit))
        return json.dumps({"count": len(out), "hits": sum(p["hit"] for p in out),
                           "seconds": round(time.perf_counter() - t, 4), "points": out})

    @toolset_registry.tool_call(mode=unreal.ToolAccessMode.READ)
    @staticmethod
    async def capture_pose(location: unreal.Vector, rotation: unreal.Rotator, out_dir: str,
                           fov: float = DEFAULT_FOV, mode: str = "Lit", width: int = DEFAULT_WIDTH,
                           height: int = DEFAULT_HEIGHT, name: str = "pose") -> str:
        """Render a frame of the editor world from a pose through the engine's capture tool, as a PNG.

        Args:
            location: Camera location in cm.
            rotation: Camera rotation in degrees.
            out_dir: Folder the PNG is written to, absolute. Made if missing.
            fov: Horizontal field of view in degrees.
            mode: View mode name as SceneCaptureToolset.ListModes gives it, e.g. Lit, Unlit, SceneDepth.
            width: Image width in pixels.
            height: Image height in pixels.
            name: File name stem of the PNG.

        Returns:
            JSON with the PNG path, its width and height, the mean and spread of its colour values
            (0 to 255) so a blank frame can be told apart, and its pure white and black shares.
        """
        return json.dumps(await _capture("toolset", location, rotation, out_dir, name, fov, width, height,
                                         {"mode": mode}))

    @toolset_registry.tool_call(mode=unreal.ToolAccessMode.READ)
    @staticmethod
    async def capture_frame(location: unreal.Vector, rotation: unreal.Rotator, out_dir: str,
                            route: str = "", fov: float = DEFAULT_FOV, width: int = DEFAULT_WIDTH,
                            height: int = DEFAULT_HEIGHT, name: str = "pose", mode: str = "Lit",
                            settle_frames: int = 0, ev100: float = 0.0, global_illumination: bool = True,
                            ray_tracing: bool = False, again: bool = False) -> str:
        """Render a frame of the editor world from a pose through a named capture route, as a PNG.

        Routes: "toolset" is the engine's capture tool, one view with no view state, any view mode.
        "view_state" is a scene capture that keeps its view state and renders settle_frames times, so
        Lumen's bounce light and a set exposure show. "main_view" is the level viewport's own render
        through a piloted camera after settle_frames run-up frames, so the sky light's real-time
        capture also lights the shade. Each route reads only the options it knows.

        Args:
            location: Camera location in cm.
            rotation: Camera rotation in degrees.
            out_dir: Folder the PNG is written to, absolute. Made if missing.
            route: Capture route name. Empty takes the kit config's capture_route.
            fov: Horizontal field of view in degrees.
            width: Image width in pixels.
            height: Image height in pixels.
            name: File name stem of the PNG.
            mode: View mode, toolset route only.
            settle_frames: Renders before the frame counts, view_state and main_view. 0 takes the kit
                config's.
            ev100: A manual exposure for this frame, view_state and main_view. 0 keeps the level's own.
            global_illumination: Lumen for global illumination and reflections, else none. view_state and
                main_view.
            ray_tracing: Let the capture use hardware ray tracing if the project has it on. view_state route.
            again: Render once more and save <name>__again, to measure settling. view_state and main_view.

        Returns:
            JSON with the route, the PNG path, seconds, what the route used, and the mean, spread and
            pure white and black shares of its pixels. With again, the second path and the mean
            absolute difference of the two as a share of the range.
        """
        opts = {"mode": mode, "settle_frames": settle_frames, "ev100": ev100,
                "global_illumination": global_illumination, "ray_tracing": ray_tracing, "again": again}
        return json.dumps(await _capture(route, location, rotation, out_dir, name, fov, width, height, opts))


REGISTRATION = Registration([VerifyKit])
