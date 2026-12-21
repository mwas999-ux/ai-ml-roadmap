import sys, html

sys.path.insert(0, "week9/day6")
from engine import build_incidents, LEVEL_ORDER

DB = "data/siem_logs.db"
OUT = "week9/day6/incidents.html"

COLORS = {
    "CRITICAL": "#b3261e",
    "HIGH": "#c2570c",
    "MEDIUM": "#a07a00",
    "LOW": "#8a96a3",
}
DETECTORS = ["phishing", "malware", "anomaly", "ids"]  # roughly attack order
MAX_BAR = 0.8  # the highest trust weight, so a full bar = 40px

CSS = """
:root { --paper:#eceff1; --ink:#14202b; --muted:#5d6b78; --rule:#c9d1d8; --bar:#2b4a66; }
* { box-sizing: border-box; }
body { margin:0; background:var(--paper); color:var(--ink);
  font-family:"Segoe UI", system-ui, sans-serif; line-height:1.45; }
main { max-width:1000px; margin:0 auto; padding:40px 24px 56px; }
h1 { font-family:Bahnschrift, "Arial Narrow", sans-serif; font-weight:600;
  font-size:28px; margin:0 0 6px; }
.sub { color:var(--muted); margin:0; }
.summary { display:flex; gap:26px; flex-wrap:wrap; margin:20px 0 26px;
  font-family:Bahnschrift, "Arial Narrow", sans-serif; font-size:18px; }
.summary b { font-weight:600; margin-right:6px; }
.head, .row { display:grid; grid-template-columns:6px 170px 240px 64px 1fr;
  column-gap:18px; align-items:center; }
.head { color:var(--muted); font-size:13px; padding-bottom:8px;
  border-bottom:2px solid var(--ink); }
.row { padding:14px 0; border-bottom:1px solid var(--rule); }
.edge { align-self:stretch; background:var(--c); }
.level { font-family:Bahnschrift, "Arial Narrow", sans-serif; font-weight:600;
  font-size:17px; color:var(--c); }
.ip { font-variant-numeric:tabular-nums; }
.strip { display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; }
.head .strip span { text-align:center; font-size:12px; }
.cell { height:44px; display:flex; align-items:flex-end; justify-content:center;
  border-bottom:1px solid var(--rule); }
.bar { width:22px; background:var(--bar); }
.score { font-family:Bahnschrift, "Arial Narrow", sans-serif; font-size:20px;
  font-variant-numeric:tabular-nums; }
.story { font-size:14px; color:var(--muted); }
.flag { color:var(--ink); margin-top:2px; font-size:13px; }
.foot { margin-top:22px; color:var(--muted); font-size:13px; max-width:70ch; }
@media (max-width:760px) {
  .head { display:none; }
  .row { grid-template-columns:6px 1fr auto; row-gap:8px; }
  .edge { grid-row:1 / span 3; }
  .strip, .story { grid-column:2 / 4; }
}
"""

incidents = build_incidents(DB)

rows = []
for i in incidents:
    c = COLORS[i["level"]]
    cells = []
    for det in DETECTORS:
        if det in i["contrib"]:
            h = max(3, round(i["contrib"][det] / MAX_BAR * 40))
            tip = f"{det} adds {i['contrib'][det]:.2f}"
            cells.append(
                f'<div class="cell"><div class="bar" style="height:{h}px" title="{tip}"></div></div>'
            )
        else:
            cells.append('<div class="cell"></div>')
    story = ", ".join(f"{w:%H:%M} {d}" for w, d in i["path"])
    flag = '<div class="flag">One detector only</div>' if len(i["contrib"]) == 1 else ""
    rows.append(
        f'<div class="row" style="--c:{c}"><div class="edge"></div>'
        f'<div><div class="level">{i["level"].capitalize()}</div>'
        f'<div class="ip">{html.escape(i["ip"])}</div></div>'
        f'<div class="strip">{"".join(cells)}</div>'
        f'<div class="score">{i["score"]:.2f}</div>'
        f'<div class="story">{html.escape(story)}{flag}</div></div>'
    )

summary = "".join(
    f'<span><b>{sum(1 for i in incidents if i["level"] == lvl)}</b>{lvl.lower()}</span>'
    for lvl in LEVEL_ORDER
)
total_alerts = sum(i["alerts"] for i in incidents)

page = (
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    "<title>Mini SIEM - Incidents</title><style>" + CSS + "</style></head><body><main>"
    "<h1>Incidents</h1>"
    f'<p class="sub">{len(incidents)} incidents from {total_alerts} alerts. '
    "Simulated drill data, not real traffic. Levels near a cut line are soft.</p>"
    f'<div class="summary">{summary}</div>'
    '<div class="head"><span></span><span>Host</span>'
    '<div class="strip"><span>phishing</span><span>malware</span><span>anomaly</span><span>ids</span></div>'
    "<span>Score</span><span>Alerts in order</span></div>"
    + "".join(rows)
    + '<p class="foot">Each bar is what that detector adds to the score. Trust weights '
    "and level cut lines are judgment calls, not measured values.</p>"
    "</main></body></html>"
)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(page)

print("incidents:", len(incidents))
for lvl in LEVEL_ORDER:
    print(f"  {lvl:<9}{sum(1 for i in incidents if i['level'] == lvl)}")
print("written:", OUT)
