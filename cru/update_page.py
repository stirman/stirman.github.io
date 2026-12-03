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

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "data.json")
OUT_PATH = os.path.join(HERE, "index.html")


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
