#!/usr/bin/env python3
"""fabkit: pull the free Quixel assets a catalogue names, and scout Fab for new ones.

  fabkit.py pull  [--catalogue F] [--content DIR] [--dry]
  fabkit.py scout [NEEDS] [--content DIR] [--dry] [--no-install] [--top N]

the last output line is PASS|FAIL fabkit <verb> (time) - note, exit 0 only on PASS.
--dry prints the plan and makes no editor call and no change. a run leaves a record under .runs/.
"""
import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fkcatalogue  # noqa: E402
import fkraw  # noqa: E402
import fkverbs  # noqa: E402

ROOT = HERE.parents[1]
ASSETS = ROOT / "tools" / "site2sim-ue" / "assets"
NOT_VERIFIED = ["every editor call", "the wait for an install", "the save", "the texture export"]


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    for name in ("pull", "scout"):
        p = sub.add_parser(name)
        p.add_argument("--catalogue", default=str(ASSETS / "catalogue.json"))
        p.add_argument("--content", default=str(ROOT / "ue" / "Content"), help="the project's Content folder")
        p.add_argument("--runs", default=str(ROOT / ".runs"))
        p.add_argument("--tuning", default=str(HERE / "tuning.json"))
        p.add_argument("--dry", action="store_true", help="print the plan, touch nothing")
        if name == "scout":
            p.add_argument("needs", nargs="?", default=str(ASSETS / "needs_hocking_hills_ground.json"))
            p.add_argument("--no-install", action="store_true", help="search, read and rank only")
            p.add_argument("--top", type=int)
            p.add_argument("--only", help="comma separated need ids, the rest are skipped")
            p.add_argument("--save-raw", metavar="DIR", help="save every raw reply here, for a replay")
            p.add_argument("--replay", metavar="DIR", help="rank from saved raw replies, no editor, no install")
    return ap


def run_pull(args, tuning, catalogue, session_factory, out, rec, run_dir):
    bad = fkcatalogue.check_catalogue(catalogue)
    if bad:
        raise fkverbs.Fail("catalogue: " + "; ".join(bad[:3]))
    if args.dry:
        res = fkverbs.pull(None, catalogue, args.content, tuning, dry=True)
    else:
        with session_factory(rec) as s:
            res = fkverbs.pull(s, catalogue, args.content, tuning)
    for it in res["installs"]:
        out(f"  {'would install' if args.dry else 'install'} {it['title']} ({it['kind']}, {it['tier']}) "
            f"{it['listing_id']}")
    for line in res["log"]:
        out(f"  {line}")
    rec["counts"] = {"planned": res["planned"], "installed": res["installed"]}
    rec["plan"] = res["installs"]
    extra = f", new top folders {res['new_top_folders']}" if res["new_top_folders"] else ""
    return f"{'dry, ' if args.dry else ''}{res['planned']} installs planned, {res['installed']} done{extra}"


def run_scout(args, tuning, catalogue, session_factory, out, rec, run_dir):
    doc = fkcatalogue.load(args.needs)
    needs = doc["needs"]
    if args.only:
        keep = set(args.only.split(","))
        if keep - {n["id"] for n in needs}:
            raise fkverbs.Fail(f"--only names unknown needs: {sorted(keep - {n['id'] for n in needs})}")
        needs = [n for n in needs if n["id"] in keep]
    bad = fkcatalogue.check_needs(needs, tuning)
    if bad:
        raise fkverbs.Fail("needs: " + "; ".join(bad[:3]))
    tuning = {**tuning, "weights": {**tuning["weights"], **doc.get("weights", {})}}
    if args.dry:
        total = 0
        for n in needs:
            k = min(n["install_count"], tuning["search"]["installs_cap"])
            total += k
            out(f"  need {n['id']}: {len(n['query'])} queries {n['query']}, {n['listing_type']}, "
                f"tier {n['tier']}, up to {k} installs")
        rec["counts"] = {"needs": len(needs), "up_to_installs": total}
        return f"dry, {len(needs)} needs, up to {total} installs, no editor call made"
    results, new_rows, today = [], [], fkverbs.stamp_today()
    if args.replay:
        make = lambda rec: fkraw.Replay(args.replay)  # noqa: E731
        args.no_install = True
    elif args.save_raw:
        make = lambda rec: fkraw.RawSaver(session_factory(rec), args.save_raw)  # noqa: E731
    else:
        make = session_factory
    fab = Path(args.content) / "Fab"
    start_gb = fkverbs.dir_gb(fab) if fab.is_dir() else 0.0
    with make(rec) as s:
        for n in needs:
            r = fkverbs.scout(s, n, catalogue, args.content, tuning, today, install=not args.no_install, top=args.top)
            results.append(r)
            got = [x["catalogue_row"] for x in r["rows"] if x.get("catalogue_row")]
            new_rows += got
            catalogue = catalogue + got  # a later need sees what this one installed
            out(fkverbs.table(r))
            if fab.is_dir() and fkverbs.dir_gb(fab) - start_gb > tuning["bytes_cap_gb"]:
                raise fkverbs.Fail(f"downloads passed {tuning['bytes_cap_gb']} GB")
    run_dir.mkdir(parents=True, exist_ok=True)
    fkverbs.dump(run_dir / "scout.json", results)
    (run_dir / "scout.md").write_text("\n\n".join(fkverbs.table(r) for r in results), encoding="utf-8")
    fkverbs.dump(run_dir / "catalogue_new.json", new_rows)
    rec["counts"] = {"needs": len(results), "installed": len(new_rows)}
    return f"{len(results)} needs ranked, {len(new_rows)} installed, tables in {run_dir.name}"


def main(argv=None, session_factory=None, out=print):
    args = build_parser().parse_args(argv)
    t0 = time.monotonic()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    run_dir = Path(args.runs) / f"{stamp}-fabkit-{args.verb}"
    rec = {"runId": run_dir.name, "verb": args.verb, "dry": args.dry, "steps": [], "counts": {},
           "notVerified": NOT_VERIFIED}
    if session_factory is None:
        from fksession import EditorSession
        session_factory = EditorSession
    try:
        tuning = json.loads(Path(args.tuning).read_text(encoding="utf-8"))
        catalogue = fkcatalogue.load(args.catalogue)["rows"]
        run = run_pull if args.verb == "pull" else run_scout
        note, ok = run(args, tuning, catalogue, session_factory, out, rec, run_dir), True
    except (fkverbs.Fail, OSError, ValueError, KeyError) as e:
        note, ok = f"{type(e).__name__ if not isinstance(e, fkverbs.Fail) else 'stopped'}: {e}", False
    except Exception as e:  # noqa: BLE001 - a session error must still end on a verdict line
        note, ok = f"{type(e).__name__}: {e}", False
    secs = time.monotonic() - t0
    rec.update(ok=ok, note=note, seconds=round(secs, 2))
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "record.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    except OSError:
        pass
    out(f"{'PASS' if ok else 'FAIL'} fabkit {args.verb} ({secs:.1f}s) - {note}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
