import sqlite3

DB = "data/siem_logs.db"
con = sqlite3.connect(DB)
cur = con.cursor()

print(
    "TABLES:",
    [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")],
)

print("\nSCHEMA of events:")
for col in cur.execute("PRAGMA table_info(events)"):
    print("  ", col[1], col[2])

print("\nCOUNT PER SOURCE:")
for src, n in cur.execute(
    "SELECT source, COUNT(*) FROM events GROUP BY source ORDER BY source"
):
    print(f"  {src:<10} {n:>6,}")

print("\nONE ROW per source (ids shortened):")
for (src,) in cur.execute(
    "SELECT DISTINCT source FROM events ORDER BY source"
).fetchall():
    row = cur.execute(
        "SELECT ingested_at, source, event_type, src_ip, dst_port, label, substr(details,1,110) "
        "FROM events WHERE source=? LIMIT 1",
        (src,),
    ).fetchone()
    print(" ", row)

print("\nHow many rows have an empty src_ip, per source:")
for src, n in cur.execute(
    "SELECT source, SUM(CASE WHEN src_ip IS NULL OR src_ip='' THEN 1 ELSE 0 END) FROM events GROUP BY source"
):
    print(f"  {src:<10} {n}")

con.close()
