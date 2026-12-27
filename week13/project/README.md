# Week 13: EUR/USD backtest report

Data: MT5 demo broker, daily bars, 2021-03-22 to 2026-12-24.
Cost assumed: 1 pip per trade.

## Headline (supply and demand strategy)

| Measure | Result |
|---|---|
| Closed trades | 59 |
| Win rate | 35.6% |
| Total | +3.4 R |
| Max drawdown (closed trades) | -7.3 R |
| Sharpe ratio (yearly) | 0.13 |

![Equity curve](equity.png)

Red area = below the last high.

## Verdict

No proven edge. Do not trade this with real money.
The price model is no better than its baseline.
Model confidence for position sizing is a lead to test on new data.

## Rules (fixed before seeing results)

With-trend first return to a zone, enter at the near edge, stop 2 pips past the
far edge, target 2x the stop distance, 10 day limit, stop and target on the same
day counts as a loss.

## Price model (walk-forward, Backtrader)

```
Test days: 1215   2022-04-22 to 2026-12-23
Model direction right: 618 of 1215 (50.9%)

                 rule  days_in_market  before_cost  cost  after_cost
     Model, every day            1215          188   442        -254
Model, only when sure             772        -1227   364       -1591
        Lazy baseline            1215          131     0         130

Saved -> data/eurusd_week13_signals.csv
```

## Zone trades

```
Days: 1500   zones kept: 112   closed trades: 59
Exits: {'stop': 35, 'target': 18, 'time': 6}
Won: 21 of 59 (35.6%)   break-even is about 33%+
Total: +369 pips   +3.4 R   average +0.06 R per trade

Last 3 trades
  type entry_date  exit_date   entry    stop  target    why  pips     R
supply 2026-06-26 2026-07-09 1.14190 1.14758 1.13054   time -11.9 -0.21
demand 2026-08-28 2026-09-03 1.15884 1.15646 1.16360 target  46.6  1.96
demand 2026-09-14 2026-09-16 1.15456 1.15098 1.16172   stop -36.8 -1.03
```

## Position sizing

```
Trades with a model opinion: 49   start: $10,000
          sizing avg_risk  final max_drawdown
      Fixed 0.5%    0.50%  10070        -3.6%
      Fixed 1.0%    1.00%  10118        -7.1%
      Fixed 2.0%    2.00%  10147       -13.9%
Model confidence    1.05%  11058        -6.7%

Did confidence pick better trades?
  high    17 trades   average +0.60 R
  middle  20 trades   average -0.03 R
  low     12 trades   average -0.66 R

Lot size at 1% risk on $10,000, last 3 trades
  2026-06-26  stop 56.8 pips -> 0.18 lots
  2026-08-28  stop 23.8 pips -> 0.42 lots
  2026-09-14  stop 35.8 pips -> 0.28 lots
```

## Luck test and curve fitting

```
Trades: 49
Model confidence sizing: $11,058
Random sizing: middle $10,113, best 5% start at $10,740
Random did as well or better: 67 of 10,000 (0.7%)

Tried 100 pairs of cut-offs. Each half starts at $10,000.
cut-offs                first half  second half
best (0.49 / 0.57)          10,933       10,419
ours (0.45 / 0.55)          10,655       10,378
typical of all pairs        10,685       10,378
```

## Limits

- Daily bars cannot show the order of prices inside a day.
- Overnight swap fees and slippage are not included.
- Drawdown counts closed trades only; open trades can dip further.
- Strategy only partly coded (no confirmation entries, liquidity, trailing or sessions).
- Few trades, and the same data was examined many times.
- Sizing results compound trades in exit order, although some overlap.

## Run it

`python week13/project/backtest.py` from the project root (needs data/eurusd_mt5_d1.csv).
