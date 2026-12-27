"""Week 12 Day 2: windowing. Cut the days into sequences an LSTM can read."""

import numpy as np
import pandas as pd


def make_windows(values, size):
    """X = `size` days in a row, y = the day right after them."""
    X, y = [], []
    for end in range(size, len(values)):
        X.append(values[end - size : end])  # days before `end`
        y.append(values[end])  # day `end` itself
    X = np.array(X).reshape(-1, size, 1)  # (samples, days, features)
    return X, np.array(y)


# Part 1: tiny example you can check by eye
X, y = make_windows([10, 20, 30, 40, 50, 60], size=3)
print("TOY")
for window, answer in zip(X, y):
    print(window.ravel(), "->", answer)

# Part 2: your EUR/USD daily moves
df = pd.read_csv("data/eurusd_features.csv", index_col=0)
moves = df["move_pips"].dropna()

SIZE = 20  # our choice: about one month of trading days
X, y = make_windows(moves.values, SIZE)

split = int(len(X) * 0.8)  # oldest 80% train, newest 20% test
X_train, X_test = X[:split], X[split:]
y_train, y_test = y[:split], y[split:]

print("\nREAL DATA")
print("days of moves:", len(moves))
print("X shape:", X.shape, " y shape:", y.shape)
print("train:", len(X_train), " test:", len(X_test))
print("first answer date:", moves.index[SIZE])
print("first test date:  ", moves.index[SIZE + split])
print("last 3 days of window 1:", X[0, -3:, 0].round(1))
print("answer 1:", round(float(y[0]), 1))
print("last 3 days of window 2:", X[1, -3:, 0].round(1))
