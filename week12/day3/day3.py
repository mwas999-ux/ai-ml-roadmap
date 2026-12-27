"""Week 12 Day 3: first LSTM in Keras. Predict tomorrow's move in pips.
Predicted close = today's close + predicted move."""

import numpy as np
import pandas as pd
from tensorflow import keras

keras.utils.set_random_seed(42)  # makes reruns come out close to the same
SIZE = 20

moves = (
    pd.read_csv("data/eurusd_features.csv", index_col=0)["move_pips"].dropna().values
)

X, y = [], []
for end in range(SIZE, len(moves)):
    X.append(moves[end - SIZE : end])
    y.append(moves[end])
X = np.array(X).reshape(-1, SIZE, 1)
y = np.array(y)

split = int(len(X) * 0.8)

# Scale using TRAINING days only, so the test days stay unseen
scale = y[:split].std()
X_scaled, y_scaled = X / scale, y / scale

model = keras.Sequential(
    [
        keras.layers.Input(shape=(SIZE, 1)),
        keras.layers.LSTM(16),  # 16 memory cells
        keras.layers.Dense(1),  # one number out: tomorrow's move
    ]
)
model.compile(optimizer="adam", loss="mse")
model.summary()
model.fit(X_scaled[:split], y_scaled[:split], epochs=20, batch_size=32, verbose=2)

pred = model.predict(X_scaled, verbose=0).ravel() * scale  # back to pips


def report(name, part):
    actual, guess = y[part], pred[part]
    print(f"\n{name}: {len(actual)} days")
    print(f"  LSTM average miss:             {np.abs(actual - guess).mean():.2f} pips")
    print(f"  'tomorrow = today' avg miss:   {np.abs(actual).mean():.2f} pips")
    print(
        f"  direction right:               {(np.sign(guess) == np.sign(actual)).sum()} of {len(actual)}"
    )
    print(f"  days it said UP:               {(guess > 0).sum()}")
    print(f"  typical size of its guess:     {np.abs(guess).mean():.2f} pips")


report("TRAIN", slice(0, split))
report("TEST", slice(split, None))
