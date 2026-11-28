"""lane 2d step 1, outside the engine: the four fixture proofs from one or two dumps. standard library only.

    python scatter_fixture_proof.py <dump.json> [<second dump.json>]
prints one line per proof and exits 0 only when every proof that could run passed.
weights: every 'weights' instance sits where ProbeWest is 0.5 or more, which on the fixture is x <= 0 cm
(column 63 of 127 is the 0.5 seam at x 0, 1 m a column). table: 20 instances within 1 cm of the 20 places
in x and y. copy: copy_all holds 60, copy_kept fewer, and a second dump has the same counts and places.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scatter_fixture_build_table as FT  # noqa: E402

SEAM_TOL_CM = 1.0
PLACE_TOL_CM = 1.0


def by(rows, name):
    return [r for r in rows if r["class"] == name]


def proofs(rows, again=None):
    out = []
    w = by(rows, "weights")
    bad = [r for r in w if r["x"] > SEAM_TOL_CM]
    out.append((bool(w) and not bad, f"weights: {len(w) - len(bad)} of {len(w)} inside the ProbeWest mask"
                                     + (f", {len(bad)} outside (worst x {max(r['x'] for r in bad):.0f} cm)"
                                        if bad else "")))
    t = by(rows, "table")
    hits = sum(1 for x, y, _, _ in FT.TABLE
               if any(abs(r["x"] - x) <= PLACE_TOL_CM and abs(r["y"] - y) <= PLACE_TOL_CM for r in t))
    out.append((len(t) == 20 and hits == 20, f"table: {len(t)} instances, {hits} of 20 places within 1 cm"))
    a, k = len(by(rows, "copy_all")), len(by(rows, "copy_kept"))
    out.append((a == 60 and 0 < k < 60, f"copy: {a} copied, {k} after the density filter"))
    if again is not None:
        def key(rs):
            return sorted((r["class"], round(r["x"], 1), round(r["y"], 1)) for r in rs)
        same = key(rows) == key(again)
        out.append((same, f"repeat: {len(again)} instances on the second run, "
                          f"{'same' if same else 'different'} classes and places"))
    return out


def main():
    rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    again = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")) if len(sys.argv) > 2 else None
    res = proofs(rows, again)
    for ok, line in res:
        print(("PASS " if ok else "FAIL ") + line)
    return 0 if all(ok for ok, _ in res) else 1


if __name__ == "__main__":
    sys.exit(main())
