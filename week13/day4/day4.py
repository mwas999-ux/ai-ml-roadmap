"""Week 13 Day 4: win rate, max drawdown and Sharpe ratio for the zone trades."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

t = pd.read_csv(
    "data/eurusd_week13_trades.csv", parse_dates=["entry_date", "exit_date"]
)
days = pd.read_csv("data/eurusd_mt5_d1.csv", parse_dates=["Date"])["Date"]
t = t.sort_values(["exit_date", "entry_date"]).reset_index(drop=True)
r = t["R"]

# 1. Win rate, and how big wins and losses are
wins, losses = r[r > 0], r[r <= 0]
print(f"Trades: {len(r)}   win rate: {len(wins) / len(r):.1%}")
print(f"Average win: {wins.mean():+.2f} R   average loss: {losses.mean():+.2f} R")

# 2. Max drawdown: the biggest fall from a high point
equity = r.cumsum()
peak = equity.cummax().clip(lower=0)  # we start at 0
drawdown = equity - peak
worst = drawdown.idxmin()

streak = longest = 0
for value in r:
    streak = streak + 1 if value <= 0 else 0
    longest = max(longest, streak)

print(f"Final: {equity.iloc[-1]:+.1f} R   highest: {equity.max():+.1f} R")
print(
    f"Max drawdown: {drawdown.min():.1f} R (bottom on {t['exit_date'][worst].date()})"
)
print(f"Longest losing streak: {longest} trades")

# 3. Sharpe ratio: average result compared with how much results jump around
years = (days.iloc[-1] - days.iloc[0]).days / 365.25
per_year = len(r) / years
sharpe = r.mean() / r.std() * np.sqrt(per_year)  # no risk-free rate subtracted
print(f"Trades per year: {per_year:.1f}   Sharpe (yearly): {sharpe:.2f}")

plt.figure(figsize=(10, 4))
plt.plot(t["exit_date"], equity, color="black")
plt.fill_between(t["exit_date"], equity, peak, alpha=0.2, color="red")
plt.axhline(0, color="grey", linewidth=0.8)
plt.title("Zone trades: running total in R (red = below the last high)")
plt.ylabel("R")
plt.tight_layout()
plt.savefig("week13/day4/equity.png", dpi=120)
print("Saved -> week13/day4/equity.png")
