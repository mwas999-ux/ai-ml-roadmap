"""Week 14 Day 5: turn headline tone into a EUR/USD view and combine it with price."""

import os
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
from transformers import pipeline

HOURS = 24  # how old a headline may be
CUTOFF = 0.20  # our choice, not tested

EURO = r"\b(EUR/USD|Euro|ECB|Eurozone|Lagarde)\b"
DOLLAR = r"\b(US Dollar|USD|Dollar Index|Fed|FOMC|Federal Reserve)\b|\bUS (CPI|inflation|GDP|jobs|data|payrolls)\b"
OTHER = r"\b(GBP|JPY|AUD|NZD|CAD|CHF|Pound|Sterling|Yen|Australian|Canadian|New Zealand|Franc|Yuan|Gold|Silver|Dow Jones|S&P|Nasdaq|CNY|PBOC|WTI|Oil|Bitcoin|XAU|XAG)\b"


def side(title):
    """+1: good tone lifts EUR/USD. -1: good tone lowers it. 0: not usable."""
    if "EUR/USD" in title:
        return 1
    if re.search(OTHER, title, re.IGNORECASE):
        return 0
    euro = bool(re.search(EURO, title))
    dollar = bool(re.search(DOLLAR, title))
    if euro == dollar:  # neither, or both
        return 0
    return 1 if euro else -1


now = datetime.now(timezone.utc)
df = pd.read_csv("data/headlines.csv")
when = pd.to_datetime(df["published_utc"], utc=True)
df = df[(when <= now) & (when > now - timedelta(hours=HOURS))].copy()
print(f"Headlines in the last {HOURS} hours: {len(df)}")

df["side"] = [side(t) for t in df["title"]]
used = df[df["side"] != 0].copy()
print(f"About the euro or the dollar: {len(used)}\n")

if len(used):
    finbert = pipeline("text-classification", model="ProsusAI/finbert", top_k=None)
    tones = []
    for chances in finbert(used["title"].tolist(), batch_size=8):
        p = {c["label"]: c["score"] for c in chances}
        tones.append(p["positive"] - p["negative"])
    used["tone"] = tones
    used["eurusd"] = used["tone"] * used["side"]  # flip dollar news
    for row in used.itertuples():
        print(
            f"tone {row.tone:+.2f}  side {row.side:+d}  EUR/USD {row.eurusd:+.2f}  {row.title[:60]}"
        )

score = used["eurusd"].mean() if len(used) else 0.0
view = "UP" if score > CUTOFF else "DOWN" if score < -CUTOFF else "NONE"
print(f"\nSentiment score {score:+.2f}, view: {view}")

print("\nWhat the combined signal would do:")
for price in ["UP", "DOWN"]:
    if view == "NONE":
        action = f"follow price ({price}), news says nothing"
    elif view == price:
        action = f"trade {price}, both agree"
    else:
        action = "no trade, they disagree"
    print(f"  price says {price:4} -> {action}")

# Keep a diary, so the view can be checked against what price did later
LOG = "data/sentiment_daily.csv"
row = {
    "made_utc": now.isoformat(timespec="seconds"),
    "used": len(used),
    "score": round(float(score), 3),
    "view": view,
}
pd.DataFrame([row]).to_csv(LOG, mode="a", header=not os.path.exists(LOG), index=False)
print(f"\nSaved to {LOG}")
