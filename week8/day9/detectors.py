import json
import random
import sqlite3
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

from siem_shared import email_text, malware_feats

DB = "data/siem_logs.db"
NOV = "data/ember/subset_later.jsonl"
SA = "data/phishing/SpamAssasin.csv"
MIN_CONF = 0.5
N_ROWS = 3000
SIM_POOL = [f"10.20.0.{i}" for i in range(1, 21)]

MITRE = {
    "malware": {
        "tactic": "Execution",
        "technique": "T1204 User Execution",
        "next_step": "Isolate the host and check the file hash",
    },
    "phishing": {
        "tactic": "Initial Access",
        "technique": "T1566 Phishing",
        "next_step": "Quarantine the email and check who clicked",
    },
}


def now():
    return datetime.now().replace(microsecond=0).isoformat()


def write_rows(source, rows):
    """Delete ONLY this source's rows, then insert. Never touches other sources."""
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("DELETE FROM events WHERE source=?", (source,))
    cur.executemany(
        "INSERT INTO events (ingested_at, source, event_type, src_ip, dst_port, label, details) "
        "VALUES (?,?,?,?,?,?,?)",
        rows,
    )
    con.commit()
    con.close()


def threshold_table(name, y, conf):
    pos, neg = y == 1, y == 0
    print(f"\n{name}: confidence cutoff vs misses and false alarms")
    print(
        f"  {'cutoff':>6} {'alerts':>7} {'real':>6} {'missed/10k':>11} {'false alarms/10k':>17}"
    )
    for t in [0.5, 0.7, 0.9]:
        pred = conf >= t
        alerts = int(pred.sum())
        real = int((pred & pos).sum())
        missed = ((~pred) & pos).sum() / pos.sum() * 10000
        fa = (pred & neg).sum() / neg.sum() * 10000
        print(f"  {t:>6} {alerts:>7,} {real:>6,} {missed:>11.0f} {fa:>17.0f}")


def make_rows(kind, event_type, label, idx, conf, extras, rng):
    rows = []
    m = MITRE[kind]
    for i in idx:
        details = {
            "confidence": round(float(conf[i]), 4),
            "tactic": m["tactic"],
            "technique": m["technique"],
            "next_step": m["next_step"],
            "mitre_verified": False,
            "src_ip_simulated": True,
            "lab_truth": int(extras["truth"][i]),
        }
        details.update(extras["info"][i])
        rows.append(
            (
                now(),
                kind,
                event_type,
                rng.choice(SIM_POOL),
                None,
                label,
                json.dumps(details),
            )
        )
    return rows


# ---------------- MALWARE (Component 3) ----------------
class MalwareDetector:
    def __init__(self, path="data/malware_rf.joblib"):
        d = joblib.load(path)
        self.model, self.features = d["model"], d["features"]

    def score(self, feature_rows):
        X = pd.DataFrame(feature_rows)[self.features]
        return self.model.predict_proba(X)[:, 1]


rows_feat, truth, info = [], [], []
with open(NOV, "r", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        if r.get("label") not in (0, 1):
            continue
        rows_feat.append(malware_feats(r))
        truth.append(r["label"])
        info.append(
            {
                "sha256": str(r.get("sha256", ""))[:16],
                "appeared": str(r.get("appeared", "")),
            }
        )
        if len(rows_feat) >= N_ROWS:
            break

y_m = np.array(truth)
conf_m = MalwareDetector().score(rows_feat)
threshold_table("MALWARE (Nov 2018 rows)", y_m, conf_m)

rng = random.Random(42)
idx = [i for i in range(len(conf_m)) if conf_m[i] >= MIN_CONF]
rows = make_rows(
    "malware",
    "malware_suspected",
    "malware",
    idx,
    conf_m,
    {"truth": y_m, "info": info},
    rng,
)
write_rows("malware", rows)
print(f"\nWrote {len(rows):,} malware alerts at cutoff {MIN_CONF}")


# ---------------- PHISHING (Component 4) ----------------
class PhishingDetector:
    def __init__(self, path="data/phishing_lr.joblib"):
        d = joblib.load(path)
        self.model, self.vec = d["model"], d["vectorizer"]

    def score(self, texts):
        return self.model.predict_proba(self.vec.transform(texts))[:, 1]


df = pd.read_csv(SA)
df["label"] = pd.to_numeric(df["label"], errors="coerce")
df = (
    df.dropna(subset=["label"]).sample(n=N_ROWS, random_state=42).reset_index(drop=True)
)
texts = [
    email_text(s, b) for s, b in zip(df["subject"].fillna(""), df["body"].fillna(""))
]
y_p = df["label"].astype(int).values
conf_p = PhishingDetector().score(texts)
threshold_table("PHISHING (SpamAssassin sample, spam used as proxy)", y_p, conf_p)

info_p = [
    {"subject": str(s)[:60], "note": "spam-trained proxy, weak on new sources"}
    for s in df["subject"].fillna("")
]
idx = [i for i in range(len(conf_p)) if conf_p[i] >= MIN_CONF]
rows = make_rows(
    "phishing",
    "phishing_suspected",
    "phishing_suspected",
    idx,
    conf_p,
    {"truth": y_p, "info": info_p},
    rng,
)
write_rows("phishing", rows)
print(f"\nWrote {len(rows):,} phishing alerts at cutoff {MIN_CONF}")

# ---------------- CHECK THE TABLE ----------------
con = sqlite3.connect(DB)
print("\nCOUNT PER SOURCE NOW:")
for src, n in con.execute(
    "SELECT source, COUNT(*) FROM events GROUP BY source ORDER BY source"
):
    print(f"  {src:<10} {n:>6,}")
print("\nONE ROW of each new source:")
for src in ["malware", "phishing"]:
    print(
        " ",
        con.execute(
            "SELECT ingested_at, source, event_type, src_ip, dst_port, label, substr(details,1,150) "
            "FROM events WHERE source=? LIMIT 1",
            (src,),
        ).fetchone(),
    )
con.close()
