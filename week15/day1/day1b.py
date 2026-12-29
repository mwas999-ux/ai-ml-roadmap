import numpy as np
import pandas as pd
from tensorflow import keras

WINDOW = 20  # days of moves the LSTM looks at
BLOCK = 135  # retrain after this many days

prices = pd.read_csv("data/eurusd_mt5_d1.csv")
xgb = pd.read_csv("data/eurusd_week13_signals.csv")
moves = (prices["Close"].diff() * 10000).to_numpy()
position = {date: i for i, date in enumerate(prices["Date"])}
days = [position[d] for d in xgb["Date"]]

keras.utils.set_random_seed(42)
preds = []

for start in range(0, len(days), BLOCK):
    block = days[start : start + BLOCK]
    first = block[0]
    scale = np.std(moves[1 : first + 1])  # past only

    def windows(ids):
        X = np.array([moves[i - WINDOW + 1 : i + 1] for i in ids]) / scale
        return X.reshape(len(ids), WINDOW, 1)

    train = list(range(WINDOW, first))
    y = np.array([moves[i + 1] for i in train]) / scale

    model = keras.Sequential(
        [
            keras.layers.Input(shape=(WINDOW, 1)),
            keras.layers.LSTM(16),
            keras.layers.Dense(1),
        ]
    )
    model.compile(optimizer="adam", loss="mae")
    model.fit(windows(train), y, epochs=20, batch_size=32, verbose=0)

    preds.extend(model.predict(windows(block), verbose=0).ravel() * scale)
    print("done", len(preds), "of", len(days))

out = pd.DataFrame({"Date": xgb["Date"], "lstm_pips": preds})
out["lstm"] = np.where(out["lstm_pips"] > 0, 1, -1)
out.to_csv("data/eurusd_week15_lstm.csv", index=False)

went_up = xgb["target"] == 1
print("\nDays:", len(out))
print("LSTM said UP:", (out["lstm"] == 1).sum())
for name, vote in [
    ("LSTM", out["lstm"]),
    ("XGBoost", xgb["model"]),
    ("Lazy", xgb["lazy"]),
]:
    right = ((vote == 1) == went_up).sum()
    print(f"{name:8} right: {right}  ({right / len(out):.1%})")
