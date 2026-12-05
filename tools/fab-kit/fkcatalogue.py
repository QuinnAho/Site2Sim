"""the catalogue and needs files: loading and the checks that keep them honest."""
import json
import re
from pathlib import Path

from fkplan import KIND_DIR

ROW_KEYS = ("listing_id", "title", "seller", "scan_id", "folder", "kind", "tier", "source", "license",
            "published")
NEED_KEYS = ("id", "serves", "kind", "listing_type", "query", "wanted", "unwanted", "region_family",
             "min_scan_m", "tier", "install_count")
LOCAL_PATH = re.compile(r"[A-Za-z]:[\\/]|\\\\|/Users/|/home/")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_catalogue(rows):
    """a list of plain problems, empty when every row is whole. source, date and license are mandatory."""
    bad = []
    for i, r in enumerate(rows):
        who = r.get("title") or f"row {i}"
        for k in ROW_KEYS:
            if not str(r.get(k) or "").strip():
                bad.append(f"{who}: no {k}")
        if r.get("kind") not in KIND_DIR:
            bad.append(f"{who}: kind {r.get('kind')!r} is not one of {sorted(KIND_DIR)}")
        if LOCAL_PATH.search(json.dumps(r)):
            bad.append(f"{who}: holds a local path")
        if not str(r.get("folder") or "").lower().endswith("_" + str(r.get("scan_id") or "?").lower()):
            bad.append(f"{who}: folder does not end in the scan id")
    ids = [r.get("listing_id") for r in rows]
    bad += [f"listing {x} twice" for x in sorted({x for x in ids if ids.count(x) > 1})]
    return bad


def check_needs(needs, tuning):
    bad = []
    for i, n in enumerate(needs):
        who = n.get("id") or f"need {i}"
        for k in NEED_KEYS:
            if k not in n:
                bad.append(f"{who}: no {k}")
        if n.get("tier") not in tuning["tier_px"]:
            bad.append(f"{who}: tier {n.get('tier')!r}")
        if n.get("region_family") not in tuning["regions"]:
            bad.append(f"{who}: region family {n.get('region_family')!r}")
        if n.get("kind") not in KIND_DIR:
            bad.append(f"{who}: kind {n.get('kind')!r}")
        if not 1 <= (n.get("install_count") or 0) <= tuning["search"]["installs_cap"]:
            bad.append(f"{who}: install_count over the cap")
    return bad
