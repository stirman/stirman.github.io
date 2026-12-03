#!/usr/bin/env python3
"""Render cru/index.html from cru/data.json.

Usage (from repo root):
    python3 cru/update_page.py

Deterministic, no external dependencies. The daily Canvas cron updates
data.json and re-runs this script, then commits and pushes.
"""
import html
import json
import os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "data.json")
OUT_PATH = os.path.join(HERE, "index.html")

COURSE_COLORS = {
    "Algebra 1": "#2563eb",
    "English 1": "#7c3aed",
    "Life Lab": "#16a34a",
    "Physics in the Universe 1": "#d97706",
    "Spanish 3": "#dc2626",
}
COURSE_SHORT = {
    "Algebra 1": "Algebra 1",
    "English 1": "English 1",
    "Life Lab": "Life Lab",
    "Physics in the Universe 1": "Physics",
    "Spanish 3": "Spanish 3",
}


def esc(s):
    return html.escape(str(s), quote=True)


def bar_class(percent):
    if percent >= 90:
        return "bar-good"
    if percent >= 80:
        return "bar-ok"
    if percent >= 70:
        return "bar-warn"
    return "bar-bad"


def chart_svg(data):
    """Inline SVG line chart: one line per course over the grading period.

    Points come from data['grade_history'] ({date, course, percent}).
    A course with a single point renders as a dot only, no line.
    """
    history = data.get("grade_history", [])
    if not history:
        return '<p class="none">No grade history yet.</p>'

    def parse(d):
        y, m, dd = (int(x) for x in d.split("-"))
        return date(y, m, dd)

    dates = [parse(h["date"]) for h in history]
    d0, d1 = min(dates), max(dates)
    span = max((d1 - d0).days, 1)

    # Plot geometry (viewBox 640x320).
    W, H = 640, 320
    ML, MR, MT, MB = 38, 10, 12, 30
    PW, PH = W - ML - MR, H - MT - MB
    Y_MIN, Y_MAX = 60.0, 100.0

    def x(d):
        return ML + (parse(d) - d0).days / span * PW

    def y(pct):
        return MT + (Y_MAX - pct) / (Y_MAX - Y_MIN) * PH

    # Gridlines + y labels.
    grid = ""
    for v in (60, 70, 80, 90, 100):
        gy = y(v)
        grid += (f'<line x1="{ML}" y1="{gy:.1f}" x2="{W - MR}" y2="{gy:.1f}" '
                 f'class="grid"/><text x="{ML - 6}" y="{gy + 4:.1f}" '
                 f'class="axis" text-anchor="end">{v}%</text>')

    # X ticks: first, last, and three evenly spaced dates.
    tick_dates = sorted({d0, d1,
                         d0.fromordinal(d0.toordinal() + span // 4),
                         d0.fromordinal(d0.toordinal() + span // 2),
                         d0.fromordinal(d0.toordinal() + 3 * span // 4)})
    ticks = ""
    for td in tick_dates:
        tx = ML + (td - d0).days / span * PW
        label = td.strftime("%b ") + str(td.day)
        ticks += (f'<text x="{tx:.1f}" y="{H - 8}" class="axis" '
                  f'text-anchor="middle">{label}</text>')

    # One series per course, in grade-list order.
    by_course = {}
    for h in history:
        by_course.setdefault(h["course"], []).append(h)
    order = [g["course"] for g in data["grades"]]
    order += [c for c in by_course if c not in order]

    series = ""
    legend = ""
    for course in order:
        pts = sorted(by_course.get(course, []), key=lambda h: h["date"])
        if not pts:
            continue
        color = COURSE_COLORS.get(course, "#6b7280")
        if len(pts) == 1:
            cx, cy = x(pts[0]["date"]), y(pts[0]["percent"])
            series += (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.5" fill="{color}">'
                       f'<title>{esc(course)}: {pts[0]["percent"]:g}% on {pts[0]["date"]}</title></circle>')
        else:
            path = " ".join(
                f"{'M' if i == 0 else 'L'}{x(p['date']):.1f},{y(p['percent']):.1f}"
                for i, p in enumerate(pts))
            series += (f'<path d="{path}" fill="none" stroke="{color}" '
                       f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
            for p in pts:
                series += (f'<circle cx="{x(p["date"]):.1f}" cy="{y(p["percent"]):.1f}" r="2.5" '
                           f'fill="{color}"><title>{esc(course)}: {p["percent"]:g}% on {p["date"]}</title></circle>')
        legend += (f'<span class="legend-item"><span class="legend-dot" '
                   f'style="background:{color}"></span>{esc(COURSE_SHORT.get(course, course))}</span>')

    return (f'<div class="chart-wrap"><svg viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Grade trends by course">'
            f'{grid}{ticks}{series}</svg>'
            f'<div class="legend">{legend}</div>'
            f'<p class="chart-note">One point per school-day check. A course with a '
            f'single reading shows as a dot.</p></div>')


def render(data):
    grades_html = ""
    for g in data["grades"]:
        pct = g["percent"]
        grades_html += f"""
      <li class="grade">
        <div class="grade-top">
          <span class="grade-course">{esc(g["course"])}</span>
          <span class="grade-value">{esc(g['letter'])} &middot; {pct:g}%</span>
        </div>
        <div class="bar"><span class="{bar_class(pct)}" style="width:{pct:g}%"></span></div>
        <div class="grade-source">via {esc(g['source'])}</div>
      </li>"""

    missing_html = ""
    for m in data["missing"]:
        missing_html += f"""
      <li>
        <span class="item-course">{esc(m['course'])}</span>
        <span class="item-name">{esc(m['name'])}</span>
        <span class="item-due">due {esc(m['due'])}</span>
      </li>"""
    if not data["missing"]:
        missing_html = '\n      <li class="none">Nothing missing. 🎉</li>'

    due_html = ""
    for d in data["due_soon"]:
        pts = f" &middot; {d['points']} pts" if d.get("points") else ""
        due_html += f"""
      <li>
        <span class="item-course">{esc(d['course'])}</span>
        <span class="item-name">{esc(d['name'])}</span>
        <span class="item-due">due {esc(d['due'])}{pts}</span>
      </li>"""
    if not data["due_soon"]:
        due_html = '\n      <li class="none">Nothing due this week.</li>'

    recent_html = ""
    for r in data["recently_graded"]:
        recent_html += f"""
      <li>
        <span class="item-course">{esc(r['course'])}</span>
        <span class="item-name">{esc(r['name'])}</span>
        <span class="item-due">{esc(r['score'])}</span>
      </li>"""
    if not data["recently_graded"]:
        recent_html = '\n      <li class="none">No newly graded work.</li>'

    chart_html = chart_svg(data)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Cru's school dashboard — grades, missing assignments, and what's due soon. Updated daily from Canvas and ParentVUE.">
<title>Cru &mdash; School</title>
<style>
  :root {{
    --bg: #fafafa;
    --surface: #ffffff;
    --text: #1a1a1a;
    --muted: #6b7280;
    --border: #e5e7eb;
    --green: #16a34a;
    --amber: #d97706;
    --red: #dc2626;
    --blue: #2563eb;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }}
  main {{ max-width: 680px; margin: 0 auto; padding: 32px 20px 48px; }}
  header {{ margin-bottom: 28px; }}
  .eyebrow {{
    font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
    color: var(--muted); margin: 0 0 6px;
  }}
  h1 {{ font-size: 32px; line-height: 1.15; margin: 0 0 6px; letter-spacing: -0.02em; }}
  .updated {{ color: var(--muted); font-size: 14px; margin: 0; }}
  section {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px 20px 8px;
    margin-bottom: 16px;
  }}
  section h2 {{ font-size: 15px; margin: 0 0 14px; letter-spacing: -0.01em; }}
  section h2 .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 8px; }}
  .dot-red {{ background: var(--red); }}
  .dot-amber {{ background: var(--amber); }}
  .dot-green {{ background: var(--green); }}
  .dot-blue {{ background: var(--blue); }}
  ul {{ list-style: none; margin: 0; padding: 0; }}
  li {{ padding: 12px 0; border-top: 1px solid var(--border); }}
  li:first-child {{ border-top: none; }}
  .grade-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }}
  .grade-course {{ font-weight: 600; }}
  .grade-value {{ font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .bar {{
    height: 6px; background: #eef0f2; border-radius: 999px;
    margin: 8px 0 6px; overflow: hidden;
  }}
  .bar span {{ display: block; height: 100%; border-radius: 999px; }}
  .bar-good {{ background: var(--green); }}
  .bar-ok {{ background: var(--blue); }}
  .bar-warn {{ background: var(--amber); }}
  .bar-bad {{ background: var(--red); }}
  .grade-source {{ font-size: 12px; color: var(--muted); }}
  .item-course {{ display: block; font-weight: 600; font-size: 14px; }}
  .item-name {{ display: block; }}
  .item-due {{ display: block; font-size: 13px; color: var(--muted); }}
  .none {{ color: var(--muted); }}
  .chart-wrap svg {{ width: 100%; height: auto; display: block; }}
  .grid {{ stroke: #eef0f2; stroke-width: 1; }}
  .axis {{ font-size: 11px; fill: var(--muted); font-family: inherit; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; margin-top: 10px; }}
  .legend-item {{ font-size: 13px; display: inline-flex; align-items: center; gap: 6px; }}
  .legend-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; }}
  .chart-note {{ font-size: 12px; color: var(--muted); margin: 10px 0 8px; }}
  footer {{ color: var(--muted); font-size: 13px; text-align: center; margin-top: 24px; }}
</style>
</head>
<body>
<main>
  <header>
    <p class="eyebrow">{esc(data['school'])} &middot; {esc(data['term'])}</p>
    <h1>Cru &mdash; School</h1>
    <p class="updated">Last updated {esc(data['last_updated_display'])}</p>
  </header>

  <section aria-labelledby="grades-h">
    <h2 id="grades-h"><span class="dot dot-green"></span>Grades</h2>
    <ul>{grades_html}
    </ul>
  </section>

  <section aria-labelledby="trends-h">
    <h2 id="trends-h"><span class="dot dot-blue"></span>Grade trends &mdash; S1 2026/27</h2>
    {chart_html}
  </section>

  <section aria-labelledby="missing-h">
    <h2 id="missing-h"><span class="dot dot-red"></span>Missing</h2>
    <ul>{missing_html}
    </ul>
  </section>

  <section aria-labelledby="due-h">
    <h2 id="due-h"><span class="dot dot-amber"></span>Due soon</h2>
    <ul>{due_html}
    </ul>
  </section>

  <section aria-labelledby="recent-h">
    <h2 id="recent-h"><span class="dot dot-blue"></span>Recently graded</h2>
    <ul>{recent_html}
    </ul>
  </section>

  <footer>Updated daily from Canvas + ParentVUE &middot; {esc(data['school'])}, {esc(data['term'])}</footer>
</main>
</body>
</html>
"""


def main():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(render(data))
    print(f"Wrote {OUT_PATH} from {DATA_PATH}")


if __name__ == "__main__":
    main()
