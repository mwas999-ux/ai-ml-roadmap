"""Week 11 Day 3, part 4: turn the strategy into columns the model can read."""

import pandas as pd

PIP = 0.0001

ml = pd.read_csv("data/eurusd_ml.csv", index_col="Date", parse_dates=True)
trend = pd.read_csv("data/eurusd_trend.csv", index_col="Date", parse_dates=True)
zones = pd.read_csv("data/eurusd_taps.csv", parse_dates=["known_date", "tap_date"])
signals = pd.read_csv("data/eurusd_signals.csv", parse_dates=["tap_date"])

ml["trend"] = trend["trend"].map({"up": 1, "down": -1, "none": 0})

ml["signal"] = 0
for s in signals.itertuples():
    if s.tap_date in ml.index:
        ml.loc[s.tap_date, "signal"] += 1 if s.type == "demand" else -1

shared = ml.loc[ml["signal"].abs() > 1, "signal"]
print("Days with two signals of the same kind:")
print(shared.to_string() if len(shared) else "none")
ml["signal"] = ml["signal"].clip(-1, 1)  # the column only means buy, sell or stay out

demand_dist, supply_dist = [], []
for day, close in ml["Close"].items():
    # Only zones already known on this day and still not visited by this day
    live = zones[(zones["known_date"] <= day) & ~(zones["tap_date"] <= day)]
    below = (close - live.loc[live["type"] == "demand", "high"]) / PIP
    above = (live.loc[live["type"] == "supply", "low"] - close) / PIP
    demand_dist.append(below.min())  # empty -> NaN, meaning "no zone"
    supply_dist.append(above.min())

ml["demand_dist"] = demand_dist
ml["supply_dist"] = supply_dist

# An unvisited zone cannot have price inside it or past it
assert not (ml["demand_dist"] < -0.1).any(), "demand distance went negative"
assert not (ml["supply_dist"] < -0.1).any(), "supply distance went negative"

ml.to_csv("data/eurusd_ml_strategy.csv")

new = ["trend", "signal", "demand_dist", "supply_dist"]
print(f"Rows: {len(ml)}")
print(
    f"Buy days: {(ml['signal'] == 1).sum()}   sell days: {(ml['signal'] == -1).sum()}"
)
print(f"Days with no unvisited demand zone: {ml['demand_dist'].isna().sum()}")
print(f"Days with no unvisited supply zone: {ml['supply_dist'].isna().sum()}")
print("\nLast 6 rows")
print(ml[new].tail(6).round(1))
print("\nSaved -> data/eurusd_ml_strategy.csv")
