from datetime import datetime, timedelta

WINDOW = timedelta(minutes=30)
TRUST = {"ids": 0.8, "malware": 0.6, "anomaly": 0.4, "phishing": 0.3}


def t(hhmm):
    return datetime.strptime("2026-12-20 " + hhmm, "%Y-%m-%d %H:%M")


# (ip, source, time, value) value = confidence, or recon_error/threshold for anomaly
EVENTS = [
    ("10.20.0.7", "phishing", t("09:00"), 0.60),
    ("10.20.0.7", "malware", t("09:10"), 0.90),
    ("10.20.0.7", "anomaly", t("09:20"), 3.0),
    ("10.20.0.7", "ids", t("09:25"), 0.95),
    ("10.20.0.15", "phishing", t("09:05"), 0.55),  # decoy
    ("10.20.0.21", "phishing", t("09:00"), 0.95),
    ("10.20.0.21", "malware", t("09:10"), 0.55),
    ("10.20.0.22", "phishing", t("09:00"), 0.51),
    ("10.20.0.22", "anomaly", t("09:10"), 1.5),
    ("10.20.0.23", "ids", t("09:00"), 0.99),  # one strong source alone
]


def strength(source, value):
    return min(1.0, value / 3) if source == "anomaly" else value


def split_into_stories(events):
    by_ip = {}
    for ip, source, when, value in events:
        by_ip.setdefault(ip, []).append((when, source, value))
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


def judge(story):
    best = {}
    for _, source, value in story:
        best[source] = max(best.get(source, 0), strength(source, value))
    total = sum(TRUST[s] * c for s, c in best.items())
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
    return level, total, sorted(best)


for ip, story in sorted(split_into_stories(EVENTS)):
    level, total, sources = judge(story)
    print(f"{ip:<12} {level:<9} score {total:.2f}  {'+'.join(sources)}")
