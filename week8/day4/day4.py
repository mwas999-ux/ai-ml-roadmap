import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

JAN = "data/ember/subset_raw.jsonl"
NOV = "data/ember/subset_later.jsonl"


def feats(r):
    g = r.get("general", {}) or {}
    secs = (r.get("section", {}) or {}).get("sections", []) or []
    ents = [s.get("entropy", 0.0) for s in secs] or [0.0]
    imps = r.get("imports", {}) or {}
    st = r.get("strings", {}) or {}
    size = g.get("size", 0)
    vsize = g.get("vsize", 0)
    return {
        "size": size,
        "vsize": vsize,
        "vsize_over_size": vsize / size if size else 0,
        "has_debug": g.get("has_debug", 0),
        "exports": g.get("exports", 0),
        "imports": g.get("imports", 0),
        "has_relocations": g.get("has_relocations", 0),
        "has_resources": g.get("has_resources", 0),
        "has_signature": g.get("has_signature", 0),
        "has_tls": g.get("has_tls", 0),
        "symbols": g.get("symbols", 0),
        "n_sections": len(secs),
        "max_sec_entropy": max(ents),
        "mean_sec_entropy": float(np.mean(ents)),
        "min_sec_entropy": min(ents),
        "n_dlls": len(imps),
        "n_funcs": sum(len(v) for v in imps.values()),
        "str_num": st.get("numstrings", 0),
        "str_avlen": st.get("avlength", 0),
        "str_printables": st.get("printables", 0),
        "str_entropy": st.get("entropy", 0),
        "str_paths": st.get("paths", 0),
        "str_urls": st.get("urls", 0),
        "str_registry": st.get("registry", 0),
        "str_MZ": st.get("MZ", 0),
    }


def load(path, keep_unlabeled=False):
    rows, labels, missing_strings = [], [], 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            lab = r.get("label")
            if lab not in (0, 1) and not keep_unlabeled:
                continue
            if not r.get("strings"):
                missing_strings += 1
            rows.append(feats(r))
            labels.append(lab)
    print(
        f"{path}: {len(rows):,} labeled rows, rows with no 'strings' block: {missing_strings}"
    )
    return pd.DataFrame(rows), np.array(labels)


def scorecard(name, model, X, y):
    pred = model.predict(X)
    mal = y == 1
    ben = y == 0
    missed = ((pred == 0) & mal).sum() / mal.sum() * 10000
    false_alarms = ((pred == 1) & ben).sum() / ben.sum() * 10000
    acc = (pred == y).mean()
    print(
        f"  {name:<34} acc {acc:.3f} | missed per 10k malware {missed:7.0f} | false alarms per 10k benign {false_alarms:7.0f}"
    )
    return missed, false_alarms


t0 = time.time()
X_jan, y_jan = load(JAN)
X_nov, y_nov = load(NOV)
print(f"Jan: benign {(y_jan == 0).sum():,}, malware {(y_jan == 1).sum():,}")
print(f"Nov: benign {(y_nov == 0).sum():,}, malware {(y_nov == 1).sum():,}\n")

# Flattering exam: shuffle January, 70/30
Xa, Xb, ya, yb = train_test_split(
    X_jan, y_jan, test_size=0.3, stratify=y_jan, random_state=42
)

models = {
    "RandomForest": RandomForestClassifier(
        n_estimators=200, n_jobs=-1, random_state=42
    ),
    "XGBoost": XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1, n_jobs=-1, random_state=42
    ),
}

fitted = {}
print("EXAM 1: shuffled January split (flattering)")
for name, m in models.items():
    m.fit(Xa, ya)
    scorecard(name + " (Jan->Jan)", m, Xb, yb)

print("\nEXAM 2: train on ALL January, test on November (honest)")
for name, m in models.items():
    m.fit(X_jan, y_jan)
    fitted[name] = m
    scorecard(name + " (Jan->Nov)", m, X_nov, y_nov)

# Top features from the honest XGBoost model
imp = pd.Series(
    fitted["XGBoost"].feature_importances_, index=X_jan.columns
).sort_values(ascending=False)
print("\nTop 8 XGBoost features (trained on Jan):")
print(imp.head(8).round(3).to_string())

joblib.dump(
    {"model": fitted["XGBoost"], "features": list(X_jan.columns)},
    "data/malware_xgb.joblib",
)
print(f"\nSaved data/malware_xgb.joblib. Total time {time.time() - t0:.0f}s")
