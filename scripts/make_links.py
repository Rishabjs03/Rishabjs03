#!/usr/bin/env python3
"""
Build assets/link-*.svg: one button per place to find me. Each is its own file
because a README can only make a whole image clickable, not a region of one.

Edit LINKS and re-run; the README wraps each image in its <a href>.
"""
import json
import os

from term import ACCENT, BG, BG2, EASE, FONT, FRAME, GREEN, MUTED, REDUCED, ROOT, STATIC, TEXT, esc, write

W, H = 268, 60

with open(os.path.join(ROOT, "data", "icons.json")) as f:
    ICONS = json.load(f)

GLOBE = (f'<g fill="none" stroke="{TEXT}" stroke-width="1.6"><circle cx="12" cy="12" r="9.2"/>'
         '<ellipse cx="12" cy="12" rx="4.1" ry="9.2"/><path d="M3.2 9h17.6M3.2 15h17.6"/></g>')

CALENDAR = (f'<g fill="none" stroke="{TEXT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 2.8v4M16 2.8v4"/></g>'
            f'<circle cx="8.2" cy="14.8" r="1.3" fill="{TEXT}"/>')

# (file, icon, label, value, accent)
LINKS = [
    ("link-portfolio.svg", GLOBE, "portfolio", "rishabjs.xyz", GREEN),
    ("link-x.svg", f'<path fill="{TEXT}" d="{ICONS["x"]["path"]}"/>', "x / twitter", "@Yrishavjs", ACCENT),
    ("link-call.svg", CALENDAR, "book a call", "30 min on cal.com", "#f2cc60"),
]

for n, (name, icon, label, value, accent) in enumerate(LINKS):
    css = "" if STATIC else (
        f"@keyframes in{{from{{opacity:0;transform:translateY(6px)}}}}.in{{animation:in .5s {EASE} {n * 0.12:.2f}s both}}"
        f"@keyframes nudge{{0%,70%,100%{{transform:none}}85%{{transform:translate(2px,-2px)}}}}"
        f".go{{animation:nudge 3.2s {EASE} {1 + n * 0.4:.1f}s infinite}}" + REDUCED)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" '
        f'role="img" aria-label="{esc(label)}: {esc(value)}"><style>{css}</style>'
        f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG2}"/>'
        f'<stop offset="1" stop-color="{BG}"/></linearGradient></defs>'
        f'<g class="in"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="url(#bg)" stroke="{FRAME}"/>'
        f'<rect x="1" y="16" width="3" height="{H - 32}" rx="1.5" fill="{accent}"/>'
        f'<g transform="translate(20 {H / 2 - 11}) scale(.9167)">{icon}</g>'
        f'<text x="56" y="25" font-size="10.5" fill="{MUTED}" letter-spacing=".6">{esc(label.upper())}</text>'
        f'<text x="56" y="43" font-size="13.5" font-weight="700" fill="{TEXT}">{esc(value)}</text>'
        f'<g class="go"><path d="M{W - 34} {H / 2 + 5}l10-10m-7.5 0h7.5v7.5" fill="none" stroke="{accent}" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g></g></svg>')
    write(name, svg)
