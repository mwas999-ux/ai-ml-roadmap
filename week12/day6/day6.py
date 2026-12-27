"""Week 12 Day 6: predicted vs actual close, last 3 months (63 trading days)."""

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


print(f"predicted vs actual:           {pips('predicted', 'actual'):.2f} pips")
print(f"'tomorrow = today' vs actual:  {pips('yesterday', 'actual'):.2f} pips")
print(f"predicted vs yesterday:        {pips('predicted', 'yesterday'):.2f} pips")
print("\nlast 5 days")
print(table[["yesterday", "predicted", "actual"]].tail().round(5).to_string())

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
fig.savefig("week12/day6/pred_vs_actual.png", dpi=140)
print("\nsaved week12/day6/pred_vs_actual.png")
