"""
Shared look for every generated SVG: the dark terminal theme, the window
chrome, and the colour-ASCII renderer. Imported by the make_*.py generators.

Everything the generators emit is one self-contained SVG (inline CSS, no
scripts, no external fonts or images), because that is what GitHub will render
through an <img> tag with its animation intact.
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
ASSETS = os.path.join(ROOT, "assets")
STATIC = bool(os.environ.get("STATIC"))   # STATIC=1 -> frozen frame, no animation

BG, BG2, FRAME = "#0d1117", "#131a24", "#30363d"
MUTED, TEXT = "#7d8590", "#e6edf3"
ACCENT, GREEN, GOLD = "#22d3ee", "#39d353", "#f2cc60"
RED, PURPLE, PINK = "#ff6b5e", "#a371f7", "#f778ba"
DOTS = ("#ff5f56", "#ffbd2e", "#27c93f")
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
TITLEBAR_H = 30
CHAR = 0.6            # monospace advance as a fraction of font-size
EASE = "cubic-bezier(.2,.8,.2,1)"
NBSP = "\u00a0"      # browsers collapse runs of plain spaces in SVG text; these survive

# People who ask their OS for less motion get the finished frame straight away.
REDUCED = ("@media (prefers-reduced-motion:reduce){*{animation:none!important;"
           "opacity:1!important;transform:none!important}.rm{display:none!important}}")


def esc(s):
    return html.escape(s, quote=False)


def window(w, h, title, css="", defs="", label=None):
    """Opening tags for a terminal window: frame, title bar, traffic lights."""
    aria = f' role="img" aria-label="{html.escape(label)}"' if label else ""
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'font-family="{FONT}"{aria}>',
        f"<style>{'' if STATIC else css + REDUCED}</style>",
        "<defs>",
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG2}"/>'
        f'<stop offset="1" stop-color="{BG}"/></linearGradient>',
        f'<linearGradient id="ink" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{ACCENT}"/>'
        f'<stop offset="1" stop-color="{GREEN}"/></linearGradient>',
        f'<clipPath id="win"><rect width="{w}" height="{h}" rx="12"/></clipPath>',
        defs,
        "</defs>",
        f'<rect width="{w}" height="{h}" rx="12" fill="url(#bg)"/>',
        f'<line x1="0" y1="{TITLEBAR_H}" x2="{w}" y2="{TITLEBAR_H}" stroke="{FRAME}"/>',
    ]
    for i, dot in enumerate(DOTS):
        p.append(f'<circle cx="{20 + i * 16}" cy="{TITLEBAR_H / 2}" r="5" fill="{dot}"/>')
    p.append(f'<text x="{w / 2}" y="{TITLEBAR_H / 2 + 4}" fill="{MUTED}" font-size="12" '
             f'text-anchor="middle">{esc(title)}</text>')
    return p


def close(p, w, h):
    """Frame goes on last so nothing paints over the border."""
    p.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{FRAME}"/>')
    p.append("</svg>")
    return "".join(p)


def anim(cls, delay):
    return "" if STATIC else f' class="{cls}" style="animation-delay:{delay:.2f}s"'


def write(name, svg):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    with open(path, "w") as f:
        f.write(svg)
    print(f"wrote {os.path.relpath(path)} ({len(svg):,} bytes)")


def load_ascii(name):
    with open(os.path.join(ROOT, "data", "ascii", f"{name}.json")) as f:
        return json.load(f)


def _cls(i):
    return "c" + "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]


def ascii_art(art, x, y, scale=1.0, row_delay=0.0, start=0.0):
    """
    Draw a photo_to_ascii grid as one <text> per row, colour runs as <tspan>s.

    textLength pins every row to the same width whatever monospace font the
    viewer has, so the picture never shears. row_delay > 0 staggers the rows in.
    Returns (svg, css, width, height).
    """
    cw, ch = art["cell"][0] * scale, art["cell"][1] * scale
    width = art["cols"] * cw
    css = "".join(f".{_cls(i)}{{fill:{c}}}" for i, c in enumerate(art["palette"]))
    if row_delay:
        css += f"@keyframes row{{from{{opacity:0;transform:translateX(-8px)}}}}.row{{animation:row .5s {EASE} both}}"
    out = [f'<g font-size="{cw / CHAR:.2f}">']
    for n in range(art["rows"]):
        chars, cols = art["chars"][n], art["colours"][n]
        runs, i = [], 0
        while i < len(chars):
            j = i
            while j < len(chars) and (cols[j] == cols[i] or chars[j] == " "):
                j += 1                      # blanks have no colour: fold them into the run
            runs.append(f'<tspan class="{_cls(cols[i])}">{chars[i:j].replace(" ", NBSP)}</tspan>')
            i = j
        a = anim("row", start + n * row_delay) if row_delay else ""
        out.append(f'<text{a} x="{x:.1f}" y="{y + (n + 0.8) * ch:.1f}" '
                   f'textLength="{width:.1f}" lengthAdjust="spacing">{"".join(runs)}</text>')
    out.append("</g>")
    return "".join(out), css, width, art["rows"] * ch


# 5x7 pixel font for the wordmark
GLYPHS = {
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
}
GLYPH_W, GLYPH_H, GLYPH_GAP = 5, 7, 1


def word_cols(word):
    return len(word) * (GLYPH_W + GLYPH_GAP) - GLYPH_GAP


def pixel_word(word, x, y, step, fill, start=0.0, col_t=0.03, row_t=0.045):
    """A word in the pixel font; pixels drop in on a diagonal. Returns svg."""
    out, x0 = [], 0
    for ch in word:
        for r, row in enumerate(GLYPHS[ch]):
            for c, bit in enumerate(row):
                if bit == "#":
                    out.append(f'<rect{anim("px", start + (x0 + c) * col_t + r * row_t)} '
                               f'x="{x + (x0 + c) * step:.2f}" y="{y + r * step:.2f}" '
                               f'width="{step * 0.84:.2f}" height="{step * 0.84:.2f}" rx="{step * 0.2:.2f}" fill="{fill}"/>')
        x0 += GLYPH_W + GLYPH_GAP
    return "".join(out)


PIXEL_CSS = f"@keyframes px{{from{{opacity:0;transform:translateY(-6px)}}}}.px{{animation:px .45s {EASE} both}}"
FADE_CSS = f"@keyframes in{{from{{opacity:0;transform:translateY(6px)}}}}.in{{animation:in .5s {EASE} both}}"
BLINK_CSS = "@keyframes blink{50%{opacity:0}}.k{animation:blink 1.1s step-end infinite}"
