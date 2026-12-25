#!/usr/bin/env python3
"""
Build assets/stack.svg: the toolbox as a directory listing -- one row per
folder, one chip per tool, each with its real brand mark. Chips pop in with a
short stagger.

Icons are the 24x24 paths from Simple Icons (CC0), vendored in data/icons.json
so nothing is fetched at view time. To add a tool, add its slug to
data/icons.json and list it in STACK below, then re-run.
"""
import json
import os

from term import CHAR, EASE, FRAME, GOLD, ROOT, TEXT, TITLEBAR_H, anim, close, esc, window, write

W, PAD = 860, 24
LABEL_W = 84
CHIP_H, CHIP_GAP, ROW_GAP, GROUP_GAP = 36, 10, 10, 14
FONT_SIZE, ICON = 13.5, 16

# (folder, [(icon slug, label)]). Label defaults to the icon's own title.
STACK = [
    ("lang/", ["typescript", "javascript", "python", "html5", "css"]),
    ("web/", ["nextdotjs", "react", "nodedotjs", "express"]),
    ("ai/", ["langchain", ("claude", "Claude API"), "mediapipe"]),
    ("data/", ["supabase", "prisma", "postgresql", "mongodb", "mysql", "neo4j"]),
    ("ship/", ["vercel", "git", "github", "postman", "prettier"]),
]

with open(os.path.join(ROOT, "data", "icons.json")) as f:
    ICONS = json.load(f)


def readable(hex_colour):
    """Brand colours that would vanish on the dark card fall back to the text colour."""
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return hex_colour if lum > 0.3 else TEXT


def chip_w(label):
    return 13 + ICON + 9 + len(label) * FONT_SIZE * CHAR + 14


# lay out: chips flow left to right and wrap inside each folder's row
rows, y, count = [], TITLEBAR_H + PAD, 0
for folder, items in STACK:
    x, first = PAD + LABEL_W, y
    for item in items:
        slug, label = item if isinstance(item, tuple) else (item, ICONS[item]["title"])
        w = chip_w(label)
        if x + w > W - PAD:
            x, y = PAD + LABEL_W, y + CHIP_H + ROW_GAP
        rows.append(("chip", x, y, w, slug, label, count))
        x += w + CHIP_GAP
        count += 1
    rows.append(("label", PAD, first, folder, len(items)))
    y += CHIP_H + GROUP_GAP
H = round(y - GROUP_GAP + PAD)

css = f"@keyframes pop{{from{{opacity:0;transform:translateY(8px)}}}}.pop{{animation:pop .45s {EASE} both}}"
p = window(W, H, "rishab@github: ~$ ls stack/", css,
           label="Tech stack. " + " ".join(
               f"{folder} " + ", ".join(i[1] if isinstance(i, tuple) else ICONS[i]["title"] for i in items) + "."
               for folder, items in STACK))
for row in rows:
    if row[0] == "label":
        _, x, y, folder, n = row
        p.append(f'<text x="{x}" y="{y + CHIP_H / 2 + 4.5}" font-size="14" font-weight="700" fill="{GOLD}">{esc(folder)}</text>')
        continue
    _, x, y, w, slug, label, i = row
    icon = ICONS[slug]
    s = ICON / 24
    p.append(
        f'<g{anim("pop", 0.15 + i * 0.045)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{CHIP_H}" rx="9" fill="#161b22" stroke="{FRAME}"/>'
        f'<path transform="translate({x + 13:.1f} {y + (CHIP_H - ICON) / 2}) scale({s:.4f})" fill="{readable(icon["hex"])}" d="{icon["path"]}"/>'
        f'<text x="{x + 13 + ICON + 9:.1f}" y="{y + CHIP_H / 2 + 4.7}" font-size="{FONT_SIZE}" fill="{TEXT}">{esc(label)}</text>'
        f"</g>")
write("stack.svg", close(p, W, H))
