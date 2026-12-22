"""Week 10 Day 6: stationarity. Does the data keep behaving the same way?"""

import pandas as pd

PIP = 0.0001
df = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)
df["move"] = df["Close"].diff() / PIP  # daily change in pips
df = df.dropna(subset=["move"])

# 1. Cut history into 4 equal blocks, oldest first
size = len(df) // 4
print(f"{'block':28}{'avg price':>10}{'avg move':>10}{'move spread':>13}")
for i in range(4):
    part = df.iloc[i * size : (i + 1) * size]
    name = f"{i + 1}: {part.index[0].date()} to {part.index[-1].date()}"
    print(
        f"{name:28}{part['Close'].mean():10.4f}{part['move'].mean():+10.1f}{part['move'].std():13.1f}"
    )

# 2. Train on the oldest 80%, test on the newest 20%
cut = int(len(df) * 0.8)
train, test = df.iloc[:cut], df.iloc[cut:]

print()
for col in ["Close", "move"]:
    low, high = train[col].min(), train[col].max()
    unseen = ((test[col] < low) | (test[col] > high)).mean()
    print(f"{col:6}: {unseen:.0%} of test days are outside anything seen in training")
