#!/usr/bin/env python3
"""
Build assets/hero.svg: the opening shot. A photo of me rendered as colour
ASCII fills a terminal window, wiped in top to bottom like a slow print, with
the pixel wordmark in a floating pane over the tree line.

The picture comes from data/ascii/hero.json (see photo_to_ascii.py), so this
runs without the photo. Edit the copy below and re-run; STATIC=1 freezes it.
"""
from term import (ACCENT, BG, BLINK_CSS, FADE_CSS, FRAME, GREEN, MUTED, PIXEL_CSS, STATIC, TEXT,
                  TITLEBAR_H, anim, ascii_art, close, esc, load_ascii, pixel_word, window, word_cols, write)

W = 860
STATUS_H = 32
LINES = ["RISHAB", "AGARWAL"]
ROLE = "AI Engineer & Full Stack Developer"
TAGLINE = "building intelligent web experiences"
WIPE = 1.9            # seconds for the picture to print in

art = load_ascii("hero")
art_svg, art_css, art_w, art_h = ascii_art(art, 0, TITLEBAR_H, scale=W / (art["cols"] * art["cell"][0]))
H = round(TITLEBAR_H + art_h + STATUS_H)
status_y = TITLEBAR_H + art_h

css = art_css + PIXEL_CSS + FADE_CSS + BLINK_CSS + (
    # The cover sits below the picture by default and only starts on top of it
    # while the animation runs, so the art still shows if CSS is ever dropped.
    f"@keyframes wipe{{from{{transform:translateY(0)}}}}"
    f".wipe{{transform:translateY({art_h + 4:.0f}px);animation:wipe {WIPE}s linear both}}"
)
p = window(W, H, "rishab@github: ~$ ./hello.sh --render ascii", css,
           label="Rishab Agarwal, AI Engineer and Full Stack Developer. A photo of Rishab standing on a "
                 "mountain trail with arms spread wide, drawn entirely in coloured ASCII characters.")
p.append('<g clip-path="url(#win)">')
p.append(art_svg)
if not STATIC:
    p.append(f'<g class="wipe rm"><rect x="0" y="{TITLEBAR_H + 0.5}" width="{W}" height="{art_h + 40:.0f}" fill="{BG}"/>'
             f'<rect x="0" y="{TITLEBAR_H}" width="{W}" height="2" fill="{ACCENT}" opacity=".9"/></g>')

# floating title pane over the tree line
PW, PPAD = 300, 22
px, py = W - 24 - PW, TITLEBAR_H + 24
step = (PW - 2 * PPAD) / max(word_cols(w) for w in LINES)
word_h = 7 * step
gap = step * 1.5
ph = PPAD + 2 * word_h + gap + 26 + 20 + PPAD - 6
t0 = WIPE * 0.45
p.append(f'<g{anim("in", t0)}><rect x="{px}" y="{py}" width="{PW}" height="{ph:.0f}" rx="10" fill="{BG}" fill-opacity=".9"/>'
         f'<rect x="{px + .5}" y="{py + .5}" width="{PW - 1}" height="{ph - 1:.0f}" rx="10" fill="none" stroke="{FRAME}"/></g>')
y = py + PPAD
for i, word in enumerate(LINES):
    x = px + PPAD + (PW - 2 * PPAD - word_cols(word) * step) / 2
    p.append(pixel_word(word, x, y, step, "url(#ink)" if i == 0 else TEXT, start=t0 + 0.25 + i * 0.3))
    y += word_h + gap
t1 = t0 + 1.5
y += 8
p.append(f'<text{anim("in", t1)} x="{px + PW / 2}" y="{y:.1f}" font-size="12" font-weight="700" fill="{TEXT}" '
         f'text-anchor="middle">{esc(ROLE)}</text>')
y += 20
tag_w = (len(TAGLINE) + 2) * 11 * 0.6
p.append(f'<g{anim("in", t1 + 0.15)}><text x="{px + PW / 2}" y="{y:.1f}" font-size="11" fill="{MUTED}" text-anchor="middle">'
         f'<tspan fill="{GREEN}">&gt;</tspan> {esc(TAGLINE)}</text>'
         f'<rect class="k" x="{px + PW / 2 + tag_w / 2 + 3:.1f}" y="{y - 9.5:.1f}" width="6" height="11.5" fill="{GREEN}"/></g>')

# status bar
p.append(f'<rect x="0" y="{status_y:.1f}" width="{W}" height="{STATUS_H + 2}" fill="{BG}"/>')
p.append(f'<line x1="0" y1="{status_y:.1f}" x2="{W}" y2="{status_y:.1f}" stroke="{FRAME}"/>')
sy = status_y + 20.5
p.append(f'<text x="20" y="{sy:.1f}" font-size="12" fill="{MUTED}">rishab@github:~$ <tspan fill="{TEXT}">whoami</tspan></text>')
glyphs = art["cols"] * art["rows"]
p.append(f'<text x="{W - 20}" y="{sy:.1f}" font-size="12" fill="{MUTED}" text-anchor="end">'
         f'<tspan fill="{ACCENT}">{glyphs:,}</tspan> glyphs · <tspan fill="{ACCENT}">{len(art["palette"])}</tspan> colours · '
         f'<tspan fill="{GREEN}">0</tspan> pixels</text>')
p.append("</g>")
write("hero.svg", close(p, W, H))
