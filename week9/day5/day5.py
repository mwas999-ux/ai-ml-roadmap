import json, sqlite3
from datetime import datetime, timedelta

DB = "data/siem_logs.db"
WINDOW = timedelta(minutes=30)
TRUST = {"ids": 0.8, "malware": 0.6, "anomaly": 0.4, "phishing": 0.3}


def load_alerts(con):
    rows = con.execute(
        "SELECT src_ip, ingested_at, details FROM events "
        "WHERE source = 'scenario' AND src_ip IS NOT NULL AND src_ip != ''"
    ).fetchall()
    alerts = []
    for ip, when, raw in rows:
        d = json.loads(raw)
        det = d["detector"]
        if det == "anomaly":
            value = d["recon_error"] / d["threshold"]
        else:
            value = d["confidence"]
        alerts.append((ip, datetime.fromisoformat(when), det, float(value)))
    return alerts


def strength(det, value):
    return min(1.0, value / 3) if det == "anomaly" else value


def split_into_stories(alerts):
    by_ip = {}
    for ip, when, det, value in alerts:
        by_ip.setdefault(ip, []).append((when, det, value))
    stories = []
    for ip, items in by_ip.items():
        items.sort()
        current = [items[0]]
        for prev, nxt in zip(items, items[1:]):
            if nxt[0] - prev[0] > WINDOW:
                stories.append((ip, current))
                current = []
            current.append(nxt)
        stories.append((ip, current))
    return sorted(stories, key=lambda s: (s[0], s[1][0][0]))


def judge(story):
    best = {}
    for _, det, value in story:
        best[det] = max(best.get(det, 0), strength(det, value))
    total = sum(TRUST[d] * c for d, c in best.items())
    if len(best) < 2:
        level = "LOW"
    elif total >= 1.2:
        level = "CRITICAL"
    elif total >= 0.6:
        level = "HIGH"
    elif total >= 0.3:
        level = "MEDIUM"
    else:
        level = "LOW"
    return level, total


# what we DESIGNED (used only for checking, never by the engine)
# .11: malware then phishing is HIGH on purpose (decision: order is ignored,
# two detectors on one host within 30 minutes deserve an analyst's eyes)
EXPECTED = {
    "10.20.0.7": ["CRITICAL"],
    "10.20.0.15": ["LOW"],
    "10.20.0.21": ["HIGH"],
    "10.20.0.22": ["MEDIUM"],
    "10.20.0.23": ["LOW"],
    "10.20.0.9": ["LOW", "LOW"],
    "10.20.0.11": ["HIGH"],
}

con = sqlite3.connect(DB)
alerts = load_alerts(con)
con.close()
print("alerts loaded:", len(alerts))

stories = split_into_stories(alerts)
print("incidents:", len(stories), "\n")

got = {}
for ip, story in stories:
    level, total = judge(story)
    got.setdefault(ip, []).append(level)
    path = " -> ".join(f"{w:%H:%M} {d}" for w, d, _ in story)
    print(f"{ip:<12} {level:<9} {total:.2f}  {path}")

print("\nCheck against the design:")
for ip in sorted(EXPECTED):
    status = "MATCH" if got.get(ip) == EXPECTED[ip] else "DIFFERS"
    print(f"  {ip:<12} expected {EXPECTED[ip]}  got {got.get(ip)}  {status}")
