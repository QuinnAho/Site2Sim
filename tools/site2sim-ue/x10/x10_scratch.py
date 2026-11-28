#!/usr/bin/env python3
"""x10 host side: count the sample, make the scratch project, take it down. standard library only.

usage: x10_scratch.py count|make|teardown --sample <the sample's .uproject> --proj <scratch folder>

the scratch project holds a 5.9 project file and a Content junction to the sample's Content. the sample is
read only. teardown removes the junction first (rmdir, never recursive) and refuses to delete anything while
the link is still there, because a recursive delete could follow it into the sample.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TUNING = json.loads((HERE / "x10.json").read_text(encoding="utf-8-sig"))
JUNCTION = TUNING["sample_junction_name"]
EXTRA_PLUGINS = TUNING["scratch_plugins"]


def count(folder):
    """(files, bytes, folders) under folder. a link inside it is counted as one entry and never followed.

    folders is the list of directory paths relative to folder, so a new empty one shows up in a diff.
    """
    files = size = 0
    folders = []
    for root, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))
                   and not os.path.isjunction(os.path.join(root, d))]
        folders.extend(os.path.relpath(os.path.join(root, d), folder).replace(os.sep, "/") for d in dirs)
        for n in names:
            files += 1
            size += os.lstat(os.path.join(root, n)).st_size
    return files, size, sorted(folders)


def sample_root(uproject):
    p = Path(uproject).resolve()
    if p.suffix.lower() != ".uproject" or not p.is_file():
        sys.exit(f"FAIL x10_scratch - not a .uproject file: {uproject}")
    return p.parent


def is_link(path):
    return os.path.lexists(path) and (os.path.islink(path) or os.path.isjunction(path))


def make(sample_uproject, proj):
    root = sample_root(sample_uproject)
    proj = Path(proj).resolve()
    link = proj / JUNCTION
    if os.path.lexists(link):
        sys.exit(f"FAIL x10_scratch make - {link} already exists, run teardown first")
    src = json.loads(sample_uproject_text(sample_uproject))
    own = {d.name for d in (root / "Plugins").iterdir()} if (root / "Plugins").is_dir() else set()
    # the sample's engine plugins, minus the ones that live in the sample's own Plugins folder
    plugins = [p for p in src.get("Plugins", []) if p["Name"] not in own]
    names = {p["Name"] for p in plugins}
    plugins += [{"Name": n, "Enabled": True} for n in EXTRA_PLUGINS if n not in names]
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "Scratch.uproject").write_text(json.dumps(
        {"FileVersion": 3, "EngineAssociation": "5.9", "Category": "", "Description": "x10 scratch",
         "Plugins": plugins}, indent=1), encoding="utf-8")
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(root / "Content")],
                       capture_output=True, text=True)
    if r.returncode != 0 or not is_link(link):
        sys.exit(f"FAIL x10_scratch make - mklink failed: {r.stdout.strip()} {r.stderr.strip()}")
    print(f"PASS x10_scratch make - {proj / 'Scratch.uproject'} with {len(plugins)} plugins, "
          f"{JUNCTION} -> sample Content")


def sample_uproject_text(path):
    return Path(path).read_text(encoding="utf-8-sig")


def teardown(proj):
    proj = Path(proj).resolve()
    link = proj / JUNCTION
    if is_link(link):
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True)  # no /s
    if os.path.lexists(link):
        sys.exit(f"FAIL x10_scratch teardown - the {JUNCTION} link is still there, nothing deleted")
    if proj.exists():
        for dirpath, dirs, _ in os.walk(proj):
            hit = [d for d in dirs if is_link(os.path.join(dirpath, d))]
            if hit:
                sys.exit(f"FAIL x10_scratch teardown - a link remains at {dirpath}/{hit[0]}, nothing deleted")
        import shutil
        shutil.rmtree(proj)
    print(f"PASS x10_scratch teardown - link removed, {proj} deleted")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=["count", "make", "teardown"])
    ap.add_argument("--sample", required=True, help="the sample's .uproject")
    ap.add_argument("--proj", required=True, help="the scratch project folder")
    a = ap.parse_args()
    if a.verb == "count":
        files, size, folders = count(sample_root(a.sample))
        for d in folders:
            print(f"dir {d}")
        print(f"PASS x10_scratch count - {files} files, {size} bytes, {len(folders)} folders")
    elif a.verb == "make":
        make(a.sample, a.proj)
    else:
        teardown(a.proj)


if __name__ == "__main__":
    main()
