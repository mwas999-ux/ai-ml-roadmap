"""Week 12 Day 5: multi-feature LSTM. Do indicators help, with the same model?"""

import numpy as np
import pandas as pd
from tensorflow import keras

SIZE = 20
INPUTS = {
    "moves only": ["move_pips"],
    "moves + indicators": [
        "move_pips",
        "rsi",
        "macd_pips",
        "macd_signal_pips",
        "bb_position",
    ],
}

df = pd.read_csv("data/eurusd_features.csv", index_col=0)
df = df[INPUTS["moves + indicators"]].dropna()  # same rows for both runs
y = df["move_pips"].values[SIZE:]  # answer: the next day's move

test_start = int(len(y) * 0.8)
val_start = int(test_start * 0.8)
fit, val, test = (
    slice(0, val_start),
    slice(val_start, test_start),
    slice(test_start, None),
)
y_scale = y[fit].std()


def miss(pred, part):
    return np.abs(y[part] - pred[part]).mean()


def run(columns, seed):
    data = df[columns].values
    seen = data[: val_start + SIZE - 1]  # rows the fit windows can see
    data = (data - seen.mean(axis=0)) / seen.std(axis=0)  # each column on one scale
    X = np.array([data[e - SIZE : e] for e in range(SIZE, len(data))])

    keras.backend.clear_session()
    keras.utils.set_random_seed(seed)
    model = keras.Sequential(
        [
            keras.layers.Input(shape=(SIZE, len(columns))),
            keras.layers.LSTM(16),
            keras.layers.Dense(1),
        ]
    )
    model.compile(optimizer="adam", loss="mse")
    model.fit(X[fit], y[fit] / y_scale, epochs=20, batch_size=32, verbose=0)
    return model.predict(X, verbose=0).ravel() * y_scale


print(
    f"rows: {len(df)}   fit {val_start}, validation {test_start - val_start}, test {len(y) - test_start}\n"
)
print(f"{'inputs':<20}{'fit miss':>10}{'val miss':>10}")
results = {}
for name, columns in INPUTS.items():
    results[name] = [run(columns, seed) for seed in (1, 2, 3)]
    f = np.mean([miss(p, fit) for p in results[name]])
    v = np.mean([miss(p, val) for p in results[name]])
    print(f"{name:<20}{f:>10.2f}{v:>10.2f}")
zero = np.zeros(len(y))
print(f"{'tomorrow = today':<20}{miss(zero, fit):>10.2f}{miss(zero, val):>10.2f}")

best = min(results, key=lambda n: np.mean([miss(p, val) for p in results[n]]))
print("\nPicked on validation:", best)
print(f"  test miss:             {np.mean([miss(p, test) for p in results[best]]):.2f}")
print(f"  'tomorrow = today':    {miss(zero, test):.2f}")
