# AI Trading Bot v1 (EUR/USD, daily)

Backtest only. No proven edge. Not for real money.

## How it decides
- LSTM (16 cells, 20 days of moves), retrained every 135 days
- XGBoost votes from Week 13
- News sentiment from Week 14 (58 days only)
- Rule: trade when LSTM and XGBoost agree and news does not say the
  opposite. Otherwise no trade.

## Results (1215 days, 1 pip per round trip, trades held)
| Rule | Trades | Pips | Max drawdown | Sharpe |
|---|---|---|---|---|
| Bot | 298 | +450 | -1142 | 0.15 |
| LSTM alone | 250 | +936 | -1032 | 0.24 |
| XGBoost alone | 443 | -285 | -1729 | -0.07 |
| Always DOWN | 1 | +104 | -2446 | 0.03 |

Luck test: 358 of 1214 time-shifted copies of the bot's signals did as well.

![Total pips](equity.png)

## Limits
- Swap fees and slippage are not included.
- The pip measurement was changed after first results (daily close and
  reopen became held trades). It then matched Week 13 (-254).
- News covers 58 days: 14 bot trades, too few to judge.
- XGBoost votes are read from Week 13's file, not retrained here.
- LSTM alone scored higher, but the rule was fixed beforehand.
- No live signals or order sending yet.

## Run (from the project root, venv active)
    python week15/project/run_all.py

Needs the three data files listed at the top of run_all.py.