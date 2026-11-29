#!/usr/bin/env python3
"""v1 step 1: the oak pack in the worktree project, and its hashes.

python tools/site2sim-ue/v1/v1_pack.py copy|verify
- copy: a real copy (no junction) of the main checkout's Megaplant_Library into this worktree's project,
  read only on the source, then sha256 of every file of the copy into .runs/v1/pack_hashes.json.
- verify: hash the copy again and compare. any changed, added or missing file is a FAIL.
prints one PASS or FAIL line.
"""
import json
import shutil
import sys

import v1common as C


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else ""
    t = C.tuning()
    dst = C.ROOT / t["pack_dir"]
    if verb == "copy":
        src = (C.ROOT / t["pack_source"]).resolve()
        if dst.exists():
            print(f"FAIL v1 pack copy - {dst.name} is already in the worktree, verify it instead")
            return 1
        shutil.copytree(src, dst)
        hashes = C.hash_tree(dst)
        same = hashes == C.hash_tree(src)
        (C.ROOT / t["pack_hashes"]).parent.mkdir(parents=True, exist_ok=True)
        (C.ROOT / t["pack_hashes"]).write_text(json.dumps(hashes, indent=2), encoding="utf-8")
        size = sum(p.stat().st_size for p in dst.rglob("*") if p.is_file())
        ok = same and not any(p.is_symlink() for p in dst.rglob("*"))
        print(f"{'PASS' if ok else 'FAIL'} v1 pack copy - {len(hashes)} files, {size / 1e6:.1f} MB, "
              f"copy matches source {same}")
        return 0 if ok else 1
    if verb == "verify":
        ok, diff = C.pack_unchanged()
        print(f"{'PASS' if ok else 'FAIL'} v1 pack verify - "
              f"{'all hashes match' if ok else f'{len(diff)} changed: {diff[:10]}'}")
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
