import numpy as np
import pandas as pd

s = pd.read_csv("data/eurusd_week15_signals.csv")
p = pd.read_csv("data/eurusd_mt5_d1.csv").set_index("Date").loc[s["trade_date"]]
o, c = p["Open"].to_numpy(), p["Close"].to_numpy()
pos = s["main"].to_numpy()

exit_price = np.append(o[1:], c[-1])
pips = pos * (exit_price - o) * 10000 - 0.5 * np.abs(np.diff(pos, prepend=0))
curve = np.cumsum(pips)
full = np.concatenate([[0], curve])
drawdown = (full - np.maximum.accumulate(full)).min()
sharpe = pips.mean() / pips.std() * np.sqrt(252)
run = np.cumsum(np.diff(pos, prepend=0) != 0)
gross = pos * (exit_price - o) * 10000
trades = pd.Series(gross[pos != 0]).groupby(run[pos != 0]).sum() - 1

word = {1: "Up", -1: "Down", 0: "No view"}
call = {1: "Buy", -1: "Sell", 0: "No trade"}
last = s.iloc[-1]
news = word[last["news"]] if last["has_headlines"] else "No headlines"

# chart
low, high = full.min(), full.max()
x = lambda i: 50 + i * 840 / (len(curve) - 1)
y = lambda v: 20 + (high - v) * 220 / (high - low)
line = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(curve))
years = pd.to_datetime(s["trade_date"]).dt.year
ticks = "".join(
    f'<text x="{x(i):.0f}" y="262">{years[i]}</text>'
    for i in range(1, len(years))
    if years[i] != years[i - 1]
)
levels = "".join(
    f'<text x="4" y="{y(v) + 4:.0f}">{v:+.0f}</text>' for v in (high, 0, low)
)

recent = "".join(
    f"<tr><td>{r.trade_date}</td><td>{word[r.lstm]}</td><td>{word[r.xgb]}</td>"
    f"<td>{word[r.news]}</td><td><b>{call[r.main]}</b></td><td>{v if r.main else 0:+.0f}</td></tr>"
    for r, v in zip(s.tail(10).itertuples(), pips[-10:])
)

stats = [
    ("Total pips after cost", f"{curve[-1]:+.0f}"),
    ("Trades", f"{len(trades)}"),
    ("Winning trades", f"{(trades > 0).mean():.1%}"),
    ("Worst fall (pips)", f"{drawdown:.0f}"),
    ("Sharpe, yearly", f"{sharpe:.2f}"),
]
stat_rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in stats)

html = f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EUR/USD Bot v1</title>
<style>
body {{ max-width: 920px; margin: 32px auto; padding: 0 16px; color: #17202a;
       background: #fff; font: 15px/1.5 "Segoe UI", sans-serif; }}
h1, h2 {{ font-family: Georgia, serif; font-weight: 400; }}
h2 {{ margin-top: 40px; font-size: 20px; }}
.table-of-three {{ display: grid; grid-template-columns: repeat(3, 1fr) 1.4fr;
       border-top: 3px solid #17202a; border-bottom: 1px solid #17202a; }}
.table-of-three div {{ padding: 14px; border-right: 1px solid #d5dbe1; }}
.table-of-three div:last-child {{ border: 0; background: #eef3f8; }}
strong {{ display: block; font: 28px Georgia, serif; }}
table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }}
td, th {{ padding: 6px 8px; border-bottom: 1px solid #e3e7eb; text-align: left;
       font-weight: 400; }}
.scroll {{ overflow-x: auto; }}
svg {{ width: 100%; }} svg text {{ font-size: 11px; fill: #5b6773; }}
@media (max-width: 600px) {{ .table-of-three {{ grid-template-columns: 1fr 1fr; }} }}
</style>
<h1>EUR/USD Bot v1</h1>
<p>Backtest only, not a live signal. No proven edge, so no real money.</p>
<h2>Latest tested day: {last["trade_date"]}</h2>
<div class="table-of-three">
<div>LSTM<strong>{word[last["lstm"]]}</strong></div>
<div>XGBoost<strong>{word[last["xgb"]]}</strong></div>
<div>News<strong>{news}</strong></div>
<div>Bot decision<strong>{call[last["main"]]}</strong></div>
</div>
<h2>Total pips over {len(s)} days</h2>
<svg viewBox="0 0 900 270" role="img" aria-label="Total pips over time">
<line x1="50" x2="890" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#8a949e"/>
<polyline points="{line}" fill="none" stroke="#1f4e79" stroke-width="1.8"/>
{ticks}{levels}</svg>
<h2>Report card</h2>
<table>{stat_rows}</table>
<p>Swap fees are not included. Luck test: 358 of 1214 slid signal sets did as well.</p>
<h2>Last 10 days</h2>
<div class="scroll"><table>
<tr><th>Date</th><th>LSTM</th><th>XGBoost</th><th>News</th><th>Bot</th><th>Pips</th></tr>
{recent}</table></div>
</html>"""

open("week15/day4/dashboard.html", "w", encoding="utf-8").write(html)
print("Saved week15/day4/dashboard.html")
