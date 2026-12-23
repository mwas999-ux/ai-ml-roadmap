"""Week 11 project: daily BUY / SELL / STAY OUT signals with simulated PnL.

Needs data/eurusd_ml_strategy.csv (built by week11/day2 and day3 scripts).
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from xgboost import XGBClassifier

FIRST_TRAIN, BLOCKS = 250, 5  # same walk-forward as Day 6
COST = 1.0  # assumed pips lost per trade (spread)
SURE = 0.55  # chosen before seeing results, not tuned

df = pd.read_csv("data/eurusd_ml_strategy.csv", index_col="Date", parse_dates=True)
features = [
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

size = (len(df) - FIRST_TRAIN) // BLOCKS
parts = []
for k in range(BLOCKS):
    start = FIRST_TRAIN + k * size
    end = len(df) if k == BLOCKS - 1 else start + size
    train, test = df.iloc[:start], df.iloc[start:end]
    model = XGBClassifier(
        n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42
    )
    model.fit(train[features], train["target"])
    part = test[["Close", "tomorrow_pips", "signal"]].copy()
    part["prob_up"] = model.predict_proba(test[features])[:, 1]
    part["lazy"] = 1 if train["target"].mean() >= 0.5 else -1
    parts.append(part)

out = pd.concat(parts)

# Positions: 1 = buy, -1 = sell, 0 = stay out
out["model"] = 0
out.loc[out["prob_up"] > 0.5, "model"] = 1
out.loc[out["prob_up"] <= 0.5, "model"] = -1
out["model_sure"] = 0
out.loc[out["prob_up"] >= SURE, "model_sure"] = 1
out.loc[out["prob_up"] <= 1 - SURE, "model_sure"] = -1

names = {
    "model": "Model, every day",
    "model_sure": "Model, only when sure",
    "lazy": "Lazy baseline",
    "signal": "Your zone signals alone",
}

print(f"Test days: {len(out)}   {out.index[0].date()} to {out.index[-1].date()}")
print(f"Enter at today's close, exit at tomorrow's close, cost {COST} pip per trade\n")

results = []
for column, name in names.items():
    position = out[column]
    traded = position != 0
    pnl = position * out["tomorrow_pips"] - traded * COST
    out[f"pnl_{column}"] = pnl
    trades = int(traded.sum())
    right = int((position * out["tomorrow_pips"] > 0).sum())
    results.append(
        {
            "rule": name,
            "trades": trades,
            "right": right,
            "accuracy": f"{right / trades:.1%}" if trades else "-",
            "total_pips": round(pnl.sum()),
            "pips_per_trade": round(pnl.sum() / trades, 1) if trades else 0,
        }
    )

print(pd.DataFrame(results).to_string(index=False))

words = {1: "BUY", -1: "SELL", 0: "STAY OUT"}
latest = out[["Close", "prob_up", "model_sure"]].tail(5).copy()
latest["model_sure"] = latest["model_sure"].map(words)
print("\nLast 5 signals (model, only when sure). These are past days, not live advice.")
print(latest.round({"Close": 5, "prob_up": 2}).to_string())

out.to_csv("data/eurusd_week11_signals.csv")

plt.figure(figsize=(10, 5))
for column, name in names.items():
    plt.plot(out.index, out[f"pnl_{column}"].cumsum(), label=name)
plt.axhline(0, color="grey", linewidth=0.8)
plt.title("Simulated running total in pips, after costs")
plt.ylabel("pips")
plt.legend()
plt.tight_layout()
plt.savefig("week11/project/equity.png", dpi=120)
print("\nSaved -> data/eurusd_week11_signals.csv and week11/project/equity.png")
