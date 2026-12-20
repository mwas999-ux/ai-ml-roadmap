import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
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


def load(path):
    rows, labels = [], []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("label") not in (0, 1):
                continue
            rows.append(feats(r))
            labels.append(r["label"])
    return pd.DataFrame(rows), np.array(labels)


def scorecard(name, model, X, y):
    pred = model.predict(X)
    mal, ben = y == 1, y == 0
    missed = ((pred == 0) & mal).sum() / mal.sum() * 10000
    fa = ((pred == 1) & ben).sum() / ben.sum() * 10000
    print(
        f"  {name:<30} acc {(pred == y).mean():.3f} | missed/10k {missed:6.0f} | false alarms/10k {fa:6.0f}"
    )


X_jan, y_jan = load(JAN)
X_nov, y_nov = load(NOV)

print("CHECK 1: share of files with has_tls = 1")
print(f"  {'':<10}{'benign':>10}{'malware':>10}")
for name, X, y in [("Jan", X_jan, y_jan), ("Nov", X_nov, y_nov)]:
    b = X.loc[y == 0, "has_tls"].mean()
    m = X.loc[y == 1, "has_tls"].mean()
    print(f"  {name:<10}{b:>10.1%}{m:>10.1%}")

print("\nCHECK 2: train on Jan, test on Nov, with and without has_tls")
for label, cols in [
    ("WITH has_tls", list(X_jan.columns)),
    ("WITHOUT has_tls", [c for c in X_jan.columns if c != "has_tls"]),
]:
    print(label)
    rf = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42).fit(
        X_jan[cols], y_jan
    )
    xg = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1, n_jobs=-1, random_state=42
    ).fit(X_jan[cols], y_jan)
    scorecard("RandomForest (Jan->Nov)", rf, X_nov[cols], y_nov)
    scorecard("XGBoost (Jan->Nov)", xg, X_nov[cols], y_nov)
