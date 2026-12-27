"""Week 12 Day 4: tuning. Pick settings on VALIDATION days, open TEST once."""

import numpy as np
import pandas as pd
from tensorflow import keras

SIZE = 20
moves = (
    pd.read_csv("data/eurusd_features.csv", index_col=0)["move_pips"].dropna().values
)
X = np.array([moves[e - SIZE : e] for e in range(SIZE, len(moves))]).reshape(
    -1, SIZE, 1
)
y = moves[SIZE:]

test_start = int(len(X) * 0.8)  # same test days as Day 3
val_start = int(test_start * 0.8)  # last 20% of training = validation
scale = y[:val_start].std()  # from the fitting days only
Xs, ys = X / scale, y / scale

#            name                 cells per layer, dropout, epochs
SETTINGS = [
    ("A day-3 model", [16], 0.0, 20),
    ("B train longer", [16], 0.0, 100),
    ("C bigger", [64], 0.0, 100),
    ("D 2 layers+dropout", [32, 16], 0.2, 50),
]


def run(cells, dropout, epochs, seed):
    keras.backend.clear_session()
    keras.utils.set_random_seed(seed)
    model = keras.Sequential([keras.layers.Input(shape=(SIZE, 1))])
    for i, n in enumerate(cells):
        model.add(keras.layers.LSTM(n, return_sequences=i < len(cells) - 1))
        model.add(keras.layers.Dropout(dropout))
    model.add(keras.layers.Dense(1))
    model.compile(optimizer="adam", loss="mse")
    model.fit(Xs[:val_start], ys[:val_start], epochs=epochs, batch_size=32, verbose=0)
    return model.predict(Xs, verbose=0).ravel() * scale


def miss(pred, part):
    return np.abs(y[part] - pred[part]).mean()


fit, val, test = (
    slice(0, val_start),
    slice(val_start, test_start),
    slice(test_start, None),
)
zero = np.zeros(len(y))  # 'tomorrow = today'

print(
    f"fit {val_start} days, validation {test_start - val_start}, test {len(y) - test_start}\n"
)
print(f"{'setting':<20}{'fit miss':>10}{'val miss':>10}")
results = {}
for name, cells, dropout, epochs in SETTINGS:
    preds = [run(cells, dropout, epochs, seed) for seed in (1, 2, 3)]
    results[name] = preds
    f = np.mean([miss(p, fit) for p in preds])
    v = np.mean([miss(p, val) for p in preds])
    print(f"{name:<20}{f:>10.2f}{v:>10.2f}")
print(f"{'tomorrow = today':<20}{miss(zero, fit):>10.2f}{miss(zero, val):>10.2f}")

best = min(results, key=lambda n: np.mean([miss(p, val) for p in results[n]]))
print("\nPicked on validation:", best)
print(f"  test miss:             {np.mean([miss(p, test) for p in results[best]]):.2f}")
print(f"  'tomorrow = today':    {miss(zero, test):.2f}")
