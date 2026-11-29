"""rule n2, species follow the landform: the moisture index worked by hand, the picker's counts and flags, the
switch and the check with one true pass and three true fails.

hillshade by hand: the sun vector is (sin az cos alt, cos az cos alt, sin alt) with az 22.5 and alt 45, so
(0.2706, 0.6533, 0.7071). flat ground is 255 * 0.7071 = 180.3, which scores (180.3 - 139) / 82 = 50.4.
a 30 degree face turned north has the normal (0, sin30, cos30), 255 * (0.6533 * 0.5 + 0.7071 * 0.8660) =
239.5, and one turned south 255 * (-0.3266 + 0.6124) = 72.9.
"""

import numpy as np
from scipy import stats
from test_nature_cliffs import cliff_forest

from site2sim.process import moisture as M
from site2sim.process import nature_tuning as N
from site2sim.process import species as sp
from site2sim.process import species_landform as L
from site2sim.process import tree_tuning as T
from site2sim.process.trees import arrow_table, tree_table
from site2sim.validate.tree_checks import species_problems

AZ, ALT = N.N2_SUN_AZIMUTH_DEG, N.N2_SUN_ALTITUDE_DEG


def test_hillshade_on_a_flat_plane_and_on_two_faces():
    cell = 10.0
    # row 0 is north. ground that rises to the south (down the rows) faces north
    faces_north = np.tile(np.arange(21)[:, None] * cell * np.tan(np.radians(30)), (1, 21))
    flat = np.zeros((21, 21))

    def hs(z):
        return float(M.hillshade(z, cell, AZ, ALT)[10, 10])
    print("flat", hs(flat), "north face", hs(faces_north), "south face", hs(faces_north[::-1]))
    assert abs(hs(flat) - 180.31) < 0.01
    assert abs(hs(faces_north) - 239.45) < 0.05
    assert abs(hs(faces_north[::-1]) - 72.89) < 0.05
    score = M.hillshade_score(np.array([hs(flat)]), *N.N2_HILLSHADE_LINE)
    assert abs(float(score[0]) - 50.38) < 0.01


def test_a_bowl_scores_high_and_a_dome_low_and_the_curvature_sign_is_settled():
    cell = 10.0
    yy, xx = np.mgrid[-10:11, -10:11] * cell
    bowl = 0.02 * (xx**2 + yy**2)
    c_bowl, c_dome = M.curvature(bowl, cell)[10, 10], M.curvature(-bowl, cell)[10, 10]
    s_bowl = M.curvature_score(np.array([c_bowl]), N.N2_CURV_CLIP, N.N2_CURV_STEEPNESS)[0]
    s_dome = M.curvature_score(np.array([c_dome]), N.N2_CURV_CLIP, N.N2_CURV_STEEPNESS)[0]
    print("curvature bowl", c_bowl, "dome", c_dome, "scores", s_bowl, s_dome)
    # the laplacian of 0.02 r^2 is 0.08 per m, so -8 in arcgis units, far past the clip
    assert c_bowl < -0.6 and c_dome > 0.6
    assert s_bowl > 95 and s_dome < 5


def test_the_whole_index_puts_a_bowl_over_a_dome():
    # cells of 10 m already, so the coarse grid is the grid (pitch 10, one cell per block)
    yy, xx = np.mgrid[-15:16, -15:16] * 10.0
    bowl = 0.02 * (xx**2 + yy**2)
    imi_b, imi_d = M.imi_grid(bowl, 10.0)[15, 15], M.imi_grid(-bowl, 10.0)[15, 15]
    print("index at the bowl's centre", imi_b, "the dome's", imi_d)
    assert imi_b > 60 > 40 > imi_d


def test_flow_accumulation_counts_the_cells_that_drain_through():
    # a plane falling east: each cell of the middle row drains to the next, so it counts 1 to 5
    z = np.tile(np.arange(5)[::-1] * 1.0, (3, 1))
    acc = M.d8_accumulation(z, 10.0)
    print(acc)
    assert acc[1].tolist() == [1, 2, 3, 4, 5]
    # the score is zero for one cell and 100 at the cap: 0.18 km2 is 1800 cells of 10 m
    s = M.flow_score(np.array([1.0, 1800.0, 90000.0]), 10.0, N.N2_FLOW_CAP_KM2)
    assert s[0] == 0 and abs(s[1] - 100) < 1e-9 and s[2] == 100


def test_sinks_fill_under_two_metres_and_deeper_ones_stay():
    z = np.full((9, 9), 10.0)
    z[2, 2] = 9.0   # a 1 m pit
    z[6, 6] = 7.0   # a 3 m pit
    out = M.fill_shallow_sinks(z, 2.0, 1e-4)
    print(out[2, 2], out[6, 6])
    assert out[2, 2] >= 10.0 - 1e-9 and out[6, 6] == 7.0


def test_bilinear_back_to_the_fine_grid_keeps_a_ramp():
    # block centres sit at 5, 15, 25, 35 on a fine axis, so a ramp of the same slope reads back as itself
    coarse = np.tile(np.arange(4) * 10.0 + 5.0, (3, 1))
    fine = M.upsample_bilinear(coarse, (30, 40), 10)
    assert np.allclose(fine[0, 5:35], np.arange(5, 35) + 0.5, atol=1e-9)


# the picker and its check on a made-up table: groups 500, 800 and 700 from picker 1's draw
def made_table(seed=3):
    rng = np.random.default_rng(seed)
    group = np.concatenate([np.full(4000, 500), np.full(1500, 800), np.full(1000, 700)])
    species = sp.draw(group, np.random.default_rng(seed + 1))
    imi = rng.uniform(0, 100, len(group))
    ridge = rng.random(len(group)) < 0.17
    gorge = rng.random(len(group)) < 0.10
    stream = rng.random(len(group)) < 0.5
    return group, species, imi, ridge, gorge, stream


def as_table(group, species):
    names = np.array([T.SPECIES[s] for s in species], dtype=object)
    n = len(group)
    return {"east_m": np.arange(n, dtype=float), "north_m": np.zeros(n), "height_m": np.full(n, 20.0),
            "crown_radius_m": np.full(n, 3.0), "origin": np.array(["filled"] * n, dtype=object),
            "species": names, "forest_group": group}


def test_the_picker_keeps_every_groups_counts_and_places_by_landform():
    group, drawn, imi, ridge, gorge, stream = made_table()
    new = L.assign(drawn, group, imi, gorge, ridge, stream, 1)
    for g in np.unique(group):
        assert np.array_equal(np.sort(new[group == g]), np.sort(drawn[group == g]))
    assert np.array_equal(new, L.assign(drawn, group, imi, gorge, ridge, stream, 1))
    hem = new == T.SPECIES.index("hemlock")
    syc = new == T.SPECIES.index("sycamore")
    print("moved", int((new != drawn).sum()), "hemlock on ridge", ridge[hem].mean(), "sycamore in buffer",
          stream[syc].mean(), "hemlock in gorge", gorge[hem].mean())
    assert ridge[hem].mean() == 0 and stream[syc].all() and gorge[hem].mean() > 3 * gorge.mean()
    sel = group == 500

    def optimum(a):
        return [N.N2_SPECIES[T.SPECIES[s]]["optimum_imi"] for s in a[sel]]
    rho, rho1 = stats.spearmanr(imi[sel], optimum(new))[0], stats.spearmanr(imi[sel], optimum(drawn))[0]
    print("spearman", rho, "picker 1 gives", rho1)
    # at lambda 0.3 the blended score follows the index rank by about 0.3 / sqrt(0.3^2 + 0.7^2) = 0.39, a
    # little less against the species' stepped optima, so the check's own floor is the bar
    assert rho > N.N2_SPEARMAN_FLOOR and abs(rho1) < 0.1


def check(t, off, imi, ridge, stream):
    problems, m = species_problems(t, off, imi, ridge, stream)
    print(problems, m)
    return problems


def test_the_check_passes_the_true_table_and_fails_each_of_three_faults():
    group, drawn, imi, ridge, gorge, stream = made_table()
    new = L.assign(drawn, group, imi, gorge, ridge, stream, 1)
    t, off = as_table(group, new), as_table(group, drawn)
    assert check(t, off, imi, ridge, stream) == []
    # fault 1: a reversed optimum table, so the species sit on the wrong landform and the rank agreement is
    # negative
    rev = {k: dict(v) for k, v in N.N2_SPECIES.items()}
    opts = [v["optimum_imi"] for v in rev.values() if v["optimum_imi"] is not None]
    for v in rev.values():
        if v["optimum_imi"] is not None:
            v["optimum_imi"] = max(opts) + min(opts) - v["optimum_imi"]
    bad_new = L.assign(drawn, group, imi, gorge, ridge, stream, 1, table=rev)
    p = check(as_table(group, bad_new), off, imi, ridge, stream)
    assert any("rank agreement" in x for x in p)
    # fault 2: a random redraw, so the counts move
    p = check(as_table(group, sp.draw(group, np.random.default_rng(99))), off, imi, ridge, stream)
    assert any("counts differ" in x for x in p)
    # fault 3: one tree nudged 1 m
    nudged = as_table(group, new)
    nudged["east_m"][7] += 1.0
    p = check(nudged, off, imi, ridge, stream)
    assert any("measured column" in x for x in p)


def test_the_switch_is_off_by_default_and_the_env_turns_it_on_for_one_run(monkeypatch):
    monkeypatch.delenv(L.ENV, raising=False)
    assert N.NATURE_SPECIES_ON is False and L.enabled() is False
    monkeypatch.setenv(L.ENV, "1")
    assert L.enabled() is True and L.enabled(False) is False
    monkeypatch.setenv(L.ENV, "0")
    assert L.enabled() is False and L.enabled(True) is True


def test_a_table_with_the_rule_off_has_no_new_column_and_one_with_it_on_keeps_the_measured_ones(monkeypatch):
    monkeypatch.delenv(L.ENV, raising=False)
    canopy, height, blocked, grid = cliff_forest()
    plain = tree_table(canopy, height, None, None, blocked, grid, 1)
    off = tree_table(canopy, height, None, None, blocked, grid, 1, species_rule=False)
    on = tree_table(canopy, height, None, None, blocked, grid, 1, species_rule=True)
    print(len(plain), "trees,", on.landform)
    assert "imi" not in arrow_table(plain).column_names and plain.landform is None
    assert np.array_equal(plain.species, off.species)
    for f in ("east", "north", "height", "crown", "origin", "cell", "scale", "base", "trunk_east", "rule"):
        assert np.array_equal(getattr(on, f), getattr(off, f)), f
    assert {"imi", "species_rule"} <= set(arrow_table(on).column_names)
    assert on.landform["ruled"] == int((on.species != off.species).sum())
    for g in np.unique(on.group):
        assert np.array_equal(np.sort(on.species[on.group == g]), np.sort(off.species[off.group == g]))


def test_the_moisture_layer_is_due_only_when_the_switch_ran():
    from site2sim.validate.complete_check import expected_outputs, rules
    layers, vectors = rules()
    off = expected_outputs({"elevation"}, layers, vectors)
    on = expected_outputs({"elevation"}, layers, vectors, switched_on=frozenset({"moisture"}))
    print(sorted(set(on) - set(off)))
    assert "layers/moisture.tif" not in off and set(on) - set(off) == {"layers/moisture.tif"}
