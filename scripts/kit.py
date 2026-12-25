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
import math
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


def characters(doc, grid, x, y, width, frames=16, beat=0.17):
    """
    Print a photo_to_ascii grid as live monospace text, `width` px wide, and
    keep it moving.

    Light in the photo is what gets drawn, in both themes: bright areas take
    the dense characters and shadow is left empty. Flipping the ramp for the
    light theme was tried and turns every shadow into a solid slab, so only the
    ink colour changes. textLength pins each row to the same width whatever
    monospace the viewer has.

    The motion is a slow band of light crossing the picture on a diagonal, with
    a little grain. SVG text cannot change its characters, so the loop is drawn
    as `frames` complete pictures and CSS shows one at a time, `beat` seconds
    each. Stepped on purpose: the image repaints a few times a second rather
    than sixty. Returns the height drawn.
    """
    t = doc.t
    cols, rows = grid["cols"], grid["rows"]
    cw = width / cols
    ch = cw * grid["aspect"]
    tone = [[int(c, 36) / 36 for c in row] for row in grid["tones"]]
    rng = random.Random(7)
    grain = [[[rng.uniform(-1, 1) for _ in range(cols)] for _ in range(rows)] for _ in range(frames)]

    def level(f, r, c):
        # two crossing swells so the light never reads as a single bar sweeping by
        a = math.sin(2 * math.pi * (f / frames - c / 96 - r / 70))
        b = math.sin(2 * math.pi * (2 * f / frames + c / 61 - r / 43))
        v = tone[r][c] * (1 + 0.20 * a + 0.07 * b) + 0.022 * grain[f][r][c] * (tone[r][c] > 0.08)
        return max(0, min(len(RAMP) - 1, int(v * len(RAMP))))

    out = []
    for f in range(frames):
        lines = []
        for r in range(rows):
            accent, parts, i = grid["accent"][r], [], 0
            while i < cols:
                j = i
                while j < cols and accent[j] == accent[i]:
                    j += 1
                if accent[i] == "1":
                    # the accent always prints solid: it is colour, not tone
                    run = "".join(RAMP[max(6, level(f, r, c))] for c in range(i, j))
                    parts.append(f'<tspan fill="{t["accent"]}">{run}</tspan>')
                else:
                    parts.append("".join(RAMP[level(f, r, c)] for c in range(i, j)).replace(" ", NBSP))
                i = j
            lines.append(f'<text x="{x:.1f}" y="{y + (r + 0.78) * ch:.1f}" textLength="{width:.1f}" '
                         f'lengthAdjust="spacing">{"".join(parts)}</text>')
        # Frame 0 is the resting picture. The others are switched off by an
        # attribute, so they stay off if the CSS never runs or motion is reduced.
        if frames == 1:
            out.append("".join(lines))
        else:
            rest = "" if f == 0 else ' opacity="0"'
            out.append(f'<g class="fr"{rest} style="animation-delay:{f * beat - frames * beat:.2f}s">{"".join(lines)}</g>')
    if frames > 1:
        doc.css.append(f"@keyframes fr{{0%{{opacity:1}}{100 / frames:.3f}%,100%{{opacity:0}}}}"
                       f".fr{{animation:fr {frames * beat:.2f}s step-end infinite}}")
    doc.add(f'<g font-family="{MONO_STACK}" font-size="{cw / 0.6:.2f}" fill="{t["ink"]}">{"".join(out)}</g>')
    return rows * ch
