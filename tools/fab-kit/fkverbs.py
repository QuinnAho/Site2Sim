"""the two verbs, pull and scout, written against a session object.

a session has: search(args), details(listing_id), install(args), wait_done(listing_id, scan_id, kind,
timeout_sec), save_all(), export_base_color(kind, folder), sleep(sec). the real one talks to the editor
(fksession.py), the tests use a fake. nothing here touches the editor or the network on its own.
"""
import json
from datetime import UTC, datetime
from pathlib import Path

import fkmeasure
import fkplan
import fkrank
import fkscan

SOURCE = "Fab, Quixel Megascans"
LICENSE = "Fab Professional license, free listing"


class Fail(Exception):
    """a run that must end on a FAIL line, with a plain reason."""


def is_throttle(exc):
    return "too many requests" in str(exc).lower()


def with_backoff(session, fn, tuning, log):
    """call fn, and on 'too many requests' sleep and try again. the third in a row stops the run."""
    b = tuning["backoff"]
    for n in range(1, b["tries"] + 1):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - any session error is judged by its text
            if not is_throttle(e):
                raise
            log.append(f"too many requests ({n} of {b['tries']})")
            if n == b["tries"]:
                raise Fail(f"Fab said too many requests {n} times in a row") from None
            session.sleep(b["sleep_sec"])


def install_args(listing_id, title, tuning):
    return {"listingId": listing_id, "assetFormat": tuning["install_format"], "title": title}


def first_call(session, listing_id, title, tuning, log):
    return with_backoff(session, lambda: session.install(install_args(listing_id, title, tuning)), tuning, log)


def finish_install(session, listing_id, title, tier, scan_id, kind, tuning, log, first=None):
    """both install calls, then wait for the editor. returns the tier file used."""
    r = first or first_call(session, listing_id, title, tuning, log)
    chosen = None
    if r.get("status") == "choose-file":
        files = fkscan.tier_files(r.get("files"))
        chosen = files.get(tier)
        if not chosen:
            raise Fail(f"{title}: no {tier} file, the call offered {sorted(files)}")
        if scan_id and chosen["scan_id"] != scan_id.lower():
            raise Fail(f"{title}: file is scan {chosen['scan_id']}, the catalogue says {scan_id}")
        args = {**install_args(listing_id, title, tuning), "fileId": chosen["fileId"]}
        r = with_backoff(session, lambda: session.install(args), tuning, log)
    if r.get("status") != "handed-to-editor":
        raise Fail(f"{title}: install answered {r.get('status')!r}")
    got = session.wait_done(listing_id, (chosen or {}).get("scan_id") or scan_id, kind, tuning["wait"]["timeout_sec"])
    if got == "timeout":
        raise Fail(f"{title}: the editor did not finish in {tuning['wait']['timeout_sec']} s")
    return chosen


def dir_gb(path):
    return sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) / 1e9


def pull(session, catalogue, content_dir, tuning, dry=False):
    """install what the catalogue names and disk lacks. returns {"planned", "installed", "new_top_folders", "log"}."""
    log = []
    plan = fkplan.plan_installs(catalogue, fkplan.on_disk(content_dir))
    out = {"planned": len(plan), "installs": plan, "installed": 0, "new_top_folders": [], "log": log}
    if dry or not plan:
        return out
    before = fkplan.top_folders(content_dir)
    start_gb = dir_gb(Path(content_dir) / "Fab") if (Path(content_dir) / "Fab").is_dir() else 0.0
    for b in fkplan.batch(plan, tuning["batch"]["size"], tuning["batch"]["pause_sec"]):
        if b["pause_before_sec"]:
            session.sleep(b["pause_before_sec"])
        for it in b["items"]:
            finish_install(session, it["listing_id"], it["title"], it["tier"], it["scan_id"], it["kind"], tuning, log)
            out["installed"] += 1
        session.save_all()
        session.save_all()
        if (Path(content_dir) / "Fab").is_dir() and dir_gb(Path(content_dir) / "Fab") - start_gb > tuning["bytes_cap_gb"]:
            raise Fail(f"downloads passed {tuning['bytes_cap_gb']} GB")
    missing = fkplan.plan_installs(catalogue, fkplan.on_disk(content_dir))
    if missing:
        raise Fail("after the install these are still not on disk: " + ", ".join(m["folder"] for m in missing))
    out["new_top_folders"] = sorted(fkplan.top_folders(content_dir) - before)
    return out


def search_need(session, need, tuning, log):
    """every page of every query word, free Megascans only. {listingId: result}."""
    s = tuning["search"]
    seen = {}
    for seller in tuning["seller_ids"]:  # the search takes one seller id, so one pass per seller
        for kw in need["query"]:
            args = {"keywords": kw, "listingTypes": need["listing_type"], "bFreeOnly": True,
                    "sellers": seller, "count": s["page_count"]}
            if need.get("category_slug"):
                args["categories"] = need["category_slug"]
            for _ in range(s["max_pages"]):
                page = with_backoff(session, lambda a=dict(args): session.search(a), tuning, log)
                for r in page.get("results", []):
                    if r.get("free"):
                        seen.setdefault(r["listingId"], r)
                if len(page.get("results", [])) < s["page_count"] or not page.get("nextCursor"):
                    break
                args["cursor"] = page["nextCursor"]
    return seen


def kind_of(detail):
    if detail.get("listingType") == "material":
        return "surface"
    return "plant" if detail.get("category") == "Plants" else "3d"


def measure(session, need, kind, folder, tuning):
    """measures of an installed surface, or {} when the session cannot export its base colour."""
    path = session.export_base_color(kind, folder)
    if not path:
        return {}
    import numpy as np
    from PIL import Image
    img = np.asarray(Image.open(path).convert("RGB"))
    m = {"mean_albedo": round(fkmeasure.mean_albedo(img), 4),
         "tiling": round(fkmeasure.tiling_score(img, tuning["tiling_window_frac"]), 4),
         "mean_lab": [round(float(x), 2) for x in fkmeasure.mean_lab(img)]}
    hpath = session.export_height(kind, folder)
    if hpath:
        h = np.asarray(Image.open(hpath)).astype("float64")
        if h.ndim == 3:
            h = h[..., 0]
        h = h / (65535.0 if h.max() > 255 else 255.0)
        m["height_p5_p95"] = [round(float(x), 4) for x in np.percentile(h, [5, 95])]
    band = need.get("albedo_band")
    if band:
        m["albedo_in_band"] = band[0] <= m["mean_albedo"] <= band[1]
    return m


def scout(session, need, catalogue, content_dir, tuning, today, install=True, top=None):
    """rank one need. installs the top few unless install is False. returns the table rows and a log."""
    log = []
    have = {r["listing_id"] for r in catalogue}
    found = search_need(session, need, tuning, log)
    ids = fkrank.prerank(list(found.values()), need, tuning)[: tuning["search"]["details_cap"]]
    details = [with_backoff(session, lambda i=i: session.details(i), tuning, log) for i in ids]
    ranked = fkrank.rank(details, need, tuning)
    n = min(need["install_count"], tuning["search"]["installs_cap"], top or tuning["search"]["top"])
    rows = []
    for k, cand in enumerate(ranked["ranked"][:n], start=1):
        d = next(x for x in details if x["listingId"] == cand["listingId"])
        row = {**cand, "kind": kind_of(d), "in_catalogue": cand["listingId"] in have, "installed": False}
        title = fkplan.slug(d["title"]) or f"{need['id']}_{k}"
        try:
            first = first_call(session, cand["listingId"], title, tuning, log)
        except Fail:
            raise
        except Exception as e:  # noqa: BLE001 - a listing the account cannot download is a row, not a stop
            row.update(tiers=[], scan_id=None, error=str(e)[:160])
            rows.append(row)
            continue
        files = fkscan.tier_files(first.get("files"))
        row["tiers"] = sorted(files)
        row["scan_id"] = next(iter(files.values()))["scan_id"] if files else None
        if install and not row["in_catalogue"]:
            chosen = finish_install(session, cand["listingId"], title, need["tier"], row["scan_id"], row["kind"],
                                    tuning, log, first=first)
            session.save_all()
            session.save_all()
            folder = next((f for f in fkplan.on_disk(content_dir)[row["kind"]]
                           if f.lower().endswith("_" + (chosen or {}).get("scan_id", "?"))), None)
            got = measure(session, need, row["kind"], folder, tuning) if folder else {}
            row.update(installed=bool(folder), folder=folder, measures=got,
                       catalogue_row={"listing_id": cand["listingId"], "title": d["title"], "seller": d["seller"],
                                      "scan_id": (chosen or {}).get("scan_id"), "folder": folder, "kind": row["kind"],
                                      "tier": need["tier"], "source": SOURCE, "license": LICENSE,
                                      "free": True, "ai_generated": bool(d.get("aiGenerated")),
                                      "published": (d.get("publishedAt") or "")[:10], "pulled": today,
                                      "measures": row.get("measures", {})})
        rows.append(row)
    return {"need": need["id"], "searched": len(found), "detailed": len(details), "rows": rows,
            "rejected": ranked["rejected"], "log": log}


def table(result):
    """a plain ranked table with the reasons, for the run folder."""
    lines = [f"## {result['need']}: {result['searched']} found, {result['detailed']} read, "
             f"{len(result['rejected'])} rejected", "", "| # | listing | title | score | scan m | installed | why |",
             "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(result["rows"], start=1):
        lines.append(f"| {i} | {r['listingId'][:8]} | {r['title']} | {r['score']:g} | {r['scan_m']} | "
                     f"{'yes' if r['installed'] else 'no'} | {'; '.join(r['reasons'])}"
                     f"{' | INSTALL CALL FAILED: ' + r['error'] if r.get('error') else ''} |")
    return "\n".join(lines)


def stamp_today():
    return datetime.now(UTC).strftime("%Y-%m-%d")


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2), encoding="utf-8")
