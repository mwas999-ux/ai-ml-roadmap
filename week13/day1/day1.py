"""Week 13 Day 1: one rule, tested dishonestly and honestly."""

import numpy as np
import pandas as pd

PIP = 0.0001
COST = 1.0  # assumed pips per trade, not yet checked against MT5

df = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)

# The rule: green candle = buy (1), red candle = sell (-1)
colour = np.sign(df["Close"] - df["Open"])
day_pips = (df["Close"] - df["Open"]) / PIP  # what a buy earns, open to close


def test(name, position, cost):
    position = position.iloc[1:]  # same days for all three tests
    traded = position != 0
    pnl = position * day_pips.iloc[1:] - traded * cost
    trades = int(traded.sum())
    wins = int((pnl[traded] > 0).sum())
    return {
        "test": name,
        "trades": trades,
        "wins": wins,
        "win_rate": f"{wins / trades:.1%}",
        "total_pips": round(pnl.sum()),
    }


results = [
    test("A: cheating (sees today's close)", colour, 0),
    test("B: honest, no cost", colour.shift(1), 0),
    test("C: honest, with cost", colour.shift(1), COST),
]

print(f"Days: {len(df) - 1}   {df.index[1].date()} to {df.index[-1].date()}\n")
print(pd.DataFrame(results).to_string(index=False))

# Check the last 3 honest trades by eye
print("\nLast 3 trades (test C):")
for i in range(len(df) - 3, len(df)):
    side = {1: "BUY", -1: "SELL", 0: "NONE"}[int(colour.iloc[i - 1])]
    print(
        f"signal {df.index[i - 1].date()} -> {side:4} on {df.index[i].date()}  "
        f"open {df['Open'].iloc[i]:.5f}  close {df['Close'].iloc[i]:.5f}"
    )
