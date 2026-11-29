"""injected faults: each one, applied to a copy of the golden package, turns its named checks red.

and the rule from the check's life: a check may call itself proven or gating only if a fault names it.
"""

import pytest
from pkg_helpers import golden_with_vectors, open_ground_sites

from site2sim.process import run_process
from site2sim.validate import REGISTRY, exit_code, run_validate
from site2sim.validate import tuning as T
from site2sim.validate.faults import FAULTS, NOT_CAUGHT, inject


@pytest.fixture(scope="module")
def golden(tmp_path_factory):
    # the real gorge has no vector feature inside its square, so a synthetic overture slot gives the
    # vector faults something to break
    sites, req = golden_with_vectors(tmp_path_factory.mktemp("golden"))
    return run_process(req, root=sites).site


def test_the_true_package_is_green(golden):
    rep = run_validate(golden)
    print(rep["summary"]["line"])
    assert exit_code(rep) == 0


GOLDEN_FAULTS = [f for f in FAULTS if f.subject == "golden"]
OPEN_FAULTS = [f for f in FAULTS if f.subject == "open_ground"]


@pytest.mark.parametrize("fault", GOLDEN_FAULTS, ids=[f.id for f in GOLDEN_FAULTS])
def test_fault_turns_its_checks_red(golden, tmp_path, fault):
    bad = inject(golden, tmp_path / "pkg", fault.id)
    rep = run_validate(bad)
    line = rep["summary"]["line"]
    print(fault.id, "->", line)
    for row in rep["checks"]:
        if row["passed"] is False:
            print("  red", row["id"], row["measured"], row["evidence"][:200])
    assert exit_code(rep) == 1
    assert line.startswith("FAIL validate hocking_hills_gorge")
    for cid in fault.caught_by:
        assert cid in rep["summary"]["gating_failed"], f"{fault.id} did not turn {cid} red"
        assert cid in line


def test_injecting_never_touches_the_source(golden, tmp_path):
    def snapshot():
        files = [p for p in golden.rglob("*") if p.is_file() and "validation" not in p.parts]
        return {p.name: p.read_bytes() for p in files}

    before = snapshot()
    inject(golden, tmp_path / "pkg", "height_image_flipped")
    assert snapshot() == before


def test_only_checks_a_fault_names_are_proven_or_gating():
    named = {cid for f in FAULTS for cid in f.caught_by}
    trusted = {c.id for c in REGISTRY.checks if c.stage in ("proven", "gating")}
    print("named by faults", sorted(named))
    print("proven or gating", sorted(trusted))
    assert trusted <= named, f"no fault proves {sorted(trusted - named)}"
    assert named <= {c.id for c in REGISTRY.checks}, f"faults name unknown checks {sorted(named - trusted)}"


def test_fault_ids_are_unique_and_every_fault_has_a_known_subject():
    ids = [f.id for f in FAULTS]
    assert len(ids) == len(set(ids))
    assert not set(ids) & set(NOT_CAUGHT)
    # "anchored" faults are proved in test_anchor_package.py, on the gorge with a world anchor
    assert {f.subject for f in FAULTS} == {"golden", "open_ground", "anchored"}


@pytest.fixture(scope="module")
def open_ground(tmp_path_factory):
    # the golden gorge is all forest, so rung v1 has no open ground there. this bare synthetic site has
    # about 200 reference cells, and a reference that is the same hills averaged and raised 0.70 m
    sites, req = open_ground_sites(tmp_path_factory.mktemp("open"))
    return run_process(req, root=sites).site


V1 = ("terrain.v1_bias", "terrain.v1_rmse", "terrain.v1_shift")


def test_rung_v1_is_green_on_the_true_open_ground_site(open_ground):
    rep = run_validate(open_ground)
    print(rep["summary"]["line"])
    rows = {r["id"]: r for r in rep["checks"]}
    for cid in V1:
        print(cid, rows[cid]["passed"], rows[cid]["measured"], rows[cid]["evidence"])
    assert exit_code(rep) == 0
    assert all(rows[c]["passed"] for c in V1)
    m = rows["terrain.v1_bias"]["measured"]
    # worked by hand: the reference is the same hills, so ref - package is the datum gap, 0.70 m, and
    # nothing is left once it is off. the 1 m warp and the 5 x 5 cell average differ by centimetres
    assert m["cells"] > 150
    assert m["bias_m"] == pytest.approx(0.70, abs=0.05)
    assert abs(m["residual_bias_m"]) < 0.05
    assert rows["terrain.v1_rmse"]["measured"]["rmse_m"] < 0.1
    assert rows["terrain.v1_shift"]["measured"]["shift_cells"] < 0.15
    # the v1 block of the report carries the same numbers, beside what the rung can claim
    v1 = next(b for b in rep["rungs"] if b["id"] == "V1")
    print(v1["checks"])
    assert v1["checks"][0]["bias_m"] == m["bias_m"] and v1["checks"][0]["result"] == "pass"
    assert v1["checks"][1]["rmse_m"] == rows["terrain.v1_rmse"]["measured"]["rmse_m"]


def test_rung_v1_says_no_result_where_there_is_no_open_ground(tmp_path):
    # the same hills under 20 m of canopy everywhere: open ground needs canopy at 2 m or less, so no
    # reference cell is compared, 0 against the 30 it needs. no result is not a pass and never gates
    sites, req = open_ground_sites(tmp_path, canopy_m=20, site_id="forest_only")
    rep = run_validate(run_process(req, root=sites).site)
    rows = {r["id"]: r for r in rep["checks"]}
    print(rep["summary"]["line"])
    for cid in V1:
        print(cid, rows[cid]["result"], rows[cid]["passed"], rows[cid]["measured"], rows[cid]["evidence"])
    assert exit_code(rep) == 0
    assert all(rows[c]["result"] == "no_result" and rows[c]["passed"] is False for c in V1)
    assert rows["terrain.v1_bias"]["measured"] == {"cells": 0, "min_cells": T.V1_MIN_CELLS,
                                                   "open_share_of_site": 0.0}
    assert "0 open reference cells, fewer than 30" in rows["terrain.v1_bias"]["evidence"]
    assert set(rep["summary"]["no_result"]) >= set(V1) and not set(rep["summary"]["other_failed"]) & set(V1)


@pytest.mark.parametrize("fault", OPEN_FAULTS, ids=[f.id for f in OPEN_FAULTS])
def test_v1_fault_turns_its_checks_red(open_ground, tmp_path, fault):
    # a raw fault rebuilds the package, so the copy keeps the site's name
    bad = inject(open_ground, tmp_path / "x" / open_ground.name, fault.id)
    rep = run_validate(bad)
    line = rep["summary"]["line"]
    print(fault.id, "->", line)
    red = {row["id"]: row for row in rep["checks"] if row["result"] == "fail"}
    for cid, row in red.items():
        print("  red", cid, row["measured"], row["evidence"][:300])
    # the rung is proven, not gating, so the build still passes and the line names it as not gating
    for cid in fault.caught_by:
        assert cid in red, f"{fault.id} did not turn {cid} red"
        assert cid in line
    # nothing else noticed: the package agrees with itself, only the reference sees the mistake
    assert set(red) <= set(V1), f"{fault.id} also turned {sorted(set(red) - set(V1))} red"
