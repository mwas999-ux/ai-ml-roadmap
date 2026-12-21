import json, sqlite3
from datetime import datetime, timedelta

WINDOW = timedelta(minutes=30)
TRUST = {"ids": 0.8, "malware": 0.6, "anomaly": 0.4, "phishing": 0.3}
LEVEL_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def load_alerts(db_path):
    con = sqlite3.connect(db_path)
    rows = con.execute(
        "SELECT src_ip, ingested_at, details FROM events "
        "WHERE source = 'scenario' AND src_ip IS NOT NULL AND src_ip != ''"
    ).fetchall()
    con.close()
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
    return stories


def contributions(story):
    best = {}
    for _, det, value in story:
        best[det] = max(best.get(det, 0), strength(det, value))
    return {d: TRUST[d] * c for d, c in best.items()}


def judge(story):
    contrib = contributions(story)
    total = sum(contrib.values())
    if len(contrib) < 2:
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


def alert_detail(story):
    best = {}
    for idx, (_, det, value) in enumerate(story):
        s = strength(det, value)
        if det not in best or s > best[det][1]:
            best[det] = (idx, s)
    detail = []
    for idx, (when, det, value) in enumerate(story):
        s = strength(det, value)
        detail.append(
            {
                "time": when,
                "detector": det,
                "value": value,
                "adds": TRUST[det] * s,
                "counted": best[det][0] == idx,
            }
        )
    return detail


def build_incidents(db_path):
    incidents = []
    for ip, story in split_into_stories(load_alerts(db_path)):
        level, total = judge(story)
        incidents.append(
            {
                "ip": ip,
                "level": level,
                "score": total,
                "start": story[0][0],
                "end": story[-1][0],
                "alerts": len(story),
                "path": [(w, d) for w, d, _ in story],
                "contrib": contributions(story),
                "detail": alert_detail(story),
            }
        )
    incidents.sort(key=lambda i: (LEVEL_ORDER.index(i["level"]), -i["score"]))
    return incidents
