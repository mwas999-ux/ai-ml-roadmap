import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

CEAS = "data/phishing/CEAS_08.csv"
SA = "data/phishing/SpamAssasin.csv"


def load(path):
    df = pd.read_csv(path)
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df.dropna(subset=["label"]).reset_index(drop=True)
    df["subject"] = df["subject"].fillna("").astype(str)
    df["body"] = df["body"].fillna("").astype(str).str[:3000]
    return df


def clean(text):
    """Remove clues that identify the DATA SOURCE, not spam."""
    t = text.lower()
    t = re.sub(
        r"https?://\S+|www\.\S+", " URLTOKEN ", t
    )  # keep 'there was a link', drop the domain
    t = re.sub(r"\S+@\S+", " ", t)  # email addresses
    t = re.sub(
        r"\b(date|from|to|cc|subject|sent|received|message-id)\s*:", " ", t
    )  # header labels
    return t


def scorecard(name, y, pred):
    spam, ham = y == 1, y == 0
    missed = ((pred == 0) & spam).sum() / spam.sum() * 10000
    fa = ((pred == 1) & ham).sum() / ham.sum() * 10000
    print(
        f"  {name:<44} acc {(pred == y).mean():.3f} | missed/10k {missed:6.0f} | false alarms/10k {fa:6.0f}"
    )


c, s = load(CEAS), load(SA)
y_c, y_s = c["label"].astype(int).values, s["label"].astype(int).values

variants = {
    "V0 baseline (subject + body)": (lambda d: d["subject"] + " " + d["body"], {}),
    "V1 letters only (no numbers like 2007)": (
        lambda d: d["subject"] + " " + d["body"],
        {"token_pattern": r"(?u)\b[a-zA-Z]{3,}\b"},
    ),
    "V2 V1 + cleaned (urls, emails, headers)": (
        lambda d: (d["subject"] + " " + d["body"]).map(clean),
        {"token_pattern": r"(?u)\b[a-zA-Z]{3,}\b"},
    ),
    "V3 V2 but SUBJECT only": (
        lambda d: d["subject"].map(clean),
        {"token_pattern": r"(?u)\b[a-zA-Z]{3,}\b"},
    ),
}

print("Train on ALL CEAS, test on SpamAssassin (honest exam)")
best = None
for name, (make_text, kw) in variants.items():
    vec = TfidfVectorizer(max_features=20000, stop_words="english", min_df=3, **kw)
    A = vec.fit_transform(make_text(c))
    lr = LogisticRegression(max_iter=1000).fit(A, y_c)
    pred = lr.predict(vec.transform(make_text(s)))
    scorecard(name, y_s, pred)
    if name.startswith("V2"):
        best = (vec, lr, pred)

# What does V2 still miss? Look at 8 missed spam subjects.
vec, lr, pred = best
missed = s[(y_s == 1) & (pred == 0)]
print("\nSample of spam that V2 still MISSES (subjects):")
for subj in missed["subject"].head(8):
    print("  -", subj[:70])

names = np.array(vec.get_feature_names_out())
order = np.argsort(lr.coef_[0])
print("\nV2 top words toward SPAM  :", list(names[order[-10:][::-1]]))
print("V2 top words toward NORMAL:", list(names[order[:10]]))
