#!/usr/bin/env python3
"""
Build assets/neofetch.svg: a neofetch card where the "distro logo" is my own
portrait in colour ASCII, and the system info is the story a stats widget
can't tell -- what I'm doing now, where I've been, what I build with.

Edit FIELDS and re-run. The portrait comes from data/ascii/portrait.json (see
photo_to_ascii.py). STATIC=1 freezes the animation.
"""
from term import (ACCENT, CHAR, EASE, FRAME, GOLD, GREEN, MUTED, PINK, PURPLE, RED, TEXT, TITLEBAR_H,
                  anim, ascii_art, close, esc, load_ascii, window, write)

W, PAD = 860, 24
FONT_SIZE, LINE_H = 12.5, 21
LABEL_CH = 10                       # value column starts this many characters in

USER_HOST = "rishab@github"
# (label, value, colour). Empty label = continuation line.
FIELDS = [
    ("Role", "AI Engineer & Full Stack Developer", TEXT),
    ("Now", "AI Engineer @ Array Education (2026 →)", TEXT),
    ("", "└ end-to-end AI Video Studio for career content", MUTED),
    ("Prev", "NAWKOUT · AI-powered CEO CRM, concept → prod", TEXT),
    ("", "AskGuru.ai · chatbot architecture + UI/UX", TEXT),
    ("Stack", "Next.js · TypeScript · Python · LangChain", TEXT),
    ("", "Claude API · Supabase · Postgres · MongoDB", TEXT),
    ("Building", "Gemini-Supermemory · MacClaw", TEXT),
    ("Focus", "agentic systems · AI products · web platforms", TEXT),
    ("Web", "rishabjs.xyz", GREEN),
    ("X", "@Yrishavjs", ACCENT),
    ("Call", "cal.com/rishab-agarwal/30min", ACCENT),
]
SWATCHES = [RED, "#ffbd2e", GREEN, ACCENT, PURPLE, PINK, TEXT, MUTED]

art = load_ascii("portrait")
art_svg, art_css, art_w, art_h = ascii_art(art, PAD, TITLEBAR_H + PAD, row_delay=0.028)
H = round(TITLEBAR_H + PAD + art_h + PAD)

char_w = FONT_SIZE * CHAR
info_x = PAD + art_w + 34
value_x = info_x + LABEL_CH * char_w
max_chars = int((W - PAD - value_x) / char_w)
for _, value, _ in FIELDS:
    assert len(value) <= max_chars, f"too long ({len(value)} > {max_chars}): {value!r}"

css = art_css + f"@keyframes line{{from{{opacity:0;transform:translateX(12px)}}}}.line{{animation:line .5s {EASE} both}}"
p = window(W, H, "rishab@github: ~$ neofetch", css,
           label="neofetch-style card. Left: an ASCII-art portrait of Rishab wearing a conical hat painted with a "
                 "red butterfly. Right: role, current work, previous work, stack, projects and links.")
p.append(art_svg)

n_lines = 2 + len(FIELDS) + 2
top = TITLEBAR_H + PAD + (art_h - n_lines * LINE_H) / 2 + FONT_SIZE
n = 0


def line(inner):
    global n
    p.append(f'<text{anim("line", 0.35 + n * 0.07)} x="{info_x:.1f}" y="{top + n * LINE_H:.1f}" '
             f'font-size="{FONT_SIZE}">{inner}</text>')
    n += 1


line(f'<tspan fill="{ACCENT}" font-weight="700">rishab</tspan><tspan fill="{MUTED}">@</tspan>'
     f'<tspan fill="{ACCENT}" font-weight="700">github</tspan>')
line(f'<tspan fill="{FRAME}">{"─" * len(USER_HOST)}</tspan>')
for label, value, colour in FIELDS:
    lab = f'<tspan fill="{GOLD}" font-weight="700">{esc(label)}</tspan>' if label else ""
    line(lab + f'<tspan x="{value_x:.1f}" fill="{colour}">{esc(value)}</tspan>')

n += 0.6
sy = top + n * LINE_H - FONT_SIZE + 2
p.append(f'<g{anim("line", 0.35 + n * 0.07)}>')
for i, colour in enumerate(SWATCHES):
    p.append(f'<rect x="{info_x + i * 26:.1f}" y="{sy:.1f}" width="26" height="14" fill="{colour}"/>')
p.append("</g>")
write("neofetch.svg", close(p, W, H))
