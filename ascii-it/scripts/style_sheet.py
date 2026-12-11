#!/usr/bin/env python3
"""Render one image in every ascii_it style and tile them into a labelled contact sheet.

    python style_sheet.py photo.jpg --out sheet.jpg [--styles ghost,ink,neon] [extra ascii_it flags...]

Extra flags after the known ones are passed through to ascii_it.py (e.g. --cols 70).
"""
import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ascii_it import STYLES, load_font  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--out", required=True)
    p.add_argument("--styles", default=",".join(STYLES))
    p.add_argument("--tile", type=int, default=520)
    args, extra = p.parse_known_args()
    styles = [s.strip() for s in args.styles.split(",") if s.strip()]
    tiles = []
    with tempfile.TemporaryDirectory() as tmp:
        for st in styles:
            out = os.path.join(tmp, st + ".png")
            r = subprocess.run([sys.executable, os.path.join(HERE, "ascii_it.py"), args.input,
                                "--style", st, "--width", "1200", "--out", out] + extra,
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("style %s failed: %s" % (st, r.stderr.strip()), file=sys.stderr)
                continue
            im = Image.open(out).convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, im).convert("RGB")
            im.thumbnail((args.tile, args.tile))
            tiles.append((st, im))
    if not tiles:
        sys.exit("nothing rendered")
    n = len(tiles)
    cols = 3 if n > 4 else n
    rows = (n + cols - 1) // cols
    T, label_h = args.tile, 34
    sheet = Image.new("RGB", (cols * T, rows * (T + label_h)), "white")
    d = ImageDraw.Draw(sheet)
    font, _ = load_font(20)
    for i, (st, im) in enumerate(tiles):
        x, y = (i % cols) * T, (i // cols) * (T + label_h)
        sheet.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
        d.text((x + 10, y + T + 6), st, fill=(30, 30, 30), font=font)
    sheet.save(args.out, quality=90)
    print("wrote %s (%s)" % (args.out, ", ".join(s for s, _ in tiles)))


if __name__ == "__main__":
    main()
