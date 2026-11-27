"""injected faults: each one, applied to a copy of the golden package, turns its named checks red.

and the rule from the check's life: a check may call itself proven or gating only if a fault names it.
"""

import pytest
from pkg_helpers import golden_with_vectors

from site2sim.process import run_process
from site2sim.validate import REGISTRY, exit_code, run_validate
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


@pytest.mark.parametrize("fault", FAULTS, ids=[f.id for f in FAULTS])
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


def test_fault_ids_are_unique_and_feet_is_listed_as_not_caught():
    ids = [f.id for f in FAULTS]
    assert len(ids) == len(set(ids))
    assert "heights_in_feet" in NOT_CAUGHT
