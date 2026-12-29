"""Week 14 Day 4: FinBERT, a model trained on financial text, takes the same exam."""

import pandas as pd
from transformers import pipeline

# The first run downloads the model (about 440 MB), later runs reuse it
finbert = pipeline("text-classification", model="ProsusAI/finbert", top_k=None)


def judge(texts):
    """For each text: the winning label, and a score = positive minus negative."""
    results = []
    for chances in finbert(list(texts), batch_size=8):
        p = {c["label"]: c["score"] for c in chances}
        results.append((max(p, key=p.get), p["positive"] - p["negative"]))
    return results


EXAM = [
    ("good", "Great news: the euro zone economy is strong and confidence is high"),
    ("good", "US unemployment falls to a record low"),
    ("bad", "US jobless claims surge"),
    ("good", "Fed signals more rate hikes"),
    ("bad", "Euro plunges as recession fears grow"),
]
print("\nPART 1: the same exam")
marks = {"right": 0, "wrong": 0, "blank": 0}
for (answer, text), (label, score) in zip(EXAM, judge(t for _, t in EXAM)):
    expected = "positive" if answer == "good" else "negative"
    mark = "blank" if label == "neutral" else "right" if label == expected else "wrong"
    marks[mark] += 1
    print(f"{mark:5} {score:+.2f}  {text}")
print(marks)

df = pd.read_csv("data/headlines_scored.csv")
results = judge(df["title"])
df["finbert_label"] = [label for label, _ in results]
df["finbert"] = [score for _, score in results]
df.to_csv("data/headlines_scored.csv", index=False)

print(f"\nPART 2: {len(df)} headlines")
print(df["finbert_label"].value_counts().to_string())

# Where do the two tools point in opposite directions?
clash = df[(df["vader"].abs() > 0.05) & (df["finbert_label"] != "neutral")]
clash = clash[(clash["vader"] > 0) != (clash["finbert"] > 0)]
print(f"\nVADER and FinBERT disagree on {len(clash)} headlines. Up to 5:")
for row in clash.head(5).itertuples():
    print(f"VADER {row.vader:+.2f}  FinBERT {row.finbert:+.2f}  {row.title[:70]}")
