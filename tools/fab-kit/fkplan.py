"""what to install and in what batches, no editor. a scan counts as installed when a folder of its kind
ends in its id, in either letter case, since file names lower-case the id and folders do not."""
import re
from pathlib import Path

KIND_DIR = {"surface": "Surfaces", "3d": "3D", "plant": "Plants"}


def on_disk(content_dir):
    """{kind: set of folder names} under Content/Fab/Megascans. a missing folder is an empty set."""
    base = Path(content_dir) / "Fab" / "Megascans"
    out = {}
    for kind, sub in KIND_DIR.items():
        p = base / sub
        out[kind] = {f.name for f in p.iterdir() if f.is_dir()} if p.is_dir() else set()
    return out


def top_folders(content_dir):
    p = Path(content_dir)
    return {f.name for f in p.iterdir() if f.is_dir()} if p.is_dir() else set()


def installed(row, disk):
    want = "_" + row["scan_id"].lower()
    return any(f == row["folder"] or f.lower().endswith(want) for f in disk.get(row["kind"], ()))


def install_title(row):
    """the Title passed to install: the folder name without its trailing scan id."""
    tail = "_" + row["scan_id"]
    f = row["folder"]
    return f[: -len(tail)] if f.endswith(tail) else f


def plan_installs(catalogue, disk):
    """the catalogue rows whose scan is not on disk, one per listing, in catalogue order."""
    seen, out = set(), []
    for row in catalogue:
        if row["listing_id"] in seen or installed(row, disk):
            continue
        seen.add(row["listing_id"])
        out.append({"listing_id": row["listing_id"], "title": install_title(row), "kind": row["kind"],
                    "scan_id": row["scan_id"], "tier": row["tier"], "folder": row["folder"]})
    return out


def batch(installs, size, pause):
    """[{"items": [...], "pause_before_sec": n}]. the first batch starts at once, later ones wait."""
    return [{"items": installs[i:i + size], "pause_before_sec": 0 if i == 0 else pause}
            for i in range(0, len(installs), size)]


def slug(title, limit=40):
    """a folder prefix from a listing title: lower case words joined by underscores, cut at a word."""
    words = re.findall(r"[a-z0-9]+", (title or "").lower())
    out = ""
    for w in words:
        if len(out) + len(w) + (1 if out else 0) > limit:
            break
        out = f"{out}_{w}" if out else w
    return out
