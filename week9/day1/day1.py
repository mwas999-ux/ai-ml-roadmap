import sqlite3

con = sqlite3.connect("data/siem_logs.db")

rows = con.execute("""
    SELECT source,
           COUNT(*) AS total,
           SUM(CASE WHEN src_ip IS NULL OR src_ip = '' THEN 1 ELSE 0 END) AS no_ip,
           COUNT(DISTINCT CASE WHEN src_ip != '' THEN src_ip END) AS distinct_ips
    FROM events
    GROUP BY source
    ORDER BY source
""").fetchall()

print(f"{'source':<10}{'total':>8}{'no_ip':>8}{'with_ip':>9}{'distinct_ips':>14}")
for source, total, no_ip, distinct in rows:
    print(f"{source:<10}{total:>8}{no_ip:>8}{total - no_ip:>9}{distinct:>14}")

con.close()
