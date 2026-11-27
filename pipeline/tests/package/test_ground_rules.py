"""the ground rules, worked by hand: ramps, the priority stack, the 255 weights and the ribbons."""

import numpy as np
import pytest
import shapely
from rasterio.transform import Affine

from site2sim.process import ground_rules as R
from site2sim.process import ground_tuning as G
from site2sim.process.ribbons import distance_cover, polygon_cover, ribbon_cover, segment_pieces, surface_of
from site2sim.process.weights import strongest, to_255, to_255_blocks


def test_ramp_rises_and_falls():
    # 0 .. 10: 5 is halfway, -1 clips to 0, 12 clips to 1. falling 10 .. 0: 2.5 is 0.75
    up = R.ramp(np.array([-1.0, 5.0, 12.0]), 0, 10)
    down = R.ramp(np.array([2.5]), 10, 0)
    print(up, down)
    assert up.tolist() == [0.0, 0.5, 1.0]
    assert down.tolist() == [0.75]


def test_index_is_zero_where_both_bands_are_zero():
    # (180 - 60) / (180 + 60) = 0.5
    v = R.index(np.array([180, 0], np.uint8), np.array([60, 0], np.uint8))
    print(v)
    assert v.tolist() == [0.5, 0.0]


def one_cell(**over):
    # a lit, flat-ish, tall-canopy forest cell: canopy 20 m, slope 10 deg, ndvi (180-60)/(240) = 0.5
    base = dict(canopy=20.0, slope=10.0, red=60, green=90, nir=180, asphalt=0.0, gravel=0.0, water_map=0.0)
    base.update(over)
    kind = {k: np.float32 if isinstance(v, float) else np.uint8 for k, v in base.items()}
    a = {k: np.full((3, 3), v, dtype=kind[k]) for k, v in base.items()}
    return R.weights(R.GroundInputs(**a))[:, 1, 1]


def named(w):
    return {n: round(float(x), 4) for n, x in zip(G.NAMES, w, strict=True)}


def test_forest_cell_is_all_forest_floor():
    w = named(one_cell())
    print(w)
    assert w["forest_floor"] == 1.0 and sum(w.values()) == pytest.approx(1.0)


def test_open_green_cell_is_grass_and_open_grey_is_bare():
    # canopy 0, ndvi 0.5 -> grass. red 100 nir 110: ndvi 10 / 210 = 0.048, under the 0.05 ramp start -> bare
    g = named(one_cell(canopy=0.0))
    b = named(one_cell(canopy=0.0, red=100, nir=110))
    print(g, b)
    assert g["grass"] == 1.0 and b["bare_soil"] == 1.0


def test_rock_takes_its_share_first_whatever_grows_above():
    # slope 47.5 is halfway up the 40 .. 55 ramp: rock 0.5, the forest gets the other half
    w = named(one_cell(slope=47.5))
    print(w)
    assert w["rock"] == 0.5 and w["forest_floor"] == 0.5


def test_water_needs_flat_open_ground_and_a_confirmation():
    # slope 0, canopy 0, ndwi (90 - 30) / 120 = 0.5 -> water. the same seen at slope 5 deg -> not water.
    # flat and open but grey and unmapped (ndwi (90-110)/200 < 0) -> not water
    seen = named(one_cell(canopy=0.0, slope=0.0, green=90, nir=30, red=40))
    steep = named(one_cell(canopy=0.0, slope=5.0, green=90, nir=30, red=40))
    mapped = named(one_cell(canopy=0.0, slope=0.0, green=90, nir=110, red=100, water_map=1.0))
    grey = named(one_cell(canopy=0.0, slope=0.0, green=90, nir=110, red=100))
    print(seen, steep, mapped, grey, sep="\n")
    assert seen["water_bed"] == 1.0 and steep["water_bed"] == 0.0
    assert mapped["water_bed"] == 1.0 and grey["water_bed"] == 0.0


def test_roads_beat_everything_and_paved_beats_gravel():
    # asphalt 0.5 takes half, gravel 1.0 is cut to what asphalt leaves (0.5), nothing is left for forest
    w = named(one_cell(asphalt=0.5, gravel=1.0, slope=60.0))
    print(w)
    assert w["asphalt"] == 0.5 and w["gravel"] == 0.5 and w["rock"] == 0.0


def test_weights_sum_to_255_by_largest_remainder():
    # [0.5, 0.5] -> 127.5 each, floors 127 + 127 = 254, the tie goes to the first: [128, 127].
    # [0.2, 0.3, 0.5] -> 51, 76.5, 127.5: floors sum 254, the fractions tie at .5, the earlier gets it.
    # thirds -> 85 each, nothing to add. nothing at all -> all to the first surface
    cases = {
        (0.5, 0.5): [128, 127],
        (0.2, 0.3, 0.5): [51, 77, 127],
        (1 / 3, 1 / 3, 1 / 3): [85, 85, 85],
        (0.0, 0.0, 0.0): [255, 0, 0],
    }
    for w, want in cases.items():
        got = to_255(np.array(w)[:, None])[:, 0].tolist()
        print(w, got)
        assert got == want


def test_weights_in_blocks_equal_weights_whole():
    rng = np.random.default_rng(3)
    w = rng.random((7, 37, 11)).astype(np.float32)
    a, b = to_255(w), to_255_blocks(w, 8)
    print("sums", np.unique(a.astype(int).sum(axis=0)))
    assert np.array_equal(a, b)
    assert (a.astype(int).sum(axis=0) == 255).all()


def test_strongest_takes_the_earlier_surface_on_a_tie():
    w8 = np.array([[100], [100], [55]], np.uint8)
    print(strongest(w8, (1, 2, 3)))
    assert strongest(w8, (1, 2, 3)).tolist() == [1]


# an 11 x 11 grid at 1 m, corner at (-5.5, 5.5), so cell centres sit on whole metres -5 .. 5
TR = Affine(1.0, 0, -5.5, 0, -1.0, 5.5)
SHAPE = (11, 11)


def test_a_ribbon_is_full_inside_and_fades_over_one_metre():
    # a line along north = 0, half width 2 m: rows at 0 and 1 m are 1, 2 m is 0.5, 3 m is 0
    line = shapely.LineString([(-6, 0), (6, 0)])
    c = distance_cover([line], SHAPE, TR, 2.0, all_touched=True)
    col = c[:, 5]
    print("north 5 .. -5:", col.tolist())
    assert col[5] == 1.0 and col[4] == 1.0 and col[3] == 0.5 and col[2] == 0.0
    assert col[7] == 0.5


def test_a_polygon_is_full_inside_and_zero_a_metre_out():
    c = polygon_cover([shapely.box(-2.5, -2.5, 2.5, 2.5)], SHAPE, TR)
    print(c[5].tolist())
    # centres -2 .. 2 inside -> 1. the centre at 3 is 1 cell from the nearest inside centre -> 0
    assert c[5, 3:8].tolist() == [1.0] * 5 and c[5, 8] == 0.0


def test_surface_tags_win_over_the_class():
    print(surface_of("path", "paved"), surface_of("secondary", "gravel"), surface_of("service", None))
    assert surface_of("path", "paved") == "asphalt"
    assert surface_of("secondary", "gravel") == "gravel"
    assert surface_of("secondary", None) == "asphalt"
    assert surface_of("service", None) == "gravel"


def test_segments_are_cut_at_rules_and_bridges_drop_out():
    # 100 m line: paved 0 .. 0.4, a bridge 0.4 .. 0.6, unpaved after. three spans, the bridge dropped
    line = shapely.LineString([(0, 0), (100, 0)])
    surf = [{"value": "paved", "between": [0.0, 0.4]}, {"value": "unpaved", "between": [0.4, 1.0]}]
    flags = [{"values": ["is_bridge"], "between": [0.4, 0.6]}]
    pieces = segment_pieces("tertiary", surf, flags, None, line)
    got = [(p.surface, round(p.line.length, 6), p.half_m) for p in pieces]
    print(got)
    # tertiary is 6.5 m wide, so half 3.25
    assert got == [("asphalt", 40.0, 3.25), ("gravel", 40.0, 3.25)]


def test_ribbons_per_surface_take_the_widest():
    pieces = segment_pieces("footway", None, None, None, shapely.LineString([(-6, 0), (6, 0)]))
    pieces += segment_pieces("secondary", None, None, None, shapely.LineString([(0, -6), (0, 6)]))
    g = ribbon_cover(pieces, SHAPE, TR, "gravel")
    a = ribbon_cover(pieces, SHAPE, TR, "asphalt")
    print(g[5].tolist(), a[5].tolist())
    # footway half 0.75: the centre row is 1, a row 1 m away is clip(0.75 - 1 + 0.5) = 0.25
    assert g[5, 0] == 1.0 and g[4, 0] == 0.25
    # secondary half 3.5: 3 m out is clip(3.5 - 3 + 0.5) = 1
    assert a[5, 2] == 1.0 and a[5, 1] == 0.0
