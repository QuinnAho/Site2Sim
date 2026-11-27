"""step: a player start where build.json's start block puts it, above the ground over the site's centre.

the level's origin is at height zero and the terrain sits hundreds of metres above it, so a play session
without this starts under the ground.
"""

import unreal

from site2sim_build import common

NAME = "step_start"


def run(ctx):
    start = ctx.build.get("start")
    if not start:
        ctx.out["start"] = "skipped: build.json has no start block"
        return
    loc = start["location_cm"]
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ps = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(loc["x"], loc["y"], loc["z"]),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=start["yaw_deg"]))
    if ps is None:
        raise RuntimeError("could not spawn the player start")
    common.mark(ps, NAME)
    at = ps.get_actor_location()
    ctx.out["player_start"] = ps.get_name()
    ctx.out["player_start_cm"] = [at.x, at.y, at.z]
