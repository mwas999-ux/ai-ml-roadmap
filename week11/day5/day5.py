"""Week 11 Day 5: lookahead bias. Cheat on purpose, then learn to catch it."""

import pandas as pd
from xgboost import XGBClassifier

df = pd.read_csv("data/eurusd_ml_strategy.csv", index_col="Date", parse_dates=True)

honest = [
    "move_pips",
    "rsi",
    "macd_pips",
    "macd_signal_pips",
    "bb_position",
    "lag_1",
    "lag_2",
    "avg_5",
    "vol_5",
    "trend",
    "signal",
    "demand_dist",
    "supply_dist",
]


def centred_average(moves):
    """Looks harmless, but center=True uses 2 days BEFORE and 2 days AFTER."""
    return moves.rolling(5, center=True).mean()


df["centred_5"] = centred_average(df["move_pips"])

split = int(len(df) * 0.8)
train, test = df.iloc[:split], df.iloc[split:]

runs = [
    ("Honest columns", honest),
    ("+ centred average (hidden cheat)", honest + ["centred_5"]),
    ("+ tomorrow_pips (open cheat)", honest + ["tomorrow_pips"]),
]

print(f"Test days: {len(test)}")
for name, features in runs:
    model = XGBClassifier(
        n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42
    )
    model.fit(train[features], train["target"])
    right = int((model.predict(test[features]) == test["target"]).sum())
    print(f"  {name:<34} {right} right ({right / len(test):.1%})")

# The catch: hide the future, then see whether today's value changes
day = 400
past_only = df["move_pips"].iloc[: day + 1]  # everything up to that day

checks = {
    "avg_5": lambda moves: moves.rolling(5).mean(),
    "centred_5": centred_average,
}

print(f"\nTruncation test on {df.index[day].date()}")
for name, make in checks.items():
    with_future = make(df["move_pips"]).iloc[day]
    without_future = make(past_only).iloc[-1]
    same = abs(with_future - without_future) < 1e-6
    print(
        f"  {name:<10} full data: {with_future:8.2f}   future hidden: {without_future:8.2f}"
        f"   {'PASS' if same else 'LEAK'}"
    )
