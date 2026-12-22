"""Week 10 Day 5: check a library's indicators against our hand-made ones."""

import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands

mine = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)
full = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)
close = full["Close"]

# One or two lines per indicator, same settings as Day 4
macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
bands = BollingerBands(close, window=20, window_dev=2)
lib = pd.DataFrame(
    {
        "rsi": RSIIndicator(close, window=14).rsi(),
        "macd": macd.macd(),
        "macd_signal": macd.macd_signal(),
        "bb_upper": bands.bollinger_hband(),
        "bb_lower": bands.bollinger_lband(),
    }
).loc[mine.index]

newest = mine.index[-1]
print("Newest day:", newest.date())
print(f"{'':12}{'by hand':>12}{'ta library':>12}{'biggest gap, all days':>24}")
for col in lib.columns:
    gap = (mine[col] - lib[col]).abs().max()
    print(f"{col:12}{mine[col].iloc[-1]:12.5f}{lib[col].iloc[-1]:12.5f}{gap:24.5f}")
