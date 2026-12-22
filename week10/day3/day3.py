"""Week 10 Day 3: candlestick chart of EUR/USD."""

import mplfinance as mpf
import pandas as pd

PIP = 0.0001
df = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)

# Only the last 40 days, so each candle is big enough to read
recent = df.tail(40)
mpf.plot(
    recent,
    type="candle",
    style="yahoo",
    title="EUR/USD daily, last 40 days",
    ylabel="Price",
    figsize=(12, 6),
    savefig=dict(fname="week10/day3/eurusd_candles.png", dpi=150),
)
print("Chart saved: week10/day3/eurusd_candles.png")

# Read the newest candle in numbers
last = recent.iloc[-1]
o, h, l, c = last["Open"], last["High"], last["Low"], last["Close"]
print()
print("Newest candle:", recent.index[-1].date())
print(f"  Open {o:.5f}  High {h:.5f}  Low {l:.5f}  Close {c:.5f}")
print(
    "  Colour     :", "green (closed higher)" if c > o else "red (closed lower or flat)"
)
print(f"  Body       : {abs(c - o) / PIP:.1f} pips")
print(f"  Upper wick : {(h - max(o, c)) / PIP:.1f} pips")
print(f"  Lower wick : {(min(o, c) - l) / PIP:.1f} pips")
