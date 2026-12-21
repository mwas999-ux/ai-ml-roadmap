from datetime import datetime, timedelta

WINDOW = timedelta(minutes=30)


def t(hhmm):
    return datetime.strptime("2026-12-20 " + hhmm, "%Y-%m-%d %H:%M")


# made-up test events: (ip, source, time)
EVENTS = [
    # host .7: full attack story
    ("10.20.0.7", "phishing", t("09:00")),
    ("10.20.0.7", "malware", t("09:10")),
    ("10.20.0.7", "anomaly", t("09:20")),
    ("10.20.0.7", "ids", t("09:25")),
    # host .15: the decoy, one weak phishing alert
    ("10.20.0.15", "phishing", t("09:05")),
    # host .9: same two alerts, but 5 hours apart
    ("10.20.0.9", "phishing", t("09:00")),
    ("10.20.0.9", "malware", t("14:00")),
    # host .11: malware first, THEN phishing (wrong order)
    ("10.20.0.11", "malware", t("09:00")),
    ("10.20.0.11", "phishing", t("09:10")),
]


def split_into_stories(events):
    """Same IP, sorted by time. A gap bigger than WINDOW starts a new story."""
    by_ip = {}
    for ip, source, when in events:
        by_ip.setdefault(ip, []).append((when, source))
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
    sources = [s for _, s in story]
    first = {}
    for when, s in story:
        first.setdefault(s, when)
    has = set(sources)
    if {"phishing", "malware"} <= has and ({"anomaly", "ids"} & has):
        return "CRITICAL (R2)"
    if {"phishing", "malware"} <= has and first["phishing"] < first["malware"]:
        return "HIGH (R1)"
    return "LOW (R3)"


for ip, story in sorted(split_into_stories(EVENTS)):
    names = " -> ".join(f"{w:%H:%M} {s}" for w, s in story)
    print(f"{ip:<12} {judge(story):<14} {names}")
