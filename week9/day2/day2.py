import sqlite3, json

con = sqlite3.connect("data/siem_logs.db")

for source in ["phishing", "malware", "ids", "anomaly"]:
    row = con.execute(
        "SELECT ingested_at, source, event_type, src_ip, dst_port, label, details "
        "FROM events WHERE source = ? LIMIT 1",
        (source,),
    ).fetchone()
    print(f"--- {source} ---")
    for name, val in zip(
        ["ingested_at", "source", "event_type", "src_ip", "dst_port", "label"], row[:6]
    ):
        print(f"  {name:<12}{val!r}")
    details = json.loads(row[6])
    print("  details keys:", sorted(details.keys()))

con.close()
