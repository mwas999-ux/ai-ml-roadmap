"""Week 14 Day 6: a one-page news sentiment dashboard, built from Day 5's results."""

import html
import runpy

# Run Day 5 and reuse its results, so the filter and scoring live in one place
d = runpy.run_path("week14/day5/day5.py")
used, score, view, now, cutoff = (
    d["used"],
    float(d["score"]),
    d["view"],
    d["now"],
    d["CUTOFF"],
)
OUT = "data/sentiment.html"


def x(value):
    """Place a value from -1..+1 on the scale, as a percentage."""
    return (value + 1) * 50


def colour(value):
    return "up" if value > cutoff else "down" if value < -cutoff else "flat"


dots, rows, stacked = [], [], {}
if len(used):
    for r in used.sort_values("eurusd").itertuples():
        slot = round(x(r.eurusd) / 3)  # dots that would overlap are stacked
        level = stacked.get(slot, 0)
        stacked[slot] = level + 1
        title = html.escape(r.title)
        dots.append(
            f'<i class="{colour(r.eurusd)}" title="{title}" '
            f'style="left:{x(r.eurusd):.1f}%;bottom:{8 + level * 16}px"></i>'
        )
        rows.append(
            f'<tr><td class="num {colour(r.eurusd)}">{r.eurusd:+.2f}</td>'
            f'<td>{title}</td><td class="src">{html.escape(r.source)}<br>'
            f'{r.published_utc[5:16].replace("T", " ")}</td></tr>'
        )

headline = {
    "UP": "The news leans up for EUR/USD",
    "DOWN": "The news leans down for EUR/USD",
    "NONE": "The news gives no clear lean for EUR/USD",
}[view]
height = 30 + 16 * max(stacked.values(), default=1)
table = (
    f'<table><tr><th>Score</th><th>Headline</th><th>Source, UTC</th></tr>{"".join(rows)}</table>'
    if rows
    else "<p>No euro or dollar headlines in this window. Run day2.py, then try again.</p>"
)

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EUR/USD news sentiment</title>
<style>
body {{ margin:0; background:#fbfcfd; color:#1b2430; font:15px/1.5 "Segoe UI",sans-serif; }}
main {{ max-width:760px; margin:0 auto; padding:40px 20px; }}
h1 {{ font:400 30px/1.2 Georgia,serif; margin:0 0 6px; }}
p {{ color:#5b6675; margin:0 0 8px; }}
.scale {{ position:relative; height:{height}px; margin:36px 8px 0; border-bottom:2px solid #1b2430; }}
.zone {{ position:absolute; bottom:0; top:0; background:#eef1f5;
         left:{x(-cutoff)}%; width:{x(cutoff) - x(-cutoff)}%; }}
.scale i {{ position:absolute; width:12px; height:12px; margin-left:-6px; border-radius:50%; }}
.mean {{ position:absolute; bottom:-10px; top:-10px; width:3px; margin-left:-1px;
         background:#1b2430; left:{x(score):.1f}%; }}
.ends {{ display:flex; justify-content:space-between; margin:8px 0 36px; color:#5b6675; }}
i.up {{ background:#1f6f5c; }} i.down {{ background:#9a3b2e; }} i.flat {{ background:#8a94a3; }}
td.up {{ color:#1f6f5c; }} td.down {{ color:#9a3b2e; }}
table {{ width:100%; border-collapse:collapse; }}
th,td {{ text-align:left; vertical-align:top; padding:10px 8px; border-bottom:1px solid #d5dbe3; }}
th {{ font-weight:600; }}
.num {{ font-variant-numeric:tabular-nums; white-space:nowrap; }}
.src {{ color:#5b6675; font-size:13px; white-space:nowrap; }}
footer {{ margin-top:28px; color:#5b6675; font-size:13px; }}
</style></head><body><main>
<h1>{headline}</h1>
<p>Average score {score:+.2f} from {len(used)} headlines in the {d["HOURS"]} hours to {now:%d %b %Y, %H:%M} UTC.</p>
<div class="scale"><div class="zone"></div>{"".join(dots)}<div class="mean"></div></div>
<div class="ends"><span>-1 down</span><span>no lean</span><span>up +1</span></div>
{table}
<footer>Each dot is one headline and the dark line is the average. This view has not been
tested against later prices. It is a study tool, not trading advice.</footer>
</main></body></html>"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(page)
print(f"\nDashboard written to {OUT}")
