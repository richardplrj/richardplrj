"""Make a clean animated SVG: the year's green dots fill in, with streak numbers.

Usage: python3 gen.py contrib.json out_prefix
contrib.json = output of the GitHub GraphQL contributionCalendar query.
Writes <out_prefix>-dark.svg and <out_prefix>-light.svg
"""
import json, sys, datetime as dt

src, prefix = sys.argv[1], sys.argv[2]
data = json.load(open(src))["data"]
cal = (data.get("user") or data.get("viewer"))["contributionsCollection"]["contributionCalendar"]
weeks = [w["contributionDays"] for w in cal["weeks"]]
days = [d for w in weeks for d in w]
total = cal["totalContributions"]
active = sum(1 for d in days if d["contributionCount"] > 0)

# streaks
counts = [d["contributionCount"] for d in days]
longest = run = 0
for c in counts:
    run = run + 1 if c else 0
    longest = max(longest, run)
i = len(counts) - 1
if counts[i] == 0:  # today not done yet: don't break the streak
    i -= 1
current = 0
while i >= 0 and counts[i] > 0:
    current += 1
    i -= 1

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", text="#e6edf3", muted="#7d8590",
                 cells=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], accent="#39d353"),
    "light": dict(bg="#ffffff", border="#d0d7de", text="#1f2328", muted="#656d76",
                  cells=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"], accent="#216e39"),
}
CELL, GAP = 11, 3
STEP = CELL + GAP
FONT = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"


def month_labels(x0, y, t):
    out, last = [], None
    for wi, w in enumerate(weeks):
        m = dt.date.fromisoformat(w[0]["date"]).strftime("%b")
        if m != last and wi < len(weeks) - 2:
            out.append(f'<text x="{x0 + wi * STEP}" y="{y}" class="m">{m}</text>')
        last = m
    return "".join(out)


def grid(x0, y0, t):
    out = []
    for wi, w in enumerate(weeks):
        for d in w:
            wd = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sun=0
            lv = LEVEL[d["contributionLevel"]]
            delay = wi * 0.035 + wd * 0.01
            # empty base square, then the green one pops in on top
            out.append(f'<rect x="{x0 + wi * STEP}" y="{y0 + wd * STEP}" width="{CELL}" height="{CELL}" rx="2.5" fill="{t["cells"][0]}"/>')
            if lv:
                cx, cy = x0 + wi * STEP + CELL / 2, y0 + wd * STEP + CELL / 2
                out.append(f'<rect class="c" style="animation-delay:{delay:.2f}s;transform-origin:{cx}px {cy}px" '
                           f'x="{x0 + wi * STEP}" y="{y0 + wd * STEP}" width="{CELL}" height="{CELL}" rx="2.5" fill="{t["cells"][lv]}"/>')
    return "".join(out)


def stat(x, label, value, delay, t, big=26):
    return (f'<g class="s" style="animation-delay:{delay}s">'
            f'<text x="{x}" y="0" class="v" font-size="{big}">{value}</text>'
            f'<text x="{x}" y="20" class="l">{label}</text></g>')


def style(t):
    return f"""<style>
text{{font-family:{FONT}}}
.m{{fill:{t['muted']};font-size:10px}}
.t{{fill:{t['text']};font-size:14px;font-weight:600}}
.v{{fill:{t['text']};font-weight:600}}
.l{{fill:{t['muted']};font-size:11.5px}}
.c{{opacity:0;transform:scale(.2);animation:pop .45s cubic-bezier(.3,1.6,.6,1) forwards}}
.s{{opacity:0;animation:up .6s ease-out forwards}}
@keyframes pop{{to{{opacity:1;transform:scale(1)}}}}
@keyframes up{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
@media (prefers-reduced-motion:reduce){{.c,.s{{animation:none;opacity:1;transform:none}}}}
</style>"""


def full(theme):
    t = THEMES[theme]
    gx, gy = 24, 106
    W = gx * 2 + len(weeks) * STEP - GAP
    H = gy + 7 * STEP + 52
    end = len(weeks) * 0.035 + 0.3
    first = dt.date.fromisoformat(days[0]["date"]).strftime("%b %Y")
    last = dt.date.fromisoformat(days[-1]["date"]).strftime("%b %Y")
    stats = "".join([
        stat(0, "contributions this year", f"{total:,}", end, t),
        stat(190, "current streak", f"{current} days", end + .12, t),
        stat(340, "longest streak", f"{longest} days", end + .24, t),
        stat(490, "active days", f"{active}", end + .36, t),
    ])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{style(t)}
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
<g transform="translate({gx},44)">{stats}</g>
{month_labels(gx, gy - 8, t)}
{grid(gx, gy, t)}
<text x="{gx}" y="{H-18}" class="l">{first} – {last}</text>
<g transform="translate({W-gx-118},{H-27})"><text x="0" y="9" class="l">Less</text>
{''.join(f'<rect x="{30+i*14}" y="0" width="{CELL}" height="{CELL}" rx="2.5" fill="{c}"/>' for i,c in enumerate(t['cells']))}
<text x="102" y="9" class="l">More</text></g>
</svg>"""


def compact(theme):
    t = THEMES[theme]
    gx, gy = 0, 34
    W = len(weeks) * STEP - GAP
    H = gy + 7 * STEP
    end = len(weeks) * 0.035 + 0.2
    head = (f'<g class="s" style="animation-delay:{end}s"><text x="0" y="14" class="t">'
            f'<tspan fill="{t["accent"]}">●</tspan>  {current}-day streak  ·  {total:,} contributions  ·  longest {longest} days</text></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{style(t)}
{head}{grid(gx, gy, t)}</svg>"""


open(f"{prefix}-dark.svg", "w").write(full("dark"))
open(f"{prefix}-light.svg", "w").write(full("light"))
print(f"total={total} current={current} longest={longest} active={active}")
