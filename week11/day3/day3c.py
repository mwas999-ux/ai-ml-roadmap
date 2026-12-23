"""Week 11 Day 3, part 3: trend by break of structure, then keep with-trend returns."""

import pandas as pd

SIDE = 2  # our choice: a swing beats the 2 days on each side

df = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)
taps = pd.read_csv("data/eurusd_taps.csv", parse_dates=["tap_date"])

trend, state = [], "none"
swing_high = swing_low = None
for i in range(len(df)):
    j = i - SIDE  # newest day that can be confirmed as a swing today
    if j >= SIDE:
        around = df.iloc[j - SIDE : j + SIDE + 1]
        others = around.drop(around.index[SIDE])
        if df["High"].iloc[j] > others["High"].max():
            swing_high = df["High"].iloc[j]
        if df["Low"].iloc[j] < others["Low"].min():
            swing_low = df["Low"].iloc[j]

    close = df["Close"].iloc[i]
    if swing_high is not None and close > swing_high:
        state = "up"  # closed above the last swing high
    elif swing_low is not None and close < swing_low:
        state = "down"  # closed below the last swing low
    trend.append(state)

df["trend"] = trend
before = df["trend"].shift(1)  # what we knew the day BEFORE

visited = taps.dropna(subset=["tap_date"]).copy()
visited["trend_before"] = visited["tap_date"].map(before)
with_trend = ((visited["type"] == "demand") & (visited["trend_before"] == "up")) | (
    (visited["type"] == "supply") & (visited["trend_before"] == "down")
)
visited["with_trend"] = with_trend.map({True: "yes", False: "no"})

signals = visited[with_trend].sort_values("tap_date")
signals.to_csv("data/eurusd_signals.csv", index=False)
df[["trend"]].to_csv("data/eurusd_trend.csv")

print("Days in each trend")
print(df["trend"].value_counts().to_string())
print("\nFirst returns: with the trend or not")
print(
    pd.crosstab(
        visited["with_trend"], visited["result"], margins=True, margins_name="total"
    )
)
print(f"\nSignals kept: {len(signals)}")
print(signals["type"].value_counts().to_string())
print("\nNewest 5 signals")
columns = ["type", "zone_date", "tap_date", "trend_before", "result"]
print(signals[columns].tail(5).to_string(index=False))
