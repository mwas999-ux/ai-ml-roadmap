"""Week 10 Day 2: fetch forex data and check it before trusting it."""

import json
import os
from urllib.request import urlopen

import pandas as pd
import yfinance as yf

PIP = 0.0001
COLS = ["Open", "High", "Low", "Close"]


def check(df, name):
    """How big is a typical candle body compared with the full day's range?"""
    body = (df["Close"] - df["Open"]).abs()
    full = df["High"] - df["Low"]
    share = (body / full.where(full > 0)).median()
    print(
        f"{name:22} days={len(df):4}  body={body.median() / PIP:5.1f} pips"
        f"  range={full.median() / PIP:5.1f} pips  body/range={share:.0%}"
    )


# A) Yahoo daily bars (saved on Day 1)
daily = pd.read_csv("data/eurusd_daily.csv")
daily.index = pd.to_datetime(daily.pop("Date").str[:10])

# B) Yahoo hourly bars, which we turn into daily bars ourselves
hourly = yf.Ticker("EURUSD=X").history(period="700d", interval="1h")
if hourly.empty:
    raise SystemExit("No hourly data came back. Run again.")
hourly.index = hourly.index.tz_convert("Europe/London")

days = hourly.resample("1D")
built = days.agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"})
built = built[days["Close"].count() >= 20]  # full days only
built.index = built.index.tz_localize(None)
built = built[built.index.dayofweek < 5]  # Monday to Friday
built = built[built.index < pd.Timestamp.now().normalize()]
built.to_csv("data/eurusd_daily_built.csv", index_label="Date")

# Compare on the same dates only
common = daily.index.intersection(built.index)
print("Same days compared:", len(common))
check(daily.loc[common], "Yahoo daily")
check(built.loc[common], "Built from hourly")

print()
print("Typical gap between the two, in pips")
for col in COLS:
    gap = (daily.loc[common, col] - built.loc[common, col]).abs().median() / PIP
    print(f"  {col:6}: {gap:5.1f}")

# C) Second opinion from Alpha Vantage (only if you have set a key)
key = os.environ.get("ALPHAVANTAGE_API_KEY")
if not key:
    print("\nNo Alpha Vantage key set, skipping the second source.")
    raise SystemExit

url = (
    "https://www.alphavantage.co/query?function=FX_DAILY"
    f"&from_symbol=EUR&to_symbol=USD&outputsize=compact&apikey={key}"
)
with urlopen(url, timeout=30) as response:
    reply = json.load(response)

series = reply.get("Time Series FX (Daily)")
if not series:
    print("\nAlpha Vantage sent no prices. It said:", reply)
    raise SystemExit

av = pd.DataFrame.from_dict(series, orient="index").astype(float)
av.columns = COLS
av.index = pd.to_datetime(av.index)
av = av.sort_index()
av = av[av.index < pd.Timestamp.now().normalize()]

print()
both = av.index.intersection(built.index)
check(av.loc[both], "Alpha Vantage")
check(built.loc[both], "Built (same days)")
