"""scatter input: where the plant groups grow, from build.json's cover maps. make() hands the branch a
function that gives one Get Texture Data node per map and channel, made once and shared. each node sits so
texel i's centre is on vertex i (cover_rules.texture_transform), absolute, bilinear like the grass reads it.
the maps already hold the paint bound, the light, the wetness and the slope, so this input is all a plant
branch needs to know where things go."""

from site2sim_build import cover_maps
from site2sim_build import cover_rules as C
from site2sim_build import scatter_graph as G
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T


def make(g, ctx):
    centre, _ = R.volume(ctx.build, T.SCATTER_VOLUME_Z_MARGIN_CM, T.PCG_VOLUME_HALF_CM)
    where, size = C.texture_transform(ctx.build, centre[2])
    textures, nodes = {}, {}

    def texture(file, channel):
        if file not in textures:
            textures[file] = ctx.timed(f"import_{C.texture_name(file)}", cover_maps.import_cover, ctx, file,
                                       ctx.folder("step_scatter"))
        if (file, channel) not in nodes:
            nodes[(file, channel)] = G.texture_data(g, textures[file], channel, where, size)
        return nodes[(file, channel)]

    return texture
