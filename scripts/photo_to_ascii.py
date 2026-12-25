#!/usr/bin/env python3
"""
Turn a photo into a character grid and save it as data/ascii/<name>.json for
build.py to typeset. Only the grid is committed; the photo never enters the
repo.

Each cell stores a tone rather than a character: one base-36 digit, 0 (shadow,
left empty) to z (highlight, printed solid). That is finer than the ten
characters it prints with, which is what lets build.py animate the picture:
small swings in tone tip cells over to the next character.
Cells whose colour is close to ACCENT_HUE are flagged separately: they are the
one place the page uses colour.

    pip install Pillow
    python scripts/photo_to_ascii.py plate    ~/Pictures/mountains.jpg
    python scripts/photo_to_ascii.py portrait ~/Pictures/hat.jpg
    python scripts/build.py
"""
import colorsys
import json
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "ascii")
LEVELS = 36                      # tones per cell, stored as one base-36 digit
DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
ACCENT_HUE = (0.0, 0.045)        # hue centre and half-width, in turns: red-orange

# cols     : characters per row
# aspect   : character cell height / width as drawn (sets the row count)
# crop     : (left, top, right, bottom) as fractions of the photo
# contrast : >1 pushes tones apart;  lift: gamma, <1 opens the midtones
# accent   : flag the largest patch of strongly coloured cells near ACCENT_HUE
#
# Both presets are deliberately harsh. A single ink has no colour to separate
# things with, so shadows are dropped to empty and the picture is carried by
# shape: the portrait by sheer contrast, the plate by a steep gamma that clears
# the foliage but keeps the ridgelines inside the bright haze.
PRESETS = {
    "plate": dict(cols=150, aspect=5 / 3, crop=(0.0, 0.19, 1.0, 0.95),
                  contrast=1.25, lift=1.7, accent=False),
    "portrait": dict(cols=58, aspect=5 / 3, crop=(0.13, 0.34, 0.87, 0.69),
                     contrast=2.0, lift=1.3, accent=True),
}


def largest_patch(mask):
    """Keep only the biggest 8-connected group of flagged cells; drop the strays."""
    rows, cols = len(mask), len(mask[0])
    seen, best = set(), set()
    for y in range(rows):
        for x in range(cols):
            if not mask[y][x] or (x, y) in seen:
                continue
            patch, todo = set(), [(x, y)]
            while todo:
                cx, cy = todo.pop()
                if (cx, cy) in patch or not (0 <= cx < cols and 0 <= cy < rows) or not mask[cy][cx]:
                    continue
                patch.add((cx, cy))
                todo += [(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            seen |= patch
            best = max(best, patch, key=len)
    return [[(x, y) in best for x in range(cols)] for y in range(rows)]


def convert(name, path):
    o = PRESETS[name]
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    w, h = img.size
    l, t, r, b = o["crop"]
    img = img.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
    cols = o["cols"]
    rows = round(cols * img.height / (img.width * o["aspect"]))
    # The median pass flattens leaf-and-gravel noise into tonal masses, so an
    # area of one character reads as flat tone instead of static.
    small = img.resize((cols, rows), Image.LANCZOS).filter(ImageFilter.MedianFilter(3))
    lum = ImageEnhance.Contrast(ImageOps.autocontrast(small.convert("L"), cutoff=1)).enhance(o["contrast"])
    lpx, spx = lum.load(), small.load()

    tones, mask = [], []
    for y in range(rows):
        trow, mrow = "", []
        for x in range(cols):
            v = (lpx[x, y] / 255) ** o["lift"]
            hh, ss, vv = colorsys.rgb_to_hsv(*(c / 255 for c in spx[x, y]))
            dh = min(abs(hh - ACCENT_HUE[0]), 1 - abs(hh - ACCENT_HUE[0]))
            trow += DIGITS[min(LEVELS - 1, int(v * LEVELS))]
            mrow.append(o["accent"] and dh < ACCENT_HUE[1] and ss > 0.6 and vv > 0.42)
        tones.append(trow)
        mask.append(mrow)
    if o["accent"]:
        mask = largest_patch(mask)
    accent = ["".join("1" if hit else "0" for hit in row) for row in mask]

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"{name}.json")
    with open(out, "w") as f:
        json.dump({"cols": cols, "rows": rows, "aspect": o["aspect"], "tones": tones, "accent": accent}, f, indent=0)
    print(f"wrote {os.path.relpath(out)} ({cols} x {rows} = {cols * rows:,} characters, "
          f"{sum(r.count('1') for r in accent)} accent)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in PRESETS:
        sys.exit(f"usage: photo_to_ascii.py <{'|'.join(PRESETS)}> <photo>")
    convert(sys.argv[1], sys.argv[2])
