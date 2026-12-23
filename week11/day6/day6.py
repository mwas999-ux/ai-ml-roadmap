"""Week 11 Day 6: walk-forward validation. Several exams instead of one."""

import pandas as pd
from xgboost import XGBClassifier

FIRST_TRAIN = 250  # our choice: about a year of days before the first exam
BLOCKS = 5  # our choice: five test periods

df = pd.read_csv("data/eurusd_ml_strategy.csv", index_col="Date", parse_dates=True)

price = [
    "move_pips",
    "rsi",
    "macd_pips",
    "macd_signal_pips",
    "bb_position",
    "lag_1",
    "lag_2",
    "avg_5",
    "vol_5",
]
strategy = price + ["trend", "signal", "demand_dist", "supply_dist"]

size = (len(df) - FIRST_TRAIN) // BLOCKS
rows = []

for k in range(BLOCKS):
    start = FIRST_TRAIN + k * size
    end = len(df) if k == BLOCKS - 1 else start + size
    train, test = df.iloc[:start], df.iloc[start:end]  # train on the past only

    guess = int(train["target"].mean() >= 0.5)
    row = {
        "test_from": test.index[0].date(),
        "test_to": test.index[-1].date(),
        "days": len(test),
        "lazy": int((test["target"] == guess).sum()),
    }

    for name, features in [("price", price), ("strategy", strategy)]:
        model = XGBClassifier(
            n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42
        )
        model.fit(train[features], train["target"])
        row[name] = int((model.predict(test[features]) == test["target"]).sum())
    rows.append(row)

table = pd.DataFrame(rows)
print(table.to_string(index=False))

total = table[["days", "lazy", "price", "strategy"]].sum()
print(f"\nAll {total['days']} test days together")
for name in ["lazy", "price", "strategy"]:
    print(f"  {name:<9} {total[name]} right ({total[name] / total['days']:.1%})")

for name in ["price", "strategy"]:
    wins = int((table[name] > table["lazy"]).sum())
    print(f"  {name} beat lazy in {wins} of {BLOCKS} periods")
