"""Week 12 project: LSTM predicts EUR/USD next close. Makes the chart and README."""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from tensorflow import keras

SIZE, DAYS = 20, 63
keras.utils.set_random_seed(42)

moves = pd.read_csv("data/eurusd_features.csv", index_col=0)["move_pips"].dropna()
daily = pd.read_csv("data/eurusd_daily_built.csv", index_col=0)
daily.columns = daily.columns.str.strip().str.lower()
close = daily["close"]
moves.index = pd.to_datetime(moves.index.astype(str).str[:10])
close.index = pd.to_datetime(close.index.astype(str).str[:10])

# Same model as Day 3 (moves only, 16 cells, 20 epochs)
values = moves.values
X = np.array([values[e - SIZE : e] for e in range(SIZE, len(values))]).reshape(
    -1, SIZE, 1
)
y = values[SIZE:]
split = int(len(y) * 0.8)
scale = y[:split].std()
model = keras.Sequential(
    [keras.layers.Input(shape=(SIZE, 1)), keras.layers.LSTM(16), keras.layers.Dense(1)]
)
model.compile(optimizer="adam", loss="mse")
model.fit(X[:split] / scale, y[:split] / scale, epochs=20, batch_size=32, verbose=0)
pred_move = pd.Series(
    model.predict(X / scale, verbose=0).ravel() * scale, index=moves.index[SIZE:]
)

# Predicted close = yesterday's close + predicted move
table = pd.DataFrame({"actual": close, "yesterday": close.shift(1)}).join(
    pd.DataFrame({"pred_move": pred_move, "file_move": moves}), how="inner"
)
table["predicted"] = table["yesterday"] + table["pred_move"] / 10000
table = table.dropna().tail(DAYS)

gap = ((table["actual"] - table["yesterday"]) * 10000 - table["file_move"]).abs().max()
print(
    f"days plotted: {len(table)}  ({table.index[0].date()} to {table.index[-1].date()})"
)
print(f"check, close file vs move file, biggest gap: {gap:.2f} pips")


def pips(a, b):
    return (table[a] - table[b]).abs().mean() * 10000


# Scorecard: all unseen test days, then the 3 months on the chart
test_actual, test_guess = y[split:], pred_move.values[split:]
test_lstm = np.abs(test_actual - test_guess).mean()
test_base = np.abs(test_actual).mean()
right = int((np.sign(test_guess) == np.sign(test_actual)).sum())
m_lstm, m_base = pips("predicted", "actual"), pips("yesterday", "actual")
nudge = pips("predicted", "yesterday")

if test_lstm < test_base and m_lstm < m_base:
    verdict = "Lower miss than 'tomorrow = today' on both. Check it further before trusting it."
else:
    verdict = (
        "Do not trade this model. It does not beat 'tomorrow = today' on both checks."
    )

score = f"""| Check | LSTM miss (pips) | 'tomorrow = today' miss (pips) |
|---|---|---|
| All {len(test_actual)} test days | {test_lstm:.2f} | {test_base:.2f} |
| Last {len(table)} days (chart) | {m_lstm:.2f} | {m_base:.2f} |

Direction right on test days: {right} of {len(test_actual)}.
Average nudge from yesterday's close: {nudge:.2f} pips."""
print("\n" + score + "\n\nVerdict: " + verdict)

readme = f"""# Week 12: LSTM next-close prediction, EUR/USD daily

An LSTM (16 cells, 20-day window, 20 epochs) predicts tomorrow's move in pips.
Predicted close = today's close + predicted move.
Time-ordered split: oldest 80% train, newest 20% test. Scaled on training days only.

## Result
{score}

**Verdict:** {verdict}

![Predicted vs actual](pred_vs_actual.png)

## What else was tried (validation miss in pips, average of 3 starts)
| Setting | Miss |
|---|---|
| 'tomorrow = today' | 33.16 |
| 16 cells, 20 epochs | 33.83 |
| 2 layers + dropout | 34.08 |
| Moves + RSI, MACD, band position | 34.98 |
| 16 cells, 100 epochs | 40.30 |
| 64 cells, 100 epochs | 54.70 |

## Limits
- About 660 days of data, one pair, built from Yahoo hourly prices, not broker bars.
- The test days were looked at on several days this week, so they are not fully fresh.
- No costs, stops or trading rules. This is a prediction study, not a strategy.

Run from the project root: `python week12/project/lstm.py`
"""
with open("week12/project/README.md", "w", encoding="utf-8") as f:
    f.write(readme)
print("saved week12/project/README.md")

fig, ax = plt.subplots(figsize=(11, 4.5))
ax.plot(table.index, table["actual"], color="#222222", lw=1.6, label="Actual close")
ax.plot(
    table.index, table["predicted"], color="#d9601a", lw=1.4, label="LSTM prediction"
)
ax.set_title("EUR/USD: the prediction trails the price by one day", loc="left")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color="#eeeeee")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("week12/project/pred_vs_actual.png", dpi=140)
print("\nsaved week12/project/pred_vs_actual.png")
