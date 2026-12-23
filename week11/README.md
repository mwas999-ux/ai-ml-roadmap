# Week 11: EUR/USD signal generator (XGBoost + supply and demand features)

**Result: no model rule made money in simulation. Do not trade this.**

## What it does
Each day it gives BUY, SELL or STAY OUT, using daily EUR/USD bars. The question asked is
"will tomorrow close higher than today?". Features are price indicators, lags, rolling
stats and a simplified supply and demand strategy (trend, signal, distance to zones).

## Run
    python week11/project/signals.py

Needs `data/eurusd_ml_strategy.csv`, built by the scripts in `week11/day2` and `week11/day3`
from the Week 10 pipeline. `data/` is not pushed.

## Walk-forward accuracy (5 periods, 405 test days, 2025-05-28 to 2026-12-18)

| Rule | Right |
|---|---|
| Lazy baseline | 227 |
| XGBoost, price only | 192 |
| XGBoost, price + strategy | 191 |

Neither model beat the lazy baseline in any period.

## Simulated PnL (enter at close, exit next close, 1 pip assumed cost)

| Rule | Trades | Right | Total pips |
|---|---|---|---|
| Model, every day | 405 | 185 (45.7%) | -1420 |
| Model, only when sure (55%) | 281 | 130 (46.3%) | -667 |
| Lazy baseline | 405 | 218 (53.8%) | +182 |
| Zone signals alone | 11 | 3 | -300 |
| Model and lazy agree (tried after seeing results) | 211 | 106 (50.2%) | -425 |

`equity.png` shows the running totals of the first four.

## Limits
- The strategy is only partly coded: no liquidity, confirmation entries, reversals, stops
  or targets. These results do not judge the full strategy.
- Zone signals are far too few to draw a conclusion.
- One pair, daily bars, about 655 rows, Yahoo data rather than broker data.
- 10 days have exactly the same close as the following day (9 inside the test period).
  Cause not checked; possibly bad bars. The accuracy table counts them as DOWN, the PnL
  table counts them as neither right nor wrong. This explains 227 against 218.
- The 1 pip cost is an assumption, not measured on a broker.

## Next
Pull MT5 broker history, then test target-before-stop outcomes in the Week 13 backtest.