"""the golden gorge on a world anchor: the whole package follows the offset and validates green, and the
anchor's own fault turns frame.anchor red."""

import pytest
from pkg_helpers import golden_anchored

from site2sim.frames.engine_coords import CM_PER_M
from site2sim.package import BUILD_JSON, MANIFEST, read_json
from site2sim.process import run_process
from site2sim.process.vector_grid import read_site_vector
from site2sim.validate import exit_code, run_validate
from site2sim.validate.faults import FAULTS, inject

ANCHORED_FAULTS = [f for f in FAULTS if f.subject == "anchored"]


@pytest.fixture(scope="module")
def anchored(tmp_path_factory):
    sites, req = golden_anchored(tmp_path_factory.mktemp("anchored"))
    return run_process(req, root=sites).site, req


def row(rep, cid):
    return next(r for r in rep["checks"] if r["id"] == cid)


def test_the_anchored_package_is_green(anchored):
    site, req = anchored
    rep = run_validate(site)
    a = row(rep, "frame.anchor")
    print(rep["summary"]["line"])
    print("frame.anchor", a["measured"], a["evidence"])
    assert exit_code(rep) == 0
    assert a["passed"] is True and a["measured"] == 0.0


def test_everything_moves_by_the_offset(anchored):
    site, req = anchored
    m, b = read_json(site / MANIFEST), read_json(site / BUILD_JSON)
    x0, ytop = req.first_vertex_m
    off = m["frame"]["anchor"]["offset_m"]
    print("offset", off, "first vertex", (x0, ytop), "location_cm", b["location_cm"])
    assert (off["east"], off["north"]) == req.centre_m
    # the landscape's corner is the first vertex in engine cm, y flipped
    assert (b["location_cm"]["x"], b["location_cm"]["y"]) == (x0 * CM_PER_M, -ytop * CM_PER_M)
    # trees stand inside the moved square, nowhere near the anchor's origin
    t, _, _ = read_site_vector(site / "layers/trees.parquet")
    east, north = t["east_m"].to_numpy(), t["north_m"].to_numpy()
    half = req.site_half_m
    print("trees", len(east), "east", east.min(), "to", east.max(), "half", half)
    assert len(east) > 0
    assert (abs(east - req.centre_m[0]) <= half).all() and (abs(north - req.centre_m[1]) <= half).all()


@pytest.mark.parametrize("fault", ANCHORED_FAULTS, ids=[f.id for f in ANCHORED_FAULTS])
def test_anchor_fault_turns_its_checks_red(anchored, tmp_path, fault):
    site, _ = anchored
    rep = run_validate(inject(site, tmp_path / "pkg", fault.id))
    print(fault.id, "->", rep["summary"]["line"])
    for r in rep["checks"]:
        if r["passed"] is False:
            print("  red", r["id"], r["measured"], r["evidence"][:200])
    assert exit_code(rep) == 1
    for cid in fault.caught_by:
        assert cid in rep["summary"]["gating_failed"], f"{fault.id} did not turn {cid} red"
