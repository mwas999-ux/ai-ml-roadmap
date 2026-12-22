"""Week 10 Day 1: why time series is not normal ML data."""
import os

import pandas as pd
import yfinance as yf
from sklearn.model_selection import train_test_split

# 1. Get 2 years of daily EUR/USD
df = yf.Ticker("EURUSD=X").history(period="2y", interval="1d")
if df.empty:
    raise SystemExit("No data came back. Check your internet and run again.")

# Drop today's candle: the day is not finished, so its close can still change
today = pd.Timestamp.now(tz=df.index.tz).date()
df = df[df.index.date < today]

os.makedirs("data", exist_ok=True)
df.to_csv("data/eurusd_daily.csv")

close = df["Close"]
print("Rows:", len(df))
print("From:", df.index[0].date(), "to:", df.index[-1].date())
print()
print(df[["Open", "High", "Low", "Close"]].tail(5).round(5))

# 2. Does yesterday tell us about today? (1.0 = strongly, 0 = not at all)
shuffled = close.sample(frac=1, random_state=42).reset_index(drop=True)
change = close.pct_change().dropna()

print()
print("Link between a row and the row before it")
print(f"  price, real order    : {close.autocorr(lag=1):.3f}")
print(f"  price, shuffled      : {shuffled.autocorr(lag=1):.3f}")
print(f"  daily change, ordered: {change.autocorr(lag=1):.3f}")


# 3. What a normal ML split does to market data
def peeked(train, test):
    """Count test days that are OLDER than the newest training day."""
    return int((test.index < train.index.max()).sum())


for name, shuffle in [("shuffled split", True), ("time-ordered split", False)]:
    train, test = train_test_split(df, test_size=0.2, shuffle=shuffle, random_state=42 if shuffle else None)
    print()
    print(name)
    print(f"  test days: {len(test)}")
    print(f"  test days where the model already saw the future: {peeked(train, test)}")