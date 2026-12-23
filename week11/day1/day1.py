"""Week 11 Day 1: turn EUR/USD prices into a classification problem."""

import pandas as pd

df = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)

# The question for each day: what does TOMORROW's close do?
df["tomorrow_pips"] = df["move_pips"].shift(-1)

print("Last 4 rows")
print(df[["Close", "move_pips", "tomorrow_pips"]].tail(4).round(5))

# The newest day has no tomorrow yet, so it cannot have an answer
labelled = df.dropna(subset=["tomorrow_pips"]).copy()
labelled["target"] = (labelled["tomorrow_pips"] > 0).astype(int)  # 1 = UP

# Oldest 80% to learn from, newest 20% to test on (no shuffling)
split = int(len(labelled) * 0.8)
train, test = labelled.iloc[:split], labelled.iloc[split:]

print(f"\nRows in file: {len(df)}   rows with an answer: {len(labelled)}")
print(f"UP days in train: {train['target'].mean():.1%}")
print(f"UP days in test : {test['target'].mean():.1%}")

# Lazy baseline: always say whatever was more common in train
guess = int(train["target"].mean() >= 0.5)
right = int((test["target"] == guess).sum())
word = "UP" if guess == 1 else "DOWN"
print(
    f"\nAlways say {word}: right on {right} of {len(test)} test days ({right / len(test):.1%})"
)
