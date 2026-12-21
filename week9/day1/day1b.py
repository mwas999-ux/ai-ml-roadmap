import sqlite3

con = sqlite3.connect("data/siem_logs.db")


def ips(source):
    rows = con.execute(
        "SELECT DISTINCT src_ip FROM events WHERE source = ? AND src_ip != ''",
        (source,),
    ).fetchall()
    return {r[0] for r in rows}


mal, phi, pcap = ips("malware"), ips("phishing"), ips("pcap")

print("malware IPs :", len(mal))
print("phishing IPs:", len(phi))
print("pcap IPs    :", sorted(pcap))
print("malware AND phishing share:", len(mal & phi), "IPs")
print("pcap shares with malware  :", len(pcap & mal))
print("pcap shares with phishing :", len(pcap & phi))

con.close()
