"""Week 14 Day 3: score headlines with two general-purpose sentiment tools."""

import pandas as pd
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

vader = SentimentIntensityAnalyzer()


def scores(text):
    """Both scores run from -1 (negative) to +1 (positive)."""
    return (
        vader.polarity_scores(text)["compound"],
        TextBlob(text).sentiment.polarity,
    )


# Part 1: an exam. We wrote these, so we know the right answers.
EXAM = [
    ("good", "Great news: the euro zone economy is strong and confidence is high"),
    ("good", "US unemployment falls to a record low"),
    ("bad", "US jobless claims surge"),
    ("good", "Fed signals more rate hikes"),
    ("bad", "Euro plunges as recession fears grow"),
]
print("PART 1: exam (first word = good or bad for the economy or currency named)")
for answer, text in EXAM:
    v, t = scores(text)
    print(f"{answer:5} VADER {v:+.2f}  TextBlob {t:+.2f}  {text}")

# Part 2: your real headlines
df = pd.read_csv("data/headlines.csv")
df[["vader", "textblob"]] = [scores(title) for title in df["title"]]
df.to_csv("data/headlines_scored.csv", index=False)

print(f"\nPART 2: {len(df)} real headlines")
for name in ["vader", "textblob"]:
    s = df[name]
    print(
        f"{name:9} positive {(s > 0.05).sum():3}  "
        f"negative {(s < -0.05).sum():3}  neutral {(s.abs() <= 0.05).sum():3}"
    )

both = df[(df["vader"].abs() > 0.05) & (df["textblob"].abs() > 0.05)]
agree = ((both["vader"] > 0) == (both["textblob"] > 0)).sum()
print(f"Both took a side on {len(both)}; same side on {agree}")

ranked = df.sort_values("vader")
ends = [("Most negative", ranked.head(3)), ("Most positive", ranked.tail(3)[::-1])]
for label, part in ends:
    print(f"\n{label} (VADER):")
    for row in part.itertuples():
        print(f"{row.vader:+.2f}  {row.title[:75]}")
