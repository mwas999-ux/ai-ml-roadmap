import sqlite3
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DB = "data/siem_logs.db"
OUT = "week9/day7/alerts_by_source.png"

con = sqlite3.connect(DB)
rows = dict(
    con.execute(
        "SELECT source, COUNT(*) FROM events "
        "WHERE source IN ('ids', 'malware', 'phishing', 'anomaly') GROUP BY source"
    ).fetchall()
)
con.close()

order = ["ids", "malware", "phishing", "anomaly"]
counts = [rows[s] for s in order]

plt.figure(figsize=(7, 4))
bars = plt.bar(order, counts, color=["#10b981", "#f97316", "#6366f1", "#eab308"])
for b, c in zip(bars, counts):
    plt.text(b.get_x() + b.get_width() / 2, c, f"{c:,}", ha="center", va="bottom")
plt.title("Stored alerts per detector (real rows only)")
plt.ylabel("alerts")
plt.tight_layout()
plt.savefig(OUT)

for s, c in zip(order, counts):
    print(f"{s:<10}{c:>6,}")
print("saved:", OUT)
