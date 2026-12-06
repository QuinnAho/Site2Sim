"""imports build.json's cover images as textures the engine reads one texel per vertex. glue only: the
grass step's material and the plant branch's Get Texture Data both read them, each into its own folder so a
rerun of one step clears only its own."""

import os

import unreal

from site2sim_build import cover_rules as C


def import_cover(ctx, rel, folder):
    """one cover image as a linear, uncompressed texture with no mips, nearest and clamped. a map that comes
    in at another size than build.json says fails the build."""
    path = ctx.file(rel)
    if not os.path.isfile(path):
        raise RuntimeError(f"the package has no {rel}, process it again")
    name = C.texture_name(rel)
    task = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", folder), ("destination_name", name),
                 ("automated", True), ("replace_existing", True), ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    done = list(task.get_editor_property("imported_object_paths") or [])
    tex = unreal.EditorAssetLibrary.load_asset(done[0]) if done else None
    if tex is None:
        raise RuntimeError(f"could not import {rel}")
    # a share, not a colour: no srgb, bgra8 kept as it is, one mip, every texel its own
    for k, v in (("srgb", False),
                 ("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP),
                 ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),
                 ("filter", unreal.TextureFilter.TF_NEAREST), ("address_x", unreal.TextureAddress.TA_CLAMP),
                 ("address_y", unreal.TextureAddress.TA_CLAMP), ("never_stream", True),
                 ("virtual_texture_streaming", False)):
        tex.set_editor_property(k, v)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    size = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    want = next(([f["width"], f["height"]] for f in ctx.build["ground_cover"]["files"] if f["file"] == rel), None)
    if want is not None and size != want:
        raise RuntimeError(f"{name} came in at {size}, build.json says {want}")
    return tex
