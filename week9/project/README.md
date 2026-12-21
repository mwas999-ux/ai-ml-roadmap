# AI-Powered Mini SIEM (Phase 2 capstone)

A small security monitoring system. Four machine-learning detectors write alerts into one
shared log collector. A correlation engine groups alerts from the same host into incidents,
scores them, and a local dashboard shows them worst-first.

**Read this first:** the correlation engine and dashboard run on **simulated drill data**
(14 alerts with chosen host addresses). The real alerts from the detectors cannot be
correlated yet, because most have no host address and the rest have random simulated ones.
See "Limits".

## Architecture

```mermaid
flowchart LR
    A[Anomaly detector<br/>autoencoder] --> C[(Log collector<br/>SQLite events table)]
    B[ML IDS<br/>XGBoost, 15 classes] --> C
    M[Malware classifier<br/>random forest] --> C
    P[Phishing classifier<br/>TF-IDF + logistic regression] --> C
    S[Scenario drill rows<br/>source = scenario] --> C
    C --> E[Correlation engine<br/>group by host, 30 min window]
    E --> API["/api/incidents"]
    API --> D[Dashboard<br/>filters, timeline, ATT&CK tactics]
```

## Components

| Component | Built in | Method | Measured result |
|---|---|---|---|
| Log collector | Week 5 | SQLite `events` table | 213,742 clean CICIDS2017 PortScan rows explored |
| Anomaly detector | Week 6 | Autoencoder, 99.5th percentile threshold | 58 alarms per 10,000 flows, precision 0.05; GoldenEye never detected |
| ML IDS | Week 7 | XGBoost, 15 classes, MITRE mapping | Shuffled split accuracy 0.99; time-ordered 0.97, Bot recall fell from 1.00 to 0.16 |
| Malware classifier | Week 8 | Random forest on static PE features (EMBER) | Trained Jan, tested Nov: 2,127 missed and 659 false alarms per 10,000 |
| Phishing classifier | Week 8 | TF-IDF + logistic regression | CEAS to SpamAssassin: 6,432 missed and 1,193 false alarms per 10,000 |
| Correlation engine | Week 9 | Group by host, 30 minute window, trust-weighted score | Tested on 14 drill alerts, 7 of 7 hosts matched the design |
| Dashboard | Week 9 | Python `http.server` + one HTML page | Level filters, per-detector bars, alert timeline, ATT&CK tactic counts |

## How the engine scores an incident

1. Alerts from the same host are grouped; a gap over 30 minutes starts a new incident.
2. Each alert has a strength: its confidence, or (anomaly) reconstruction error divided by
   threshold, capped.
3. Score = sum over detectors of trust x strongest strength. Trust: ids 0.8, malware 0.6,
   anomaly 0.4, phishing 0.3.
4. Levels: 1.2 or more Critical, 0.6 or more High, 0.3 or more Medium, else Low.
   One detector alone is never above Low.

The trust weights and cut lines are **judgment calls based on the measured results above,
not measured values themselves.** Levels near a cut line are soft: lowering one malware
confidence from 0.55 to 0.50 moved a test incident from High to Medium.
The engine ignores the order of alerts (malware then phishing scores the same as the reverse).

## Run it

From the project root, with the virtual environment active:

```bash
python week9/day4/day4.py        # writes the 14 drill rows (source = scenario), safe to re-run
python week9/day8/server.py      # then open http://127.0.0.1:8000
```

The server listens on 127.0.0.1 only and only reads the database.

## Limits (honest list)

- **No real correlation yet.** Of 8,265 stored alerts, 6,409 (anomaly and ids) have no host
  address and 1,856 (malware and phishing) have random simulated addresses. Usable: 0.
- **The 14 drill alerts test the rules, not real attacks.** Seven out of seven matching
  the design shows the code does what we meant, nothing more.
- **The phishing detector is weak.** It is trained on 2000s-era spam, misses about two thirds
  on a different source, and is a spam proxy, not a modern or Kenyan phishing detector.
- **The malware model loses about 1 in 5 files** on a later month, and the training subsets
  are the first 20,000 lines of single files, not random samples.
- **ATT&CK mapping:** T1566 (Phishing, Initial Access) and T1204 (User Execution, Execution)
  were confirmed on attack.mitre.org. T1190, T1105 and T1071 were confirmed in secondary
  sources only. The mapping of detectors to techniques is ours, not official.
- Alert order is ignored, and a fixed 30 minute window means an attacker who waits 31
  minutes is split into two incidents.
- The dashboard refreshes every 5 seconds from the database; it is not a live network feed.

## Next (Phase 8)

Real host addresses end to end, threat-intelligence feeds, alerting, LLM explanations of
each incident, and agent-based response.