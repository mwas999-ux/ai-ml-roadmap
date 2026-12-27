# Week 12: LSTM next-close prediction, EUR/USD daily

An LSTM (16 cells, 20-day window, 20 epochs) predicts tomorrow's move in pips.
Predicted close = today's close + predicted move.
Time-ordered split: oldest 80% train, newest 20% test. Scaled on training days only.

## Result
| Check | LSTM miss (pips) | 'tomorrow = today' miss (pips) |
|---|---|---|
| All 128 test days | 28.23 | 28.06 |
| Last 63 days (chart) | 33.38 | 32.91 |

Direction right on test days: 57 of 128.
Average nudge from yesterday's close: 2.94 pips.

**Verdict:** Do not trade this model. It does not beat 'tomorrow = today' on both checks.

![Predicted vs actual](pred_vs_actual.png)

## What else was tried (validation miss in pips, average of 3 starts)
| Setting | Miss |
|---|---|
| 'tomorrow = today' | 33.16 |
| 16 cells, 20 epochs | 33.83 |
| 2 layers + dropout | 34.08 |
| Moves + RSI, MACD, band position | 34.98 |
| 16 cells, 100 epochs | 40.30 |
| 64 cells, 100 epochs | 54.70 |

## Limits
- About 660 days of data, one pair, built from Yahoo hourly prices, not broker bars.
- The test days were looked at on several days this week, so they are not fully fresh.
- No costs, stops or trading rules. This is a prediction study, not a strategy.

Run from the project root: `python week12/project/lstm.py`
