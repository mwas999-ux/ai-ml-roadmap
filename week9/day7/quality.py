ROWS = [
    # detector, missed per 10,000 attacks, false alarms per 10,000 normal items, how it was measured
    (
        "ids",
        "8,400 (Bot only)",
        "5.4 at cutoff 0.5, 1.7 at 0.9",
        "Week 7, time-ordered split, Friday benign traffic",
    ),
    ("malware", "2,127", "659", "Week 8, trained on Jan, tested on Nov"),
    ("phishing", "6,432", "1,193", "Week 8, trained on CEAS, tested on SpamAssassin"),
    (
        "anomaly",
        "GoldenEye: all",
        "about 55 (58 alarms, precision 0.05)",
        "Week 6, 99.5th percentile threshold",
    ),
]
TRUST = {"ids": 0.8, "malware": 0.6, "phishing": 0.3, "anomaly": 0.4}

print(
    f"{'detector':<10}{'trust':>6}  {'missed /10k':<18}{'false alarms /10k':<38}measured how"
)
print("-" * 120)
for det, missed, fa, how in ROWS:
    print(f"{det:<10}{TRUST[det]:>6}  {missed:<18}{fa:<38}{how}")
