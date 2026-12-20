# Week 8: Malware + Phishing Detection (SIEM Components 3 and 4)

Two classifiers that write alerts into the shared SIEM `events` table, next to the Week 6 anomaly detector and the Week 7 IDS.

**Status: lab-grade.** Both models are weak on data they have not seen. The numbers below are the honest ones, measured on held-out data, not the flattering shuffled-split ones.

## What was built

| Component | Model | Trained on | Tested on |
|---|---|---|---|
| 3. Malware | Random Forest, 24 static PE features (no `has_tls`) | EMBER 2018 subset, month 2018-01 (14,617 labeled rows; 5,383 unlabeled rows dropped) | EMBER 2018 subset, month 2018-11 (20,000 labeled rows) |
| 4. Phishing | TF-IDF + logistic regression, cleaned text | CEAS_08 (39,154 emails) | SpamAssassin (5,809 emails) |

Both are static: only feature tables are used, no real malware is ever run.

## Results (per 10,000, held-out data)

| Model | Exam | Missed per 10k | False alarms per 10k | Accuracy |
|---|---|---|---|---|
| Malware RF | Shuffled Jan split (flattering) | 921 | 490 | 0.928 |
| Malware RF | Train Jan, test Nov (honest, with `has_tls`) | 2,556 | 644 | 0.840 |
| Malware RF | Train Jan, test Nov (**final**, no `has_tls`) | **2,127** | **659** | 0.861 |
| Phishing LogReg | Shuffled CEAS split (flattering) | 43 | 62 | 0.995 |
| Phishing LogReg | Train CEAS, test SpamAssassin (honest) | 6,694 | 863 | 0.741 |
| Phishing LogReg | Same, cleaned text (**final**) | **6,432** | **1,193** | 0.726 |

SpamAssassin is 70.4% normal mail, so a guard who always says "normal" scores about 70.4% accuracy. Accuracy alone hides how weak the phishing model is.

## Findings

- **Shuffled splits flatter the model.** Malware misses roughly tripled and phishing misses grew from 43 to over 6,000 per 10,000 once the test data came from a later month or a different source.
- **`has_tls` drifted.** 52.4% of January malware had TLS but only 6.5% of November malware did (benign stayed near 15%). It was the top feature (0.488 importance) and was dropped; Random Forest improved without it.
- **Text cleaning barely helped phishing.** Removing numbers, URLs, addresses and header labels cut misses by about 260 per 10,000 and added about 330 false alarms. The two datasets are too different for cleaning alone to bridge.
- **The model learned the data source.** Top "normal" words were `python`, `perl`, `opensuse`, `mailing`: mailing-list vocabulary.
- **Subject-only was rejected.** It missed less spam but flagged 42% of normal mail, which is worse than the always-normal guard.

## Confidence cutoff (sample world, 3,000 rows each)

| Malware cutoff | Alerts | Missed per 10k | False alarms per 10k |
|---|---|---|---|
| 0.5 | 1,290 | 2,009 | 619 |
| 0.7 | 870 | 4,372 | 180 |
| 0.9 | 164 | 8,919 | 13 |

Phishing at 0.5: 566 alerts, 304 real, 1,229 false alarms per 10k. At 0.9 it keeps only about 4.5% of the spam.

## SIEM connection

Alerts are written with `source='malware'` and `source='phishing'` at cutoff 0.5, and the confidence is stored so later stages can filter. Each detector deletes only its own source before writing and never calls the collector's `reset()`.
Counts after the run: anomaly 217, cicids 1,000, ids 6,192, malware 1,290, pcap 9, phishing 566.

## Limits (read before trusting any number)

- **Simulated source IPs.** Malware and phishing events carry random addresses from `10.20.0.1-20` with `src_ip_simulated: true`. Matches between sources are chance, not evidence. Planned scenarios come in Week 9.
- **`lab_truth` in `details` is for scoring only.** The correlation engine must not read it.
- **Phishing is a spam proxy.** CEAS_08 (2008) and SpamAssassin (early 2000s) are spam corpora, not modern or Kenyan phishing.
- **Sample worlds.** Both test sets are roughly balanced; real traffic is mostly benign, so real precision is lower. Rough estimate at 1% malware, cutoff 0.5: about 1 alert in 9 is real.
- **One run, no seeds repeated.** Small differences are run-to-run variation.
- **ATT&CK IDs (T1204, T1566) are not yet verified** at attack.mitre.org; rows carry `mitre_verified: false`.
- Subsets: EMBER first 20,000 lines of one training file and the first 20,000 lines of the test file (3,000 labeled rows used for the SIEM run).

## How to run

```bash
python week8/day9/train_models.py   # trains and saves models into data/ (gitignored)
python week8/day9/detectors.py      # scores held-out rows and writes alerts to data/siem_logs.db
```

Data (EMBER from ember.elastic.co, phishing CSVs from Zenodo record 8339691) is not in the repo.