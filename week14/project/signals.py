"""Week 14 project: does news sentiment improve the Week 13 price signal?"""

import re

import numpy as np
import pandas as pd
from transformers import pipeline

PIP, COST, CUTOFF, SUBJECT_LIMIT = 0.0001, 1.0, 0.20, 30

# Rules fixed before seeing any result
PAIR = r"EUR/?USD"
EURO = r"\b(Euro|ECB|Eurozone|Lagarde)\b"
DOLLAR = r"\b(US Dollar|USD|Dollar Index|Fed|FOMC|Federal Reserve|US (CPI|inflation|GDP|jobs|data|payrolls))\b"
OTHER = (
    r"\b(GBP|JPY|AUD|NZD|CAD|CHF|Pound|Sterling|Yen|Australian|Canadian|New Zealand|Franc|Yuan|CNY|PBOC|"
    r"Rupee|Rupiah|Peso|Ruble|Lira|Rand|Shilling|Gold|Silver|XAU|XAG|WTI|Oil|Bitcoin|Dow Jones|S&P|Nasdaq)\b"
)


def side(title):
    """The first currency or asset named is the subject. +1 euro, -1 dollar, 0 skip."""
    found = []
    for pattern, sign, flags in [
        (PAIR, 1, re.I),
        (EURO, 1, 0),
        (DOLLAR, -1, 0),
        (OTHER, 0, re.I),
    ]:
        match = re.search(pattern, title, flags)
        if match:
            found.append((match.start(), sign))
    if not found:
        return 0
    start, sign = min(found, key=lambda f: f[0])
    return sign if start <= SUBJECT_LIMIT else 0


# 1. Trading days, and the Week 13 signal decided at the previous day's close
prices = pd.read_csv("data/eurusd_mt5_d1.csv", parse_dates=["Date"]).set_index("Date")
model = pd.read_csv("data/eurusd_week13_signals.csv", parse_dates=["Date"]).set_index(
    "Date"
)["model"]
days = prices[["Open", "Close"]].copy()
days["price"] = model.reindex(days.index).shift(1)

# 2. Headlines and the latest moment each one may have appeared
news = pd.read_csv("data/headlines_gnews.csv")
news["side"] = [side(t) for t in news["title"]]
news = news[news["side"] != 0].copy()
stamp = pd.to_datetime(news["published_utc"], utc=True).dt.tz_localize(None)
rounded = (stamp.dt.minute == 0) & (stamp.dt.second == 0) & stamp.dt.hour.isin([7, 8])
news["known_by"] = stamp + pd.to_timedelta(np.where(rounded, 24, 0), unit="h")

# 3. Give each headline to the first trading day that opens after it was known.
#    A broker day opens about 3 hours before midnight UTC.
opens = days.index - pd.Timedelta(hours=3)
spot = opens.searchsorted(news["known_by"])
news = news[spot < len(days)].copy()
news["day"] = days.index[spot[spot < len(days)]]
window_start = stamp.min() + pd.Timedelta(days=2)  # skip the half-empty first days
news = news[news["day"] >= window_start]
print(f"Headlines kept by the subject filter: {len(news)}")

finbert = pipeline("text-classification", model="ProsusAI/finbert", top_k=None)
print("Scoring, this can take a few minutes...")
tones = []
for chances in finbert(news["title"].tolist(), batch_size=16, truncation=True):
    p = {c["label"]: c["score"] for c in chances}
    tones.append(p["positive"] - p["negative"])
news["eurusd"] = np.array(tones) * news["side"]

# 4. One view per trading day
days["score"] = news.groupby("day")["eurusd"].mean()
test = days.dropna(subset=["price", "score"]).copy()
test["news"] = np.select([test["score"] > CUTOFF, test["score"] < -CUTOFF], [1, -1], 0)
test["combined"] = np.where(test["news"] == -test["price"], 0, test["price"])
move = (test["Close"] - test["Open"]) / PIP


def result(signal):
    traded = signal != 0
    pips = signal[traded] * move[traded] - COST
    right = int((signal[traded] * move[traded] > 0).sum())
    return {
        "trades": int(traded.sum()),
        "right": right,
        "win_%": round(right / max(traded.sum(), 1) * 100, 1),
        "pips": round(float(pips.sum())),
    }


table = pd.DataFrame(
    {
        "Price alone": result(test["price"]),
        "Price + news veto": result(test["combined"]),
        "News alone": result(test["news"]),
    }
).T.astype({"trades": int, "right": int, "pips": int})

# Luck check: skip the same number of days at random, 10,000 times
skipped = int((test["combined"] == 0).sum())
each = (test["price"] * move - COST).to_numpy()
rng = np.random.default_rng(42)
real = (test["combined"] * move - COST)[test["combined"] != 0].sum()
as_good = sum(
    rng.choice(each, len(each) - skipped, replace=False).sum() >= real
    for _ in range(10_000)
)

period = f"{test.index[0].date()} to {test.index[-1].date()}"
report = (
    f"Test days: {len(test)} ({period}), cost {COST} pip per trade\n\n"
    f"{table.to_string()}\n\n"
    f"Days vetoed by news: {skipped}\n"
    f"Random vetoes did as well: {as_good} of 10,000"
)
print("\n" + report)

test.to_csv("data/sentiment_by_day.csv")
with open("week14/project/README.md", "w", encoding="utf-8") as f:
    f.write(
        "# Week 14: sentiment-enhanced EUR/USD signal\n\n```\n" + report + "\n```\n\n"
        "## Method\nGoogle News headlines, main-subject filter, FinBERT, dollar news flipped. "
        "Price signal is the Week 13 walk-forward XGBoost model.\n\n"
        "## Limits\n- Small sample, about 3 months.\n- Many headlines have a date but no real time, "
        "so they are used a day late.\n- Broker day opening time is assumed.\n"
        "- Headline sources differ from the live FXStreet collector.\n"
        "- FinBERT judges tone, not currency direction, and makes mistakes.\n"
        "- Study project, not trading advice.\n"
    )
print("\nWrote week14/project/README.md")
