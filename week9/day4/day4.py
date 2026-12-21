import json, os, shutil, sqlite3
from datetime import datetime

DB = "data/siem_logs.db"
BACKUP = "data/siem_logs.pre_week9.db"
DAY = "2026-12-21"

if not os.path.exists(BACKUP):
    shutil.copy(DB, BACKUP)
    print("backup made:", BACKUP)
else:
    print("backup already exists:", BACKUP)


def ts(hhmm):
    return datetime.strptime(f"{DAY} {hhmm}", "%Y-%m-%d %H:%M").isoformat()


# (ip, detector, time, value, scenario)  value = confidence, or ratio for anomaly
SCENARIOS = [
    ("10.20.0.7", "phishing", "09:00", 0.60, "full_attack"),
    ("10.20.0.7", "malware", "09:10", 0.90, "full_attack"),
    ("10.20.0.7", "anomaly", "09:20", 3.0, "full_attack"),
    ("10.20.0.7", "ids", "09:25", 0.95, "full_attack"),
    ("10.20.0.15", "phishing", "09:05", 0.55, "decoy"),
    ("10.20.0.21", "phishing", "09:00", 0.95, "two_source_high"),
    ("10.20.0.21", "malware", "09:10", 0.55, "two_source_high"),
    ("10.20.0.22", "phishing", "09:00", 0.51, "weak_pair"),
    ("10.20.0.22", "anomaly", "09:10", 1.5, "weak_pair"),
    ("10.20.0.23", "ids", "09:00", 0.99, "single_strong"),
    ("10.20.0.9", "phishing", "09:00", 0.60, "too_far_apart"),
    ("10.20.0.9", "malware", "14:00", 0.90, "too_far_apart"),
    ("10.20.0.11", "malware", "09:00", 0.90, "wrong_order"),
    ("10.20.0.11", "phishing", "09:10", 0.60, "wrong_order"),
]

EVENT_TYPE = {
    "phishing": "phishing_suspected",
    "malware": "malware_suspected",
    "ids": "DoS Hulk",
    "anomaly": "flow_anomaly",
}
DST_PORT = {"ids": 80}

con = sqlite3.connect(DB)


def counts():
    return dict(
        con.execute("SELECT source, COUNT(*) FROM events GROUP BY source").fetchall()
    )


before = counts()
before.pop("scenario", None)

con.execute("DELETE FROM events WHERE source = 'scenario'")
for ip, det, when, value, name in SCENARIOS:
    details = {"detector": det, "scenario": name, "simulated": True}
    if det == "anomaly":
        details.update({"recon_error": round(value * 0.05, 4), "threshold": 0.05})
    else:
        details["confidence"] = float(value)
    con.execute(
        "INSERT INTO events (ingested_at, source, event_type, src_ip, dst_port, label, details) "
        "VALUES (?, 'scenario', ?, ?, ?, ?, ?)",
        (
            ts(when),
            EVENT_TYPE[det],
            ip,
            DST_PORT.get(det),
            EVENT_TYPE[det],
            json.dumps(details),
        ),
    )
con.commit()

after = counts()
scenario_n = after.pop("scenario", 0)
print("scenario rows:", scenario_n)
for src in sorted(after):
    print(f"  {src:<10}{after[src]:>6}")

assert before == after, "A real source changed! Restore from the backup."
print("OK: all real sources unchanged.")
con.close()
