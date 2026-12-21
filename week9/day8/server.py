import json, sqlite3, sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, "week9/day6")
from engine import build_incidents

DB = "data/siem_logs.db"
PAGE = "week9/day8/page.html"
HOST, PORT = "127.0.0.1", 8000

# Week 8: these two detectors got random simulated addresses
SIMULATED_IP_SOURCES = {"malware", "phishing"}
# both confirmed on attack.mitre.org
TACTIC_MAP = {
    "phishing": ("Initial Access", "T1566"),
    "malware": ("Execution", "T1204"),
}


def coverage():
    con = sqlite3.connect(DB)
    rows = con.execute(
        "SELECT source, COUNT(*), "
        "SUM(CASE WHEN src_ip IS NOT NULL AND src_ip != '' THEN 1 ELSE 0 END) "
        "FROM events WHERE source IN ('anomaly', 'ids', 'malware', 'phishing') "
        "GROUP BY source"
    ).fetchall()
    con.close()
    stored = sum(r[1] for r in rows)
    with_ip = {r[0]: (r[2] or 0) for r in rows}
    return {
        "stored": stored,
        "no_ip": stored - sum(with_ip.values()),
        "simulated": sum(n for s, n in with_ip.items() if s in SIMULATED_IP_SOURCES),
        "usable": sum(n for s, n in with_ip.items() if s not in SIMULATED_IP_SOURCES),
    }


def payload():
    raw = build_incidents(DB)
    incidents = []
    tactic_counts = {}
    for i in raw:
        for det in i["contrib"]:
            if det in TACTIC_MAP:
                tactic_counts[TACTIC_MAP[det]] = (
                    tactic_counts.get(TACTIC_MAP[det], 0) + 1
                )
        incidents.append(
            {
                "id": f"{i['ip']}@{i['start']:%H%M}",
                "ip": i["ip"],
                "level": i["level"],
                "score": round(i["score"], 2),
                "alerts": i["alerts"],
                "contrib": {d: round(v, 3) for d, v in i["contrib"].items()},
                "detail": [
                    {
                        "time": f"{a['time']:%H:%M}",
                        "detector": a["detector"],
                        "value": round(a["value"], 2),
                        "adds": round(a["adds"], 2),
                        "counted": a["counted"],
                    }
                    for a in i["detail"]
                ],
            }
        )
    tactics = [
        {"tactic": t, "technique": tid, "incidents": n}
        for (t, tid), n in sorted(tactic_counts.items(), key=lambda kv: -kv[1])
    ]
    return {
        "generated": datetime.now().strftime("%H:%M:%S"),
        "total_alerts": sum(i["alerts"] for i in incidents),
        "coverage": coverage(),
        "tactics": tactics,
        "incidents": incidents,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            with open(PAGE, "rb") as f:
                body, ctype = f.read(), "text/html; charset=utf-8"
        elif self.path == "/api/incidents":
            body, ctype = json.dumps(payload()).encode("utf-8"), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("request:", self.path)


print(f"Mini SIEM on http://{HOST}:{PORT}  (Ctrl+C to stop)")
try:
    HTTPServer((HOST, PORT), Handler).serve_forever()
except KeyboardInterrupt:
    print("\nstopped")
