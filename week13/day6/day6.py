"""Week 13 Day 6: is the confidence sizing real? Luck test and curve-fitting demo."""

import numpy as np
import pandas as pd

t = pd.read_csv(
    "data/eurusd_week13_trades.csv", parse_dates=["entry_date", "exit_date"]
)
p = pd.read_csv("data/eurusd_week13_signals.csv", index_col="Date", parse_dates=True)[
    "prob_up"
]


def confidence(trade):
    before = p[p.index < trade["entry_date"]]
    if before.empty:
        return np.nan
    return before.iloc[-1] if trade["type"] == "demand" else 1 - before.iloc[-1]


t["conf"] = t.apply(confidence, axis=1)
t = t.dropna(subset=["conf"]).sort_values(["exit_date", "entry_date"])
r, conf = t["R"].to_numpy(), t["conf"].to_numpy()


def risks(low, high):
    return np.where(conf >= high, 0.015, np.where(conf <= low, 0.005, 0.01))


def final(risk, returns):
    return 10_000 * np.prod(1 + risk * returns)


# 1. Luck test: same risk sizes, handed to the trades at random
real_risk = risks(0.45, 0.55)
real = final(real_risk, r)
rng = np.random.default_rng(42)
random = np.array([final(rng.permutation(real_risk), r) for _ in range(10_000)])
beat = int((random >= real).sum())
print(f"Trades: {len(r)}")
print(f"Model confidence sizing: ${real:,.0f}")
print(
    f"Random sizing: middle ${np.median(random):,.0f}, "
    f"best 5% start at ${np.quantile(random, 0.95):,.0f}"
)
print(f"Random did as well or better: {beat} of 10,000 ({beat / 100:.1f}%)")

# 2. Curve fitting: pick the best cut-offs on the first half, then check the second
half = len(r) // 2
results = []
for low in np.arange(40, 50) / 100:
    for high in np.arange(51, 61) / 100:
        risk = risks(low, high)
        results.append(
            (final(risk[:half], r[:half]), low, high, final(risk[half:], r[half:]))
        )
table = pd.DataFrame(results, columns=["first_half", "low", "high", "second_half"])
best = table.loc[table["first_half"].idxmax()]
fixed = risks(0.45, 0.55)

print(f"\nTried {len(table)} pairs of cut-offs. Each half starts at $10,000.")
print(f"{'cut-offs':<22}{'first half':>12}{'second half':>13}")
for name, a, b in [
    (
        f"best ({best['low']:.2f} / {best['high']:.2f})",
        best["first_half"],
        best["second_half"],
    ),
    (
        "ours (0.45 / 0.55)",
        final(fixed[:half], r[:half]),
        final(fixed[half:], r[half:]),
    ),
    (
        "typical of all pairs",
        table["first_half"].median(),
        table["second_half"].median(),
    ),
]:
    print(f"{name:<22}{a:>12,.0f}{b:>13,.0f}")
