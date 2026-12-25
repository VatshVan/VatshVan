"""Draws the punched-tape graphics for the profile README.

  python tape/tape.py static assets   name tape and button (run by hand)
  python tape/tape.py activity dist   contribution tape (run daily by GitHub Actions)

Holes are real holes in the shape, so one file suits light and dark themes.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

USER = "VatshVan"
FIRST_YEAR = 2024
TAPE, INK = "#FFC933", "#1B2338"

FONT = json.loads((pathlib.Path(__file__).parent / "glyphs.json").read_text())
ADVANCE = FONT["advance"] / 100


def text(s, x, y, size, anchor="start", cls=""):
    """Text as outlines: README images cannot load fonts."""
    x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * len(s) * ADVANCE * size
    k = size / 100
    out = "".join(
        f'<path transform="translate({x + i * ADVANCE * size:.1f} {y:.1f}) scale({k:g})" d="{FONT["glyphs"][c]}"/>'
        for i, c in enumerate(s) if c != " "
    )
    return f'<g fill="{INK}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{out}</g>'


def svg(w, h, title, shape, holes, printed, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>{css}</style>"
        f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
        f'<rect width="{w}" height="{h}" fill="#fff"/>{holes}</mask>'
        f'<path d="{shape}" fill="{TAPE}" mask="url(#m)"/>{printed}</svg>\n'
    )


def hole(x, y, r):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:g}"/>'


# ---------------------------------------------------------------- name tape

def name_tape(name="Vatsh Van"):
    w, h, dx, dy, x0 = 1280, 484, 106, 33, 220
    top = 170
    rows = [7, 6, 5, 4, 3, None, 2, 1, 0]  # None is the feed track
    holes, printed = "", ""
    for i in range(-1, 14):  # feed holes run the whole length
        holes += hole(x0 + i * dx, top + 5 * dy, 5.5)
    for i, ch in enumerate(name):
        x = x0 + i * dx
        bits = "".join(
            hole(x, top + r * dy, 13)
            for r, bit in enumerate(rows) if bit is not None and ord(ch) >> bit & 1
        )
        holes += f'<g class="p" style="animation-delay:{0.3 + i * 0.13:.2f}s">{bits}</g>'
        if ch != " ":
            glyph = text(ch, x, 124, 144, "middle", "p")
            printed += glyph.replace('class="p"', f'class="p" style="animation-delay:{0.3 + i * 0.13:.2f}s"')
    shape = f"M0 {h / 2}L74 0H{w}V{h}H74Z"
    css = (
        "@keyframes p{from{opacity:0}to{opacity:1}}"
        ".p{animation:p .01s linear both}"
        "@media (prefers-reduced-motion:reduce){.p{animation:none}}"
    )
    return svg(w, h, f"{name}, punched into paper tape as ASCII", shape, holes, printed, css)


def button(label="Browse my code"):
    w, h, size = 300, 56, 25
    shape = f"M0 {h / 2}L16 0H{w}V{h}H16Z"
    return svg(w, h, label, shape, hole(30, h / 2, 5), text(label, 50, 36, size))


# -------------------------------------------------------- contribution tape

def fetch(start, end):
    url = f"https://github.com/users/{USER}/contributions?from={start}&to={end}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    counts = {}
    for cell, tip in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', page):
        counts[cell] = 0 if tip == "No" else int(tip.replace(",", ""))
    days = {}
    for td in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", page):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', td))
        if "data-date" in a:
            days[dt.date.fromisoformat(a["data-date"])] = (counts[a["id"]], int(a["data-level"]))
    if not days:
        sys.exit("GitHub returned no contribution days; keeping the old image")
    return days


def history():
    today = dt.date.today()
    days = {}
    for y in range(FIRST_YEAR, today.year + 1):
        days |= fetch(f"{y}-01-01", f"{y}-12-31")
    return {d: v for d, v in sorted(days.items()) if d <= today}


def streaks(days):
    longest = run = 0
    for n, _ in days.values():
        run = run + 1 if n else 0
        longest = max(longest, run)
    recent = [n for n, _ in days.values()]
    if recent and recent[-1] == 0:  # today is not over yet
        recent.pop()
    current = 0
    while recent and recent.pop():
        current += 1
    return current, longest


def activity_tape(days, weeks, w, pitch, size, stacked):
    last = max(days)
    first = last - dt.timedelta(days=(last.weekday() + 1) % 7 + 7 * (weeks - 1))  # a Sunday
    total = sum(n for n, _ in days.values())
    current, longest = streaks(days)
    plural = lambda n: f"{n} day" if n == 1 else f"{n} days"
    facts = [
        f"{total:,} contributions since {min(days).year}",
        f"Current streak: {plural(current)}",
        f"Longest: {plural(longest)}",
    ]

    pad = (w - (weeks - 1) * pitch) / 2
    printed = ""
    if stacked:
        for i, f in enumerate(facts):
            printed += text(f, pad - 6, 50 + i * size * 1.45, size)
        y = 50 + 2 * size * 1.45
    else:
        printed += text(facts[0], pad - 6, 56, size)
        gap = (len(facts[0]) - len(facts[2])) * size * ADVANCE / 2  # centre between its neighbours
        printed += text(facts[1], w / 2 + gap, 56, size, "middle")
        printed += text(facts[2], w - pad + 6, 56, size, "end")
        y = 56
    small = size * 0.8
    month_y = y + small * 2.1
    top = month_y + pitch * 1.1
    h = round(top + 6 * pitch + pitch * 1.5)

    holes, marks, seen_x = "", "", -999
    for d, (n, level) in days.items():
        if d < first:
            continue
        col, row = divmod((d - first).days, 7)
        x, cy = pad + col * pitch, top + row * pitch
        if n:
            holes += hole(x, cy, round(pitch * (0.2 + 0.065 * level), 2))
        else:
            marks += f'<circle cx="{x:.1f}" cy="{cy:.1f}" r="{pitch * 0.07:.2f}"/>'
        if d.day == 1 and x - seen_x > small * ADVANCE * 4 and x + small * ADVANCE * 3 < w:
            printed += text(d.strftime("%b"), x - pitch * 0.3, month_y, small)
            seen_x = x
    printed += f'<g fill="{INK}" opacity=".45">{marks}</g>'
    title = f"GitHub contributions by day. {'. '.join(facts)}."
    return svg(w, h, title, f"M0 0H{w}V{h}H0Z", holes, printed)


if __name__ == "__main__":
    mode, out = sys.argv[1], pathlib.Path(sys.argv[2])
    if mode == "static":
        files = {"name.svg": name_tape(), "button.svg": button()}
    else:
        d = history()
        files = {
            "activity.svg": activity_tape(d, 53, 1280, 23, 27, False),
            "activity-mobile.svg": activity_tape(d, 26, 640, 23, 31, True),
        }
    out.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (out / name).write_text(body, encoding="utf-8")
        print(name, len(body), "bytes")
