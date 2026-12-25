"""
The drawing kit behind build.py: two themes, a tiny SVG document builder, real
typesetting, and the character-grid renderer.

Type is set in Geist and Geist Mono (scripts/fonts, SIL OFL) and written into
each SVG as outlines. A README image cannot load a webfont, so outlining is the
only way the page looks the same on every machine; HarfBuzz does the shaping so
kerning survives. Each glyph is defined once per file and placed with <use>.

Nothing here draws a background. Every image is transparent and is built twice,
once per theme, so it sits on GitHub's own page colour in light and dark.
"""
import html
import json
import os
import random

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
ASSETS = os.path.join(ROOT, "assets")

W = 860                       # every full-width image
COLS = 5                      # the page grid: five equal columns
COL = W / COLS

# ink: primary text. sub: secondary text. faint: labels and captions.
# rule: hairlines (drawn at rule_op). paper: text on a solid ink button.
THEMES = {
    "dark": dict(ink="#ededed", sub="#a1a1a1", faint="#7d7d7d", rule="#ffffff", rule_op=0.14,
                 paper="#0a0a0a", accent="#ff5a3d"),
    "light": dict(ink="#171717", sub="#666666", faint="#757575", rule="#000000", rule_op=0.12,
                  paper="#ffffff", accent="#e03e1f"),
}

FONT_FILES = {
    "sans": "Geist-Regular.ttf",
    "medium": "Geist-Medium.ttf",
    "semibold": "Geist-SemiBold.ttf",
    "mono": "GeistMono-Regular.ttf",
}
# Live text is used only for the character grids, where any monospace will do.
MONO_STACK = "ui-monospace,'SF Mono',SFMono-Regular,'Cascadia Mono',Menlo,Consolas,'Liberation Mono',monospace"
EASE = "cubic-bezier(.16,1,.3,1)"
# Animation never hides anything by default: the resting state is the finished
# frame and keyframes only describe where things come *from*.
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.rm{display:none}}"


class Face:
    def __init__(self, file):
        path = os.path.join(HERE, "fonts", file)
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def shape(self, text, features=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, features or {})
        return [(self.tt.getGlyphName(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def outline(self, name):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: str(round(v)))
        self.glyphs[name].draw(pen)
        return pen.getCommands()


_faces = {}


def face(name):
    if name not in _faces:
        _faces[name] = Face(FONT_FILES[name])
    return _faces[name]


def measure(text, size, font="sans", tracking=0.0, features=None):
    f = face(font)
    g = f.shape(text, features)
    return (sum(a for _, a, _, _ in g) + tracking * f.upem * max(0, len(g) - 1)) * size / f.upem


class Doc:
    """One SVG. Collects body markup and the glyph outlines it ends up needing."""

    def __init__(self, w, h, theme, label):
        self.w, self.h, self.label = w, h, label
        self.t = THEMES[theme]
        self.body, self.css, self.defs = [], [], []
        self._ids = {}

    def add(self, markup):
        self.body.append(markup)

    def rule(self, y, x1=0, x2=None):
        """A hairline, snapped to the pixel grid."""
        self.add(f'<path d="M{x1} {y + 0.5}H{self.w if x2 is None else x2}" stroke="{self.t["rule"]}" '
                 f'stroke-opacity="{self.t["rule_op"]}"/>')

    def text(self, s, x, y, size, font="sans", fill="ink", anchor="start", tracking=0.0, features=None):
        """Set a line of type as outlines with its baseline at y. Returns its width."""
        f = face(font)
        glyphs = f.shape(s, features)
        track = tracking * f.upem
        k = size / f.upem
        width = (sum(a for _, a, _, _ in glyphs) + track * max(0, len(glyphs) - 1)) * k
        x0 = x - (width if anchor == "end" else width / 2 if anchor == "middle" else 0)
        uses, pen = [], 0
        for name, adv, ox, oy in glyphs:
            key = (font, name)
            if key not in self._ids:
                d = f.outline(name)
                self._ids[key] = None
                if d:
                    self._ids[key] = f"g{len(self.defs)}"
                    self.defs.append(f'<path id="g{len(self.defs)}" d="{d}"/>')
            if self._ids[key]:
                uses.append(f'<use href="#{self._ids[key]}" x="{round(pen + ox)}"'
                            + (f' y="{round(oy)}"' if oy else "") + "/>")
            pen += adv + track
        self.add(f'<g transform="translate({x0:.2f} {y:.2f}) scale({k:.5f} -{k:.5f})" '
                 f'fill="{self.t.get(fill, fill)}">{"".join(uses)}</g>')
        return width

    def label_(self, s, x, y, anchor="start", fill="faint", size=11):
        """Small uppercase mono label: section names, captions, axis text."""
        return self.text(s.upper(), x, y, size, "mono", fill, anchor, tracking=0.04)

    def svg(self):
        css = "".join(self.css)
        style = f"<style>{css}{REDUCED}</style>" if css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" fill="none" role="img" aria-label="{html.escape(self.label)}">'
                f'{style}<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')

    def save(self, name):
        os.makedirs(ASSETS, exist_ok=True)
        path = os.path.join(ASSETS, name)
        out = self.svg()
        with open(path, "w") as f:
            f.write(out)
        return len(out)


# ---------------------------------------------------------------- characters

RAMP = " .:-=+*#%@"           # tone 0..9, sparse to solid
NBSP = "\u00a0"               # browsers collapse runs of plain spaces in SVG text


def load_grid(name):
    with open(os.path.join(ROOT, "data", "ascii", f"{name}.json")) as f:
        return json.load(f)


def characters(doc, grid, x, y, width, resolve=0.0):
    """
    Print a photo_to_ascii grid as live monospace text, `width` px wide.

    Light in the photo is what gets drawn, in both themes: bright areas take
    the dense characters and shadow is left empty. Flipping the ramp for the
    light theme was tried and turns every shadow into a solid slab, so only the
    ink colour changes. textLength pins each row to the same width whatever
    monospace the viewer has. With resolve > 0 the picture resolves out of
    noise, row by row, over that many seconds. Returns the height drawn.
    """
    t = doc.t
    cw = width / grid["cols"]
    ch = cw * grid["aspect"]
    rng = random.Random(7)
    rows = []
    for n, (tones, accent) in enumerate(zip(grid["tones"], grid["accent"])):
        out, i = [], 0
        while i < len(tones):
            j = i
            while j < len(tones) and accent[j] == accent[i]:
                j += 1
            if accent[i] == "1":
                # the accent always prints solid: it is colour, not tone
                run = "".join(RAMP[max(6, int(v))] for v in tones[i:j])
                out.append(f'<tspan fill="{t["accent"]}">{run}</tspan>')
            else:
                out.append("".join(RAMP[int(v)] for v in tones[i:j]).replace(" ", NBSP))
            i = j
        attrs = f'x="{x:.1f}" y="{y + (n + 0.78) * ch:.1f}" textLength="{width:.1f}" lengthAdjust="spacing"'
        if resolve:
            delay = f'style="animation-delay:{n / grid["rows"] * resolve:.2f}s"'
            noise = "".join(rng.choice(".:-=+*") for _ in tones)
            rows.append(f'<text class="nz rm" {delay} {attrs} fill="{t["faint"]}">{noise}</text>')
            rows.append(f'<text class="px" {delay} {attrs}>{"".join(out)}</text>')
        else:
            rows.append(f'<text {attrs}>{"".join(out)}</text>')
    if resolve:
        doc.css.append("@keyframes px{from{opacity:0}}.px{animation:px .5s linear both}"
                       "@keyframes nz{from{opacity:.55}to{opacity:0}}.nz{opacity:0;animation:nz .5s linear both}")
    doc.add(f'<g font-family="{MONO_STACK}" font-size="{cw / 0.6:.2f}" fill="{t["ink"]}">{"".join(rows)}</g>')
    return grid["rows"] * ch
