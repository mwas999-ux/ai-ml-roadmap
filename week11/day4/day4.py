"""Week 11 Day 4: train XGBoost to answer "will tomorrow close higher?" """

import pandas as pd
from xgboost import XGBClassifier

df = pd.read_csv("data/eurusd_ml_strategy.csv", index_col="Date", parse_dates=True)

price_features = [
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
strategy_features = ["trend", "signal", "demand_dist", "supply_dist"]

# Oldest 80% to learn from, newest 20% to test on (no shuffling)
split = int(len(df) * 0.8)
train, test = df.iloc[:split], df.iloc[split:]
days = len(test)

# Lazy baseline on exactly the same test rows
guess = int(train["target"].mean() >= 0.5)
lazy = int((test["target"] == guess).sum())


def run(features):
    model = XGBClassifier(
        n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42
    )
    model.fit(train[features], train["target"])
    seen = int((model.predict(train[features]) == train["target"]).sum())
    preds = model.predict(test[features])
    right = int((preds == test["target"]).sum())
    return model, preds, seen, right


print(f"Train days: {len(train)}   test days: {days}")
print(f"Test starts: {test.index[0].date()}   ends: {test.index[-1].date()}")
print(
    f"\nLazy baseline (always {'UP' if guess else 'DOWN'}): {lazy} of {days} ({lazy / days:.1%})"
)

for name, features in [
    ("Price columns only", price_features),
    ("Price + your strategy", price_features + strategy_features),
]:
    model, preds, seen, right = run(features)
    print(f"\n{name}")
    print(
        f"  train (days it studied): {seen} of {len(train)} ({seen / len(train):.1%})"
    )
    print(f"  test  (new days)       : {right} of {days} ({right / days:.1%})")
    print(
        f"  said UP on {int(preds.sum())} test days (really UP: {int(test['target'].sum())})"
    )

# model and preds now belong to the second run (with your strategy)
importance = pd.Series(
    model.feature_importances_, index=price_features + strategy_features
)
print("\nWhat the second model leaned on (shares add up to 1)")
print(importance.sort_values(ascending=False).round(3).to_string())

out = test[["Close", "tomorrow_pips", "target"]].copy()
out["pred"] = preds
out.to_csv("data/eurusd_preds.csv")
print("\nSaved -> data/eurusd_preds.csv")
