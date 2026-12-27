"""Week 13 project: rebuild the backtests and write the full report."""

import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = "week13/project"


def run(script):
    """Run one of this week's scripts and keep what it prints."""
    print(f"Running {script} ...")
    done = subprocess.run(
        [sys.executable, "-W", "ignore", script], capture_output=True, text=True
    )
    if done.returncode != 0:
        raise SystemExit(done.stderr)
    return done.stdout.strip()


model = run("week13/day3/day3.py")  # price model in Backtrader
zones = run("week13/day3/day3b.py")  # supply and demand trades
sizing = run("week13/day5/day5.py")  # position sizing
luck = run("week13/day6/day6.py")  # luck test and curve fitting

days = pd.read_csv("data/eurusd_mt5_d1.csv", parse_dates=["Date"])["Date"]
t = pd.read_csv(
    "data/eurusd_week13_trades.csv", parse_dates=["entry_date", "exit_date"]
)
t = t.sort_values(["exit_date", "entry_date"]).reset_index(drop=True)
r = t["R"]

equity = r.cumsum()
peak = equity.cummax().clip(lower=0)
drawdown = (equity - peak).min()
years = (days.iloc[-1] - days.iloc[0]).days / 365.25
sharpe = r.mean() / r.std() * np.sqrt(len(r) / years)
win_rate = (r > 0).mean()

plt.figure(figsize=(10, 4))
plt.plot(t["exit_date"], equity, color="black")
plt.fill_between(t["exit_date"], equity, peak, alpha=0.2, color="red")
plt.axhline(0, color="grey", linewidth=0.8)
plt.title("Supply and demand trades: running total in R")
plt.ylabel("R")
plt.tight_layout()
plt.savefig(f"{HERE}/equity.png", dpi=120)

block = "```"
report = f"""# Week 13: EUR/USD backtest report

Data: MT5 demo broker, daily bars, {days.iloc[0].date()} to {days.iloc[-1].date()}.
Cost assumed: 1 pip per trade.

## Headline (supply and demand strategy)

| Measure | Result |
|---|---|
| Closed trades | {len(r)} |
| Win rate | {win_rate:.1%} |
| Total | {equity.iloc[-1]:+.1f} R |
| Max drawdown (closed trades) | {drawdown:.1f} R |
| Sharpe ratio (yearly) | {sharpe:.2f} |

![Equity curve](equity.png)

Red area = below the last high.

## Verdict

No proven edge. Do not trade this with real money.
The price model is no better than its baseline.
Model confidence for position sizing is a lead to test on new data.

## Rules (fixed before seeing results)

With-trend first return to a zone, enter at the near edge, stop 2 pips past the
far edge, target 2x the stop distance, 10 day limit, stop and target on the same
day counts as a loss.

## Price model (walk-forward, Backtrader)

{block}
{model}
{block}

## Zone trades

{block}
{zones}
{block}

## Position sizing

{block}
{sizing}
{block}

## Luck test and curve fitting

{block}
{luck}
{block}

## Limits

- Daily bars cannot show the order of prices inside a day.
- Overnight swap fees and slippage are not included.
- Drawdown counts closed trades only; open trades can dip further.
- Strategy only partly coded (no confirmation entries, liquidity, trailing or sessions).
- Few trades, and the same data was examined many times.
- Sizing results compound trades in exit order, although some overlap.

## Run it

`python {HERE}/backtest.py` from the project root (needs data/eurusd_mt5_d1.csv).
"""

with open(f"{HERE}/README.md", "w", encoding="utf-8") as f:
    f.write(report)

print(
    f"\nTrades {len(r)} | win rate {win_rate:.1%} | max drawdown {drawdown:.1f} R | "
    f"Sharpe {sharpe:.2f}"
)
print(f"Saved -> {HERE}/README.md and {HERE}/equity.png")
