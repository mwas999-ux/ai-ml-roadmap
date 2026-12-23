"""Week 11 Day 2: lag features and rolling stats (give each row some memory)."""

import pandas as pd

df = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)

# Lags: what happened on earlier days
df["lag_1"] = df["move_pips"].shift(1)  # yesterday's move
df["lag_2"] = df["move_pips"].shift(2)  # the day before that

# Rolling stats: a summary of the last 5 days, today included
df["avg_5"] = df["move_pips"].rolling(5).mean()  # which way it has been drifting
df["vol_5"] = df["move_pips"].rolling(5).std()  # how jumpy it has been

# Same answer column as Day 1
df["tomorrow_pips"] = df["move_pips"].shift(-1)

print("Last 6 rows")
print(df[["move_pips", "lag_1", "lag_2", "avg_5", "vol_5"]].tail(6).round(1))

# Drop rows with no history yet, and the newest row with no answer
ready = df.dropna().copy()
ready["target"] = (ready["tomorrow_pips"] > 0).astype(int)
ready.to_csv("data/eurusd_ml.csv")

print(f"\nRows in: {len(df)}   rows ready for the model: {len(ready)}")
print("Saved -> data/eurusd_ml.csv")
