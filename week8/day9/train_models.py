import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from siem_shared import TOKEN_PATTERN, email_text, malware_feats

JAN = "data/ember/subset_raw.jsonl"
NOV = "data/ember/subset_later.jsonl"
CEAS = "data/phishing/CEAS_08.csv"
SA = "data/phishing/SpamAssasin.csv"


def scorecard(name, y, pred, pos_name):
    pos, neg = y == 1, y == 0
    missed = ((pred == 0) & pos).sum() / pos.sum() * 10000
    fa = ((pred == 1) & neg).sum() / neg.sum() * 10000
    print(
        f"  {name:<36} acc {(pred == y).mean():.3f} | missed {pos_name}/10k {missed:6.0f} | false alarms/10k {fa:6.0f}"
    )


# ---------- MALWARE ----------
def load_ember(path):
    rows, labels = [], []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("label") not in (0, 1):
                continue
            rows.append(malware_feats(r))
            labels.append(r["label"])
    return pd.DataFrame(rows), np.array(labels)


Xj, yj = load_ember(JAN)
Xn, yn = load_ember(NOV)
rf = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42).fit(Xj, yj)
print("MALWARE model (RandomForest, no has_tls, trained on Jan 2018 only)")
scorecard("saved model on Nov 2018", yn, rf.predict(Xn), "malware")
joblib.dump(
    {
        "model": rf,
        "features": list(Xj.columns),
        "trained_on": "EMBER subset 2018-01, labeled rows only",
    },
    "data/malware_rf.joblib",
    compress=3,
)


# ---------- PHISHING ----------
def load_mail(path):
    df = pd.read_csv(path)
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df.dropna(subset=["label"]).reset_index(drop=True)
    text = [
        email_text(s, b)
        for s, b in zip(df["subject"].fillna(""), df["body"].fillna(""))
    ]
    return text, df["label"].astype(int).values


Tc, yc = load_mail(CEAS)
Ts, ys = load_mail(SA)
vec = TfidfVectorizer(
    max_features=20000, stop_words="english", min_df=3, token_pattern=TOKEN_PATTERN
)
lr = LogisticRegression(max_iter=1000).fit(vec.fit_transform(Tc), yc)
print("\nPHISHING model (TF-IDF + LogReg, V2 recipe, trained on all of CEAS_08)")
scorecard("saved model on SpamAssassin", ys, lr.predict(vec.transform(Ts)), "spam")
joblib.dump(
    {
        "model": lr,
        "vectorizer": vec,
        "trained_on": "CEAS_08 (spam proxy), cleaned text",
    },
    "data/phishing_lr.joblib",
    compress=3,
)

print("\nSaved files:")
for p in ["data/malware_rf.joblib", "data/phishing_lr.joblib"]:
    print(f"  {p}  {os.path.getsize(p) / 1e6:.1f} MB")
