"""helpers every step shares: the build file, the tag, clearing a step's things, timing and saving."""

import json
import os
import time

import unreal

from site2sim_build import tuning as T


class Context:
    """what a step is given: the package folder, its build.json, the level and a record to fill."""

    def __init__(self, package, level):
        self.package = package
        self.level = level
        with open(os.path.join(package, "unreal", "build.json"), encoding="utf-8") as f:
            self.build = json.load(f)
        self.out = {}
        self.seconds = {}

    def file(self, rel):
        # build.json names its files relative to the package, posix style
        return os.path.normpath(os.path.join(self.package, *rel.split("/")))

    def folder(self, step):
        """the content folder a step's assets go in, beside the level."""
        return f"{self.level.rsplit('/', 1)[0]}/{step}"

    def timed(self, name, fn, *args):
        # a log line per call names the call if the engine sits in it for minutes
        print(f"site2sim build: {name}", flush=True)
        t = time.perf_counter()
        try:
            return fn(*args)
        finally:
            self.seconds[name] = round(time.perf_counter() - t, 3)


def tag(step):
    return T.TAG_PREFIX + step


def mark(actor, step):
    tags = [str(t) for t in actor.get_editor_property("tags")]
    if tag(step) not in tags:
        actor.set_editor_property("tags", [unreal.Name(t) for t in [*tags, tag(step)]])


def tagged(step):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    return [a for a in actors if tag(step) in [str(t) for t in a.get_editor_property("tags")]]


def clear(ctx, step, clear_folder):
    """remove what an earlier run of step made: its tagged actors and, if asked, its asset folder."""
    found = tagged(step)
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    lands = [a for a in found if isinstance(a, unreal.Landscape)]
    for ls in lands:
        # a partitioned landscape goes with all its proxies in one call
        ctx.timed(f"delete_landscape:{step}", les.delete_landscape, ls)
    rest = [a for a in found if not isinstance(a, (unreal.Landscape, unreal.LandscapeStreamingProxy))]
    if rest:
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actors(rest)
    folder = ctx.folder(step)
    gone = False
    if clear_folder and unreal.EditorAssetLibrary.does_directory_exist(folder):
        gone = unreal.EditorAssetLibrary.delete_directory(folder)
    return {"actors": len(found), "landscapes": len(lands), "folder_deleted": bool(gone)}


def open_level(ctx):
    """load the level if it exists, with every world partition actor, else make a new partitioned one."""
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(ctx.level):
        if not ctx.timed("load_level", lvl.load_level, ctx.level):
            raise RuntimeError(f"load_level failed for {ctx.level}")
        ctx.out["loaded_actor_descs"] = load_all(ctx)
        return "loaded"
    if not ctx.timed("new_level", lvl.new_level, ctx.level, True):
        raise RuntimeError(f"new_level failed for {ctx.level}")
    return "new"


def load_all(ctx):
    # reads and edits of a partitioned level need its actors loaded first
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    guids = [d.get_editor_property("guid") for d in descs]
    if guids:
        ctx.timed("load_actors", unreal.WorldPartitionBlueprintLibrary.load_actors, guids)
    return len(guids)


def protected_dirty():
    """dirty content packages under tuning's protected roots, which a save must never write."""
    names = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    return sorted(n for n in names if any(n.startswith(r) for r in T.PROTECTED_CONTENT_ROOTS))


def save(ctx):
    guard = protected_dirty()
    if guard:
        raise RuntimeError(f"refusing to save, protected content is dirty: {guard[:5]}")
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ctx.out["save_current_level"] = ctx.timed("save_current_level", lvl.save_current_level)
    # world partition actors and the new assets live in their own packages, so sweep anything dirty
    ctx.out["save_dirty_packages"] = ctx.timed(
        "save_dirty_packages", unreal.EditorLoadingAndSavingUtils.save_dirty_packages, True, True)
