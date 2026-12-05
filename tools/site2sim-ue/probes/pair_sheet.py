"""before and after frames side by side, before left, after right, each labelled, one sheet per pose.

    uv run python ../tools/site2sim-ue/probes/pair_sheet.py <before dir> <after dir> <out dir>
        [--before-suffix s] [--after-suffix s]
a pose is a png name found in both folders (after the suffixes are taken off).
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

LABEL_PX = 28


def stems(folder, suffix):
    return {p.stem[: len(p.stem) - len(suffix)] if suffix else p.stem: p for p in Path(folder).glob("*.png")
            if p.stem.endswith(suffix) and not p.stem.endswith("__again")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("out")
    ap.add_argument("--before-suffix", default="")
    ap.add_argument("--after-suffix", default="")
    a = ap.parse_args()
    b, f = stems(a.before, a.before_suffix), stems(a.after, a.after_suffix)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    made = 0
    for name in sorted(set(b) & set(f)):
        with Image.open(b[name]) as ib, Image.open(f[name]) as ia:
            ib, ia = ib.convert("RGB"), ia.convert("RGB").resize(ib.size)
            w, h = ib.size
            sheet = Image.new("RGB", (2 * w, h + LABEL_PX), (20, 20, 20))
            sheet.paste(ib, (0, LABEL_PX))
            sheet.paste(ia, (w, LABEL_PX))
            d = ImageDraw.Draw(sheet)
            d.text((8, 8), f"{name}  before", fill=(235, 235, 235))
            d.text((w + 8, 8), f"{name}  after", fill=(235, 235, 235))
            sheet.save(out / f"{name}.png")
            made += 1
    print(f"{made} sheets in {out}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
