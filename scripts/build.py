#!/usr/bin/env python3
"""
Build every image in the README, in a light and a dark version, into assets/.

    python scripts/build.py              # everything
    python scripts/build.py activity     # just one section (the daily workflow does this)

Sections, top to bottom: header, links, plate, work, profile, stack, activity.
All the copy lives in the block below; change it and re-run. The two portraits
come from data/ascii/ (see photo_to_ascii.py) and the activity figures from
data/contributions.json (see fetch_contributions.py).
"""
import datetime
import json
import os
import sys

from kit import COL, EASE, ROOT, THEMES, W, Doc, characters, load_grid, measure

# ------------------------------------------------------------------- content

NAME = "Rishab Agarwal"
ROLE = "AI Engineer & Full Stack Developer"

# (file stem, label, solid?)  The README wraps each one in its link.
LINKS = [
    ("link-site", "rishabjs.xyz", True),
    ("link-x", "@Yrishavjs", False),
    ("link-call", "Book a call", False),
]

# What I am building right now: (heading, note on the right, [(product, what it is, status)])
WORK = ("Now at Array Education", "AI Engineer, since 2026", [
    ("Video Studio", "End-to-end AI video studio for career content", ""),
    ("Lesson Studio", "Agentic AI video generator and editor", ""),
    ("CareerSims 3D", "3D career simulation games", "In development"),
])

# (label, [(title, detail, meta)])
PROFILE = [
    ("Previously", [("NAWKOUT", "AI-powered CEO CRM, from concept to production", ""),
                    ("AskGuru.ai", "Chatbot architecture and UI/UX", "")]),
    ("Open source", [("Gemini-Supermemory, MacClaw", "", "")]),
    ("Focus", [("Agentic systems, AI products, web platforms", "", "")]),
]

STACK = [
    ("Languages", ["TypeScript", "JavaScript", "Python", "HTML", "CSS"]),
    ("Web", ["Next.js", "React", "Node.js", "Express"]),
    ("AI", ["LangChain", "Claude API", "MediaPipe"]),
    ("Data", ["Supabase", "Prisma", "PostgreSQL", "MongoDB", "MySQL", "Neo4j"]),
    ("Tooling", ["Vercel", "Git", "GitHub", "Postman", "Prettier"]),
]

# -------------------------------------------------------------------- helpers

RISE = f"@keyframes rise{{from{{opacity:0;transform:translateY(8px)}}}}.rise{{animation:rise .7s {EASE} both}}"


def rise(doc, start, delay=0.0):
    """Wrap everything added since `start` in a group that eases up into place."""
    inner = "".join(doc.body[start:])
    del doc.body[start:]
    doc.add(f'<g class="rise" style="animation-delay:{delay:.2f}s">{inner}</g>')
    if RISE not in doc.css:
        doc.css.append(RISE)


def day(iso, year=True):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d:%b} {d.day}" + (f", {d.year}" if year else "")


# ------------------------------------------------------------------- sections

def header(theme):
    doc = Doc(W, 116, theme, f"{NAME}. {ROLE}.")
    doc.text(NAME, -3, 56, 60, "semibold", tracking=-0.045)
    n = len(doc.body)
    doc.text(ROLE, 0, 98, 21, "sans", "sub", tracking=-0.01)
    rise(doc, n, 0.08)
    rise(doc, 0)
    return {"header": doc}


def links(theme):
    out = {}
    for stem, label, solid in LINKS:
        size, pad, gap, h = 14, 14, 7, 36
        tw = measure(label, size, "medium", -0.005)
        aw = measure("↗", size, "sans")
        w = round(pad + tw + gap + aw + pad)
        doc = Doc(w, h, theme, label)
        t = doc.t
        if solid:
            doc.add(f'<rect width="{w}" height="{h}" rx="6" fill="{t["ink"]}"/>')
        else:
            doc.add(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="5.5" stroke="{t["rule"]}" '
                    f'stroke-opacity="{t["rule_op"] * 1.6:.2f}"/>')
        doc.text(label, pad, 23, size, "medium", "paper" if solid else "ink", tracking=-0.005)
        doc.text("↗", pad + tw + gap, 23, size, "sans", "paper" if solid else "sub")
        out[stem] = doc
    return out


def plate(theme):
    grid = load_grid("plate")
    doc = Doc(W, 10, theme, "A photograph of Rishab standing on a mountain trail with both arms spread wide, "
                            "mountains behind, printed entirely in text characters.")
    doc.h = round(characters(doc, grid, 0, 0, W, resolve=1.1) + 4)
    return {"plate": doc}


def work(theme):
    heading, note, rows = WORK
    doc = Doc(W, 10, theme, f"{heading} ({note}). " + " ".join(
        f"{name}: {what}{', ' + status.lower() if status else ''}." for name, what, status in rows))
    doc.rule(0)
    doc.label_(heading, 0, 35)
    doc.label_(note, W, 35, "end")
    y, row_h = 58, 54
    for i, (name, what, status) in enumerate(rows):
        n = len(doc.body)
        doc.rule(y)
        base = y + row_h / 2 + 5.5
        doc.text(name, 0, base, 16, "medium", tracking=-0.01)
        doc.text(what, 2 * COL, base, 15, "sans", "sub", tracking=-0.005)     # starts on the third column
        if status:
            doc.label_(status, W, base - 1, "end")
        rise(doc, n, 0.06 * i)
        y += row_h
    doc.h = y + 2
    return {"work": doc}


def profile(theme):
    grid = load_grid("portrait")
    left_w, pad = 3 * COL - 28, 22          # rows live in the first three columns
    spoken = ". ".join(f"{label}: " + "; ".join(f"{t}{', ' + d if d else ''}" for t, d, _ in rows)
                       for label, rows in PROFILE)
    doc = Doc(W, 10, theme, spoken + ". Beside it, a portrait of Rishab in a conical hat painted with a red "
                                     "butterfly, printed in text characters.")
    doc.rule(0)
    y = 0
    for i, (label, rows) in enumerate(PROFILE):
        if i:
            doc.rule(y, 0, left_w)
        n = len(doc.body)
        doc.label_(label, 0, y + pad + 13)
        y += pad
        for j, (title, detail, meta) in enumerate(rows):
            y += 16 if j else 0
            doc.text(title, COL - 40, y + 14, 15, "medium", tracking=-0.008)
            if meta:
                doc.label_(meta, left_w, y + 13, "end")
            y += 14
            if detail:
                doc.text(detail, COL - 40, y + 23, 14.5, "sans", "sub", tracking=-0.004)
                y += 23
        y += pad
        rise(doc, n, 0.05 * i)
    left_h = y

    # the portrait hangs in the last two columns
    pw = 2 * COL - 44
    px = W - pw
    ph = characters(doc, grid, px, pad, pw, resolve=0.9)
    doc.h = round(max(left_h, pad + ph + 12))
    return {"profile": doc}


def stack(theme):
    doc = Doc(W, 10, theme, "Stack. " + " ".join(f"{g}: {', '.join(items)}." for g, items in STACK))
    doc.rule(0)
    depth = max(len(items) for _, items in STACK)
    for i, (group, items) in enumerate(STACK):
        n = len(doc.body)
        x = i * COL
        doc.label_(group, x, 35)
        for j, item in enumerate(items):
            doc.text(item, x, 68 + j * 27, 15, "sans", tracking=-0.008)
        rise(doc, n, 0.05 * i)
    doc.h = 68 + (depth - 1) * 27 + 22
    return {"stack": doc}


def activity(theme):
    with open(os.path.join(ROOT, "data", "contributions.json")) as f:
        data = json.load(f)
    days = data["days"]
    t = THEMES[theme]
    total, active = data["total_contributions"], data["active_days"]
    cur, longest, best = data["current_streak"]["length"], data["longest_streak"]["length"], data["best_day"]
    doc = Doc(W, 10, theme,
              f'GitHub activity over the last 12 months: {total:,} contributions '
              f'on {active} active days. Current streak {cur} days, longest {longest} days, best day {best["count"]} '
              f'contributions on {day(best["date"])}. Below, a calendar of daily contributions.')
    doc.rule(0)
    doc.label_("Activity", 0, 35)
    doc.label_("Last 12 months", W, 35, "end")

    # headline figures, on the same five columns as the stack
    tiles = [(f"{total:,}", "", "Contributions"), (str(active), "", "Active days"),
             (str(cur), "days", "Current streak"), (str(longest), "days", "Longest streak"),
             (str(best["count"]), "", f'Best day, {day(best["date"], year=False)}')]
    for i, (value, unit, caption) in enumerate(tiles):
        n = len(doc.body)
        x = i * COL
        vw = doc.text(value, x - 1, 100, 34, "semibold", tracking=-0.035, features={"tnum": True})
        if unit:
            doc.text(unit, x + vw + 5, 100, 14.5, "sans", "sub")
        doc.text(caption, x, 124, 13.5, "sans", "sub", tracking=-0.003)
        rise(doc, n, 0.05 * i)

    # calendar: one column per week, Sunday at the top
    weeks, week = [], [None] * ((datetime.date.fromisoformat(days[0]["date"]).weekday() + 1) % 7)
    for d in days:
        week.append(d)
        if len(week) == 7:
            weeks.append(week)
            week = []
    if week:
        weeks.append(week + [None] * (7 - len(week)))
    left, top, gap = 34, 186, 3
    step = (W - left + gap) / len(weeks)
    cell = step - gap
    # One hue, six steps of the ink. Step 0 is "nothing that day", kept faint
    # so the grid still reads as a calendar.
    steps = (0.07, 0.26, 0.44, 0.62, 0.8, 1.0)

    def level(count):
        return next((i for i, ceiling in enumerate((0, 5, 15, 30, 50)) if count <= ceiling), 5)

    seen, cells = set(), [[] for _ in steps]
    for ci, wk in enumerate(weeks):
        first = next(d for d in wk if d)
        date = datetime.date.fromisoformat(first["date"])
        if (date.year, date.month) not in seen and date.day <= 7:
            seen.add((date.year, date.month))
            doc.label_(f"{date:%b}", left + ci * step, top - 12, size=10)
        for ri, d in enumerate(wk):
            if d:
                cells[level(d["count"])].append(f'M{left + ci * step:.2f} {top + ri * step:.2f}h{cell:.2f}v{cell:.2f}h-{cell:.2f}z')
    for op, paths in zip(steps, cells):
        if paths:
            doc.add(f'<path fill="{t["ink"]}" fill-opacity="{op}" d="{"".join(paths)}"/>')
    for ri, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        doc.label_(name, 0, top + ri * step + cell * 0.5 + 3.5, size=10)

    base = top + 7 * step + 22
    lx = W - measure("MORE", 10, "mono", 0.04) - 8 - len(steps) * (cell + gap)
    doc.label_("Less", lx - 8, base, "end", size=10)
    for i, op in enumerate(steps):
        doc.add(f'<rect x="{lx + i * (cell + gap):.2f}" y="{base - cell + 1.5:.2f}" width="{cell:.2f}" height="{cell:.2f}" '
                f'fill="{t["ink"]}" fill-opacity="{op}"/>')
    doc.label_("More", W, base, "end", size=10)
    doc.h = round(base + 14)
    return {"activity": doc}


SECTIONS = {"header": header, "links": links, "plate": plate, "work": work, "profile": profile, "stack": stack,
            "activity": activity}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(SECTIONS)
    for name in wanted:
        if name not in SECTIONS:
            sys.exit(f"unknown section {name!r}; choose from {', '.join(SECTIONS)}")
        for theme in THEMES:
            for stem, doc in SECTIONS[name](theme).items():
                size = doc.save(f"{stem}-{theme}.svg")
                print(f"assets/{stem}-{theme}.svg  {doc.w}x{doc.h}  {size:,} bytes")
