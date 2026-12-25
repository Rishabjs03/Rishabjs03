#!/usr/bin/env python3
"""
Turn a photo into colour ASCII art and save it as a small JSON grid
(data/ascii/<name>.json) that the SVG generators embed.

Only the grid is committed -- the photo itself never enters the repo. Each cell
keeps one glyph (picked from a density ramp by luminance) and one palette index
(the photo's own colour, lifted so it reads on a dark terminal background).

    pip install Pillow
    python scripts/photo_to_ascii.py hero     ~/Pictures/mountains.jpg
    python scripts/photo_to_ascii.py portrait ~/Pictures/hat.jpg

Then re-run make_hero.py / make_neofetch.py. Tune a preset below to re-crop.
"""
import colorsys
import json
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "data", "ascii")

# Glyphs from sparse to dense. No XML-special characters, so rows drop straight
# into an SVG <text>.
RAMP = " .:-=+*#%@"

# cols        : glyphs per row
# cell        : glyph cell (w, h) in px at the size the SVG draws it -- sets the row count
# crop        : (left, top, right, bottom) as fractions of the photo
# colours     : palette size after quantising
# contrast    : >1 pushes luminance apart before picking glyphs
# lift        : gamma on luminance before picking glyphs (<1 = denser midtones)
# floor/gamma : lift dark colours so they stay visible on a dark background
PRESETS = {
    "hero": dict(cols=150, cell=(5.4, 9.0), crop=(0.0, 0.12, 1.0, 0.96),
                 colours=44, contrast=1.1, lift=0.72, floor=0.30, gamma=0.60, saturation=2.0),
    "portrait": dict(cols=58, cell=(5.4, 9.0), crop=(0.13, 0.34, 0.87, 0.80),
                     colours=30, contrast=1.1, lift=0.75, floor=0.30, gamma=0.62, saturation=2.0),
}


def convert(name, path):
    o = PRESETS[name]
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    w, h = img.size
    l, t, r, b = o["crop"]
    img = img.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
    cw, ch = o["cell"]
    cols = o["cols"]
    rows = round(cols * cw * img.height / (img.width * ch))
    # A light median pass flattens leaf-and-gravel noise into tonal masses, so
    # areas of one glyph read as flat tone instead of static.
    small = img.resize((cols, rows), Image.LANCZOS).filter(ImageFilter.MedianFilter(o.get("smooth", 3)))

    # glyph <- luminance
    lum = ImageEnhance.Contrast(ImageOps.autocontrast(small.convert("L"), cutoff=1)).enhance(o["contrast"])
    lum = lum.point(lambda v: round(255 * (v / 255) ** o["lift"]))      # <1 opens up the midtones
    lpx = lum.load()

    # colour <- the photo, lifted for a dark background
    lifted = Image.new("RGB", small.size)
    spx, dpx = small.load(), lifted.load()
    for y in range(rows):
        for x in range(cols):
            rr, gg, bb = (c / 255 for c in spx[x, y])
            hh, ss, vv = colorsys.rgb_to_hsv(rr, gg, bb)
            vv = o["floor"] + (1 - o["floor"]) * (vv ** o["gamma"])
            ss = min(1.0, ss * o["saturation"])
            dpx[x, y] = tuple(round(c * 255) for c in colorsys.hsv_to_rgb(hh, ss, vv))
    quant = lifted.quantize(colors=o["colours"], method=Image.MEDIANCUT, dither=Image.NONE)
    pal = quant.getpalette()[: o["colours"] * 3]
    palette = ["#%02x%02x%02x" % tuple(pal[i:i + 3]) for i in range(0, len(pal), 3)]
    qpx = quant.load()

    chars, colours = [], []
    for y in range(rows):
        chars.append("".join(RAMP[min(len(RAMP) - 1, lpx[x, y] * len(RAMP) // 256)] for x in range(cols)))
        colours.append([qpx[x, y] for x in range(cols)])

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"{name}.json")
    with open(out, "w") as f:
        json.dump({"cols": cols, "rows": rows, "cell": [cw, ch], "palette": palette,
                   "chars": chars, "colours": colours}, f, separators=(",", ":"))
    print(f"wrote {os.path.relpath(out)} ({cols}x{rows} glyphs, {len(palette)} colours)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in PRESETS:
        sys.exit(f"usage: photo_to_ascii.py <{'|'.join(PRESETS)}> <photo>")
    convert(sys.argv[1], sys.argv[2])
