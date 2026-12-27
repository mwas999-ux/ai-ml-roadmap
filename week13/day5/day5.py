"""Week 13 Day 5: position sizing, fixed risk against model-confidence risk."""

import pandas as pd

START = 10_000  # demo dollars
PIP = 0.0001
PIP_VALUE = 10  # dollars per pip for 1.00 lot of EUR/USD
LOW, HIGH = 0.45, 0.55  # fixed before seeing results, not tuned

t = pd.read_csv(
    "data/eurusd_week13_trades.csv", parse_dates=["entry_date", "exit_date"]
)
p = pd.read_csv("data/eurusd_week13_signals.csv", index_col="Date", parse_dates=True)[
    "prob_up"
]


def confidence(trade):
    """Model's probability for the trade's direction, from the day BEFORE entry."""
    before = p[p.index < trade["entry_date"]]
    if before.empty:
        return None
    return before.iloc[-1] if trade["type"] == "demand" else 1 - before.iloc[-1]


t["conf"] = t.apply(confidence, axis=1)
t = t.dropna(subset=["conf"]).sort_values(
    ["exit_date", "entry_date"]
)  # same trades for all
t["ml_risk"] = 0.01
t.loc[t["conf"] >= HIGH, "ml_risk"] = 0.015
t.loc[t["conf"] <= LOW, "ml_risk"] = 0.005


def run(name, risks):
    money = peak = START
    worst = 0
    for risk, r in zip(risks, t["R"]):
        money *= 1 + risk * r  # risk is a share of the money you have NOW
        peak = max(peak, money)
        worst = min(worst, money / peak - 1)
    return {
        "sizing": name,
        "avg_risk": f"{sum(risks) / len(risks):.2%}",
        "final": round(money),
        "max_drawdown": f"{worst:.1%}",
    }


rows = [run(f"Fixed {x:.1%}", [x] * len(t)) for x in (0.005, 0.01, 0.02)]
rows.append(run("Model confidence", list(t["ml_risk"])))

print(f"Trades with a model opinion: {len(t)}   start: ${START:,}")
print(pd.DataFrame(rows).to_string(index=False))

print("\nDid confidence pick better trades?")
for risk, name in [(0.015, "high"), (0.01, "middle"), (0.005, "low")]:
    group = t[t["ml_risk"] == risk]["R"]
    average = f"{group.mean():+.2f} R" if len(group) else "-"
    print(f"  {name:<6} {len(group):>3} trades   average {average}")

print("\nLot size at 1% risk on $10,000, last 3 trades")
for _, x in t.tail(3).iterrows():
    stop_pips = abs(x["entry"] - x["stop"]) / PIP
    lots = START * 0.01 / (stop_pips * PIP_VALUE)
    print(f"  {x['entry_date'].date()}  stop {stop_pips:.1f} pips -> {lots:.2f} lots")
